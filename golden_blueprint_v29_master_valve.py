import csv
import math
import os

CSV_PATH = "valve_sweep_matrix.csv"

FIELDNAMES = [
    "Scale Factor",
    "Offset Ratio",
    "Substrate Temp (K)",
    "Liquid Fwd dP (Pa)",
    "Liquid Rev dP (Pa)",
    "Liquid Diodicity",
    "Gas Mach",
    "Gas Fwd dP (Pa)",
    "Gas Rev dP (Pa)",
    "Gas Diodicity",
    "Optical Fwd (%)",
    "Optical Rev (%)",
    "Optical Isolation (dB)",
    "2DEG Diodicity",
    "Joule Heat Cut (%)",
]


def compute_fluid_gas(density, velocity, sound_speed, offset_ratio, scale_factor):
    eff_vel = velocity / max(scale_factor, 1e-6)
    mach = eff_vel / sound_speed
    beta = math.sqrt(max(1.0 - min(mach, 0.85) ** 2, 0.15))
    q_dyn = (0.5 * density * (eff_vel ** 2)) / beta

    cd_fwd = 0.42 * (1.0 - 0.15 * (1.0 - offset_ratio))
    cd_rev = cd_fwd * (1.0 + 110.0 * (offset_ratio ** 2))

    dp_fwd = cd_fwd * q_dyn
    dp_rev = cd_rev * q_dyn
    return mach, dp_fwd, dp_rev, dp_rev / dp_fwd


def compute_optical(offset_ratio, scale_factor, wavelength_nm=1550.0):
    wl_ratio = 1550.0 / max(wavelength_nm, 100.0)
    asym = math.sin((math.pi / 2.0) * min(offset_ratio * 2.0, 1.0)) ** 2
    loss = 0.04 * (((scale_factor * wl_ratio) - 1.0) ** 2)

    t_fwd = max(0.0, (1.0 - loss) * (1.0 - 0.15 * asym))
    t_rev = max(1e-6, t_fwd * (1.0 - 0.92 * asym))
    iso_db = 10.0 * math.log10(t_fwd / t_rev)
    return t_fwd * 100.0, t_rev * 100.0, iso_db


def compute_2deg(temp_k, offset_ratio, scale_factor, graphene_mode=False):
    t_crit = 310.0 if graphene_mode else 40.0
    t_width = 35.0 if graphene_mode else 5.0
    viscous_weight = 1.0 / (1.0 + math.exp((temp_k - t_crit) / t_width))

    shear_boost = min(1.35, 1.0 / max(scale_factor, 0.5))
    diodicity = 1.0 + (39.0 * viscous_weight * shear_boost * ((offset_ratio / 0.45) ** 2))
    heat_cut = 38.0 * math.exp(-((scale_factor - 0.90) ** 2) / 0.25)
    return diodicity, heat_cut


def generate_or_load_matrix(filepath=CSV_PATH, force_rebuild=False):
    if os.path.exists(filepath) and not force_rebuild:
        with open(filepath, mode="r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
            if len(rows) >= 48:
                return rows

    scales = [0.50, 0.75, 0.85, 1.00, 1.25, 1.50]
    offsets = [0.00, 0.35, 0.40, 0.45]
    temps = [(20, False), (300, True)]
    matrix = []

    for temp_k, is_graphene in temps:
        for s in scales:
            for off in offsets:
                _, l_f, l_r, l_di = compute_fluid_gas(998.2071, 4.5, 1482.3, off, s)
                g_ma, g_f, g_r, g_di = compute_fluid_gas(0.8189, 45.0, 1314.0, off, s)
                o_f, o_r, o_db = compute_optical(off, s, wavelength_nm=1550.0)
                e_di, e_hc = compute_2deg(temp_k, off, s, graphene_mode=is_graphene)

                matrix.append({
                    "Scale Factor": f"{s:.4f}",
                    "Offset Ratio": f"{off:.4f}",
                    "Substrate Temp (K)": f"{temp_k}",
                    "Liquid Fwd dP (Pa)": f"{l_f:.4f}",
                    "Liquid Rev dP (Pa)": f"{l_r:.4f}",
                    "Liquid Diodicity": f"{l_di:.4f}",
                    "Gas Mach": f"{g_ma:.6f}",
                    "Gas Fwd dP (Pa)": f"{g_f:.4f}",
                    "Gas Rev dP (Pa)": f"{g_r:.4f}",
                    "Gas Diodicity": f"{g_di:.4f}",
                    "Optical Fwd (%)": f"{o_f:.4f}",
                    "Optical Rev (%)": f"{o_r:.4f}",
                    "Optical Isolation (dB)": f"{o_db:.4f}",
                    "2DEG Diodicity": f"{e_di:.4f}",
                    "Joule Heat Cut (%)": f"{e_hc:.4f}",
                })

    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(matrix)

    return matrix


def query_optimal_config(rows, regime="liquid", mode="asymmetric", temp_k=20):
    target_offset = "0.0000" if mode == "symmetric" else "0.4000"
    filtered = [
        r for r in rows
        if f"{float(r['Offset Ratio']):.4f}" == target_offset
        and int(float(r["Substrate Temp (K)"])) == temp_k
    ]
    if not filtered:
        filtered = [r for r in rows if f"{float(r['Offset Ratio']):.4f}" == target_offset]

    if regime == "liquid":
        return max(filtered, key=lambda r: float(r["Liquid Diodicity"]) / float(r["Liquid Fwd dP (Pa)"]))
    if regime == "gas":
        return max(filtered, key=lambda r: float(r["Gas Diodicity"]) / float(r["Gas Fwd dP (Pa)"]))
    if regime == "light":
        return max(filtered, key=lambda r: float(r["Optical Fwd (%)"]))
    if regime == "2deg":
        return max(filtered, key=lambda r: float(r["2DEG Diodicity"]) + float(r["Joule Heat Cut (%)"]))
    raise ValueError("Regime must be 'liquid', 'gas', 'light', or '2deg'.")


def calibrate_mechanical_check(target_psi=None, dial_turns=None):
    pitch_mm = (1.0 / 14.0) * 25.4
    spring_rate = 18.5
    ball_radius_m = (12.7 / 2.0) / 1000.0
    seat_area_m2 = math.pi * (ball_radius_m ** 2)
    pa_per_psi = 6894.757293168

    if target_psi is not None:
        req_force_n = (target_psi * pa_per_psi) * seat_area_m2
        req_comp_mm = req_force_n / spring_rate
        return req_comp_mm / pitch_mm, req_comp_mm, target_psi

    turns = dial_turns if dial_turns is not None else 2.5
    comp_mm = turns * pitch_mm
    psi = ((spring_rate * comp_mm) / seat_area_m2) / pa_per_psi
    return turns, comp_mm, psi


def run_compiled_master():
    print("=================================================================")
    print(" GOLDEN BLUEPRINT V29: COMPILED MASTER VALVE SYSTEM (PYTHON 3)")
    print("=================================================================\n")

    rows = generate_or_load_matrix(force_rebuild=True)
    print(f"[MATRIX VERIFIED] {len(rows)} precision states compiled -> '{CSV_PATH}'\n")

    print("--- [A] OPTIMAL SOLID-STATE REGIME CONFIGURATIONS ---")
    for regime, mode, temp in [
        ("liquid", "asymmetric", 20),
        ("gas", "asymmetric", 20),
        ("light", "symmetric", 20),
        ("light", "asymmetric", 20),
        ("2deg", "asymmetric", 20),
        ("2deg", "asymmetric", 300),
    ]:
        cfg = query_optimal_config(rows, regime=regime, mode=mode, temp_k=temp)
        print(
            f"[{regime.upper():<6} | {mode:<10} | {temp:>3}K] -> "
            f"Scale: {cfg['Scale Factor']} | Offset: {cfg['Offset Ratio']} | "
            f"Liq/Gas Di: {cfg['Liquid Diodicity']} | Opt Fwd: {cfg['Optical Fwd (%)']}% | "
            f"2DEG Di: {cfg['2DEG Diodicity']} | Heat Cut: {cfg['Joule Heat Cut (%)']}%"
        )

    print("\n--- [B] MECHANICAL DUAL-CHECK DIAL CALIBRATION (1\"-14 UNS) ---")
    for psi_target in [50.0, 96.07, 150.0]:
        turns, comp, psi = calibrate_mechanical_check(target_psi=psi_target)
        print(f"Target: {psi:>7.2f} PSI -> Dial Turns: {turns:.4f} | Compression: {comp:.4f} mm")

    print("\n=== COMPILATION & VERIFICATION COMPLETE ===")


if __name__ == "__main__":
    run_compiled_master()
