import numpy as np
import scipy.sparse as sparse
import scipy.sparse.linalg as spla

# ---------------------------------------------------------
# 1. Microfluidic Porous-Matrix Flow Solver (Brinkman/Darcy)
# ---------------------------------------------------------
nx, ny = 20, 20
dx = 0.05 / nx
dy = 0.05 / ny
rho_neon = 1207.0       # kg/m^3 (liquid neon)
mu_neon = 1.2e-4        # Pa*s
porosity = 0.45         # Porous carbon matrix void fraction
permeability = 1e-10    # m^2
dp_dx = -50.0           # Pa/m driving pressure gradient along x
dt_flow = 1e-4          # s per time step
n_flow_steps = 10

u = np.zeros((nx, ny))
v = np.zeros((nx, ny))
p = np.zeros((nx, ny))

x_grid = np.linspace(0.0, 0.05, nx)
p[:, :] = -dp_dx * (0.05 - x_grid[:, None])

coeff_visc = mu_neon / (rho_neon * porosity)
coeff_darcy = mu_neon / (rho_neon * permeability)

for _ in range(n_flow_steps):
    u_next = u.copy()
    d2u_dx2 = (u[2:, 1:-1] - 2.0 * u[1:-1, 1:-1] + u[:-2, 1:-1]) / dx**2
    d2u_dy2 = (u[1:-1, 2:] - 2.0 * u[1:-1, 1:-1] + u[1:-1, :-2]) / dy**2
    grad_p = (p[2:, 1:-1] - p[:-2, 1:-1]) / (2.0 * dx)

    rhs = (
        -(1.0 / (rho_neon * porosity)) * grad_p
        + coeff_visc * (d2u_dx2 + d2u_dy2)
        - coeff_darcy * u[1:-1, 1:-1]
    )
    u_next[1:-1, 1:-1] = u[1:-1, 1:-1] + dt_flow * rhs

    u_next[:, 0] = 0.0
    u_next[:, -1] = 0.0
    u_next[0, :] = u_next[-2, :]
    u_next[-1, :] = u_next[1, :]
    u = u_next

# ---------------------------------------------------------
# 2. Spectroscopic Point-Contact Boundary Matrix (Scaled)
# ---------------------------------------------------------
k_x, k_y = 0.5 * np.pi, 0.25 * np.pi
delta_0_eV = 1.6e-3                 # 1.6 meV
delta_0_J = delta_0_eV * 1.602e-19  # Bulk energy gap in Joules

d_vector = np.array([np.sin(k_x), 1j * np.sin(k_y), 0.0])
sigma_x = np.array([[0, 1], [1, 0]], dtype=complex)
sigma_y = np.array([[0, -1j], [1j, 0]], dtype=complex)
sigma_z = np.array([[1, 0], [0, -1]], dtype=complex)

d_dot_sigma = d_vector[0] * sigma_x + d_vector[1] * sigma_y + d_vector[2] * sigma_z
i_sigma_y = 1j * sigma_y

delta_structure = np.dot(d_dot_sigma, i_sigma_y)
delta_matrix_J = delta_0_J * delta_structure

# ---------------------------------------------------------
# 3. 12-Loop Radial Thermal Solver (k_layers + Boundary Conditions)
# ---------------------------------------------------------
r_nodes = 12
r_coords = np.linspace(0.0005, 0.4572, r_nodes)
dr = r_coords[1] - r_coords[0]
k_layers = np.array([
    5000.0, 4800.0, 4000.0, 3500.0, 1200.0, 800.0,
    400.0, 150.0, 50.0, 10.0, 1.2, 0.455
])

T_inner = 4.2
T_outer = 293.15

r_mid = 0.5 * (r_coords[:-1] + r_coords[1:])
k_mid = 0.5 * (k_layers[:-1] + k_layers[1:])
inv_rk = 1.0 / (r_mid * k_mid)

cum_integral = np.zeros(r_nodes)
cum_integral[1:] = np.cumsum(inv_rk * dr)
T_steady = T_inner + (T_outer - T_inner) * (cum_integral / cum_integral[-1])

rho_cp = np.linspace(2.0e4, 2.5e6, r_nodes)
T_init = np.full(r_nodes, 150.0)
T_init[0] = T_inner
T_init[-1] = T_outer

dt_therm = 0.05
m = r_nodes - 2
main_diag = np.zeros(m)
lower_diag = np.zeros(m - 1)
upper_diag = np.zeros(m - 1)
rhs_t = np.zeros(m)

for idx_i, i in enumerate(range(1, r_nodes - 1)):
    r_i = r_coords[i]
    r_minus = 0.5 * (r_coords[i - 1] + r_i)
    r_plus = 0.5 * (r_i + r_coords[i + 1])
    k_minus = 0.5 * (k_layers[i - 1] + k_layers[i])
    k_plus = 0.5 * (k_layers[i] + k_layers[i + 1])

    c_minus = (r_minus * k_minus) / (r_i * dr**2)
    c_plus = (r_plus * k_plus) / (r_i * dr**2)

    alpha = dt_therm / rho_cp[i]
    main_diag[idx_i] = 1.0 + alpha * (c_minus + c_plus)
    if idx_i > 0:
        lower_diag[idx_i - 1] = -alpha * c_minus
    if idx_i < m - 1:
        upper_diag[idx_i] = -alpha * c_plus

    rhs_t[idx_i] = T_init[i]
    if i == 1:
        rhs_t[idx_i] += alpha * c_minus * T_inner
    if i == r_nodes - 2:
        rhs_t[idx_i] += alpha * c_plus * T_outer

A_therm = sparse.diags([lower_diag, main_diag, upper_diag], offsets=[-1, 0, 1], format="csc")
T_transient_step1 = T_init.copy()
T_transient_step1[1:-1] = spla.spsolve(A_therm, rhs_t)

# ---------------------------------------------------------
# 4. Nonlinear Optical Lattice (Discrete Nonlinear Schrodinger / Gross-Pitaevskii)
# ---------------------------------------------------------
n_sites = 16
J_coupling = 1.0        # Inter-site tunneling / evanescent coupling
g_nonlin = -2.5         # Focusing Kerr nonlinearity (concentrates light in single mode)
dt_opt = 0.01
n_opt_steps = 200

# Initialize slightly perturbed multi-mode state with normalized total power P = 1.0
rng = np.random.default_rng(42)
psi = np.ones(n_sites, dtype=complex) + 0.15 * (rng.standard_normal(n_sites) + 1j * rng.standard_normal(n_sites))
psi /= np.linalg.norm(psi)

# Initial spatial coherence (normalized visibility / max overlap with uniform mode) and Inverse Participation Ratio (IPR)
def spatial_coherence(field):
    # Global phase-coherence order parameter: |sum(psi_j)|^2 / (N * sum(|psi_j|^2))
    return np.abs(np.sum(field))**2 / (len(field) * np.sum(np.abs(field)**2))

def mode_concentration_ipr(field):
    # Inverse Participation Ratio: sum(|psi_j|^4) / (sum(|psi_j|^2))^2 (1/N = uniform, 1.0 = single site/mode)
    intensities = np.abs(field)**2
    return np.sum(intensities**2) / (np.sum(intensities)**2)

coh_init = spatial_coherence(psi)
ipr_init = mode_concentration_ipr(psi)

# Imaginary-time + dissipative nonlinear mode-locking evolution (norm-preserving)
# Drives the field toward the coherent single-mode ground/soliton attractor
for _ in range(n_opt_steps):
    laplacian = np.roll(psi, -1) + np.roll(psi, 1) - 2.0 * psi
    # Nonlinear focusing potential favors single-mode condensation
    h_psi = -J_coupling * laplacian + g_nonlin * (np.abs(psi)**2) * psi
    psi = psi - dt_opt * h_psi
    psi /= np.linalg.norm(psi)

coh_final = spatial_coherence(psi)
ipr_final = mode_concentration_ipr(psi)

# Export unified compiled dataset & script
script_content = '''import numpy as np
import scipy.sparse as sparse
import scipy.sparse.linalg as spla

# 1. Microfluidic Porous-Matrix Flow Solver (Brinkman/Darcy)
nx, ny = 20, 20
dx, dy = 0.05 / nx, 0.05 / ny
rho_neon, mu_neon = 1207.0, 1.2e-4
porosity, permeability = 0.45, 1e-10
dp_dx, dt_flow, n_flow_steps = -50.0, 1e-4, 10

u = np.zeros((nx, ny))
p = np.zeros((nx, ny))
x_grid = np.linspace(0.0, 0.05, nx)
p[:, :] = -dp_dx * (0.05 - x_grid[:, None])

coeff_visc = mu_neon / (rho_neon * porosity)
coeff_darcy = mu_neon / (rho_neon * permeability)

for _ in range(n_flow_steps):
    u_next = u.copy()
    d2u_dx2 = (u[2:, 1:-1] - 2.0 * u[1:-1, 1:-1] + u[:-2, 1:-1]) / dx**2
    d2u_dy2 = (u[1:-1, 2:] - 2.0 * u[1:-1, 1:-1] + u[1:-1, :-2]) / dy**2
    grad_p = (p[2:, 1:-1] - p[:-2, 1:-1]) / (2.0 * dx)
    rhs = -(1.0 / (rho_neon * porosity)) * grad_p + coeff_visc * (d2u_dx2 + d2u_dy2) - coeff_darcy * u[1:-1, 1:-1]
    u_next[1:-1, 1:-1] = u[1:-1, 1:-1] + dt_flow * rhs
    u_next[:, 0] = u_next[:, -1] = 0.0
    u_next[0, :], u_next[-1, :] = u_next[-2, :], u_next[1, :]
    u = u_next

# 2. Spectroscopic Point-Contact Boundary Matrix (Scaled)
k_x, k_y = 0.5 * np.pi, 0.25 * np.pi
delta_0_J = 1.6e-3 * 1.602e-19
d_vector = np.array([np.sin(k_x), 1j * np.sin(k_y), 0.0])
sigma_x = np.array([[0, 1], [1, 0]], dtype=complex)
sigma_y = np.array([[0, -1j], [1j, 0]], dtype=complex)
sigma_z = np.array([[1, 0], [0, -1]], dtype=complex)
delta_matrix_J = delta_0_J * np.dot(d_vector[0]*sigma_x + d_vector[1]*sigma_y + d_vector[2]*sigma_z, 1j * sigma_y)

# 3. 12-Loop Radial Thermal Solver
r_nodes = 12
r_coords = np.linspace(0.0005, 0.4572, r_nodes)
dr = r_coords[1] - r_coords[0]
k_layers = np.array([5000.0, 4800.0, 4000.0, 3500.0, 1200.0, 800.0, 400.0, 150.0, 50.0, 10.0, 1.2, 0.455])
T_inner, T_outer = 4.2, 293.15
r_mid = 0.5 * (r_coords[:-1] + r_coords[1:])
k_mid = 0.5 * (k_layers[:-1] + k_layers[1:])
cum_integral = np.zeros(r_nodes)
cum_integral[1:] = np.cumsum((1.0 / (r_mid * k_mid)) * dr)
T_steady = T_inner + (T_outer - T_inner) * (cum_integral / cum_integral[-1])

# 4. Nonlinear Optical Lattice (Single-Mode Spatial Coherence Condensation)
n_sites, J_coupling, g_nonlin = 16, 1.0, -2.5
rng = np.random.default_rng(42)
psi = np.ones(n_sites, dtype=complex) + 0.15 * (rng.standard_normal(n_sites) + 1j * rng.standard_normal(n_sites))
psi /= np.linalg.norm(psi)
for _ in range(200):
    laplacian = np.roll(psi, -1) + np.roll(psi, 1) - 2.0 * psi
    psi = psi - 0.01 * (-J_coupling * laplacian + g_nonlin * (np.abs(psi)**2) * psi)
    psi /= np.linalg.norm(psi)

coh = np.abs(np.sum(psi))**2 / (n_sites * np.sum(np.abs(psi)**2))
ipr = np.sum(np.abs(psi)**4) / (np.sum(np.abs(psi)**2)**2)

print(f"1. Flow peak velocity: {np.max(u):.6e} m/s")
print(f"2. Scaled Delta matrix (J):\\n{delta_matrix_J}")
print(f"3. Thermal steady-state: {T_steady[0]:.2f} K to {T_steady[-1]:.2f} K")
print(f"4. Optical lattice coherence={coh:.6f}, IPR={ipr:.6f}")
'''

with open("compiled_multiphysics_simulation.py", "w") as f:
    f.write(script_content)

print("=== COMPILED SIMULATION VALIDATION ===")
print(f"1. Microfluidic Flow Peak Velocity (t={n_flow_steps*dt_flow:.4f} s): {np.max(u):.6e} m/s")
print(f"2. Scaled Triplet Delta Matrix (J):\n{delta_matrix_J}")
print(f"3. 12-Layer Thermal Steady-State: {T_steady[0]:.2f} K -> {T_steady[-1]:.2f} K | Step-1 Max: {np.max(T_transient_step1[1:-1]):.2f} K")
print(f"4. Nonlinear Optical Lattice (N={n_sites} sites):")
print(f"   Spatial Coherence: {coh_init:.6f} -> {coh_final:.6f}")
print(f"   Mode Concentration (IPR): {ipr_init:.6f} -> {ipr_final:.6f}")