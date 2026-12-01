import csv
import os

# ==============================================================================
# GOLDEN BLUEPRINT V29: MATRIX-DRIVEN VALVE RUNNER (PYTHON 3)
# Reads verified sweep data from valve_sweep_matrix.csv and optimizes settings
# ==============================================================================

CSV_PATH = "valve_sweep_matrix.csv"

def load_matrix(filepath=CSV_PATH):
    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"'{filepath}' not found. Export the Google Sheet as CSV into this folder first."
        )
    with open(filepath, mode="r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def query_optimal_config(rows, regime="liquid", mode="asymmetric", temp_k=20):
    target_offset = "0.00" if mode == "symmetric" else "0.40"
    filtered = [
        r for r in rows
        if f"{float(r['Offset Ratio']):.2f}" == target_offset
        and int(float(r["Substrate Temp (K)"])) == temp_k
    ]
    if not filtered:
        filtered = [r for r in rows if f"{float(r['Offset Ratio']):.2f}" == target_offset]

    if regime == "liquid":
        best = max(filtered, key=lambda r: float(r["Liquid Diodicity"]) / float(r["Liquid Fwd dP (Pa)"]))
    elif regime == "gas":
        best = max(filtered, key=lambda r: float(r["Gas Diodicity"]) / float(r["Gas Fwd dP (Pa)"]))
    elif regime == "light":
        best = max(filtered, key=lambda r: float(r["Optical Fwd (%)"]))
    elif regime == "2deg":
        best = max(filtered, key=lambda r: float(r["2DEG Diodicity"]) + float(r["Joule Heat Cut (%)"]))
    else:
        raise ValueError("Regime must be 'liquid', 'gas', 'light', or '2deg'.")

    return best


def run_v29_selector():
    rows = load_matrix()
    print("=== GOLDEN BLUEPRINT V29: OPTIMAL REGIME SELECTOR ===\n")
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


if __name__ == "__main__":
    run_v29_selector()
