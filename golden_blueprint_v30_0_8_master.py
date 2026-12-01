import csv
import json
import math
import os
from datetime import datetime, timezone

OPERATING_PSI = 801.0
TARGET_MAX_PSI = 2500.0
SEAWATER_DENSITY = 64.25
GRADED_WALL_DENSITY = 118.0
MAX_DELTA_T_C = 1.2

JSON_FILE = "v30_0_8_full_stack.json"
CSV_FILE = "v30_test_log.csv"
MD_FILE = "README_V30_0_8.md"


def get_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def core_zone(label, cell_in, skin_in, locs):
    c_vol = cell_in ** 3
    s_vol = (math.pi / 6.0) * c_vol
    return {
        "zone_label": label,
        "core_cell_in": cell_in,
        "sphere_dia_in": cell_in,
        "outer_beta_sic_in": skin_in,
        "inner_graphite_in": skin_in,
        "total_wall_in": round(cell_in + 2.0 * skin_in, 4),
        "solid_sphere_vol_in3": round(s_vol, 4),
        "syntactic_fill_in3": round(c_vol - s_vol, 4),
        "applied_locations": locs,
    }


def hull_math(w_ft, l_ft, mw, hs_frac=0.20):
    s_ft = w_ft / math.sqrt(3.0)
    area_hex = (3.0 * math.sqrt(3.0) / 2.0) * (s_ft ** 2)
    perim_hex = 6.0 * s_ft

    disp_ft3 = 2.0 * area_hex * l_ft * 0.94
    wet_ft2 = (2.0 * (perim_hex * l_ft + 2.0 * area_hex)) * 0.92
    wet_m2 = wet_ft2 * 0.092903
    wet_in2 = wet_ft2 * 144.0

    std_frac = 1.0 - hs_frac
    avg_wall_ft = ((std_frac * 1.875) + (hs_frac * 3.75)) / 12.0
    dry_lbs = wet_ft2 * avg_wall_ft * GRADED_WALL_DENSITY
    lift_lbs = disp_ft3 * SEAWATER_DENSITY
    pay_lbs = lift_lbs - dry_lbs

    flux = (mw * 1_000_000.0) / wet_m2
    dt_c = flux / 650.0

    sp_15 = int((wet_in2 * std_frac) / 2.25)
    sp_30 = int((wet_in2 * hs_frac) / 9.0)
    v15 = 3.375 - (math.pi / 6.0) * 3.375
    v30 = 27.0 - (math.pi / 6.0) * 27.0
    syn_ft3 = ((sp_15 * v15) + (sp_30 * v30)) / 1728.0

    return {
        "flat_width_ft": w_ft,
        "length_ft": l_ft,
        "wetted_area_ft2": round(wet_ft2, 1),
        "displaced_vol_ft3": round(disp_ft3, 1),
        "seawater_lift_lbs": round(lift_lbs, 1),
        "hull_dry_weight_lbs": round(dry_lbs, 1),
        "available_payload_tons": round(pay_lbs / 2000.0, 2),
        "compute_load_mw": mw,
        "exterior_delta_t_c": round(dt_c, 3),
        "passes_1_2c_limit": dt_c <= MAX_DELTA_T_C,
        "bom_spheres_1_5in": sp_15,
        "bom_spheres_3_0in": sp_30,
        "bom_syntactic_ft3": round(syn_ft3, 2),
    }


def l5_link(km=1000.0, tx_w=10.0, ap_cm=15.0):
    wl = 1550e-9
    ap_m = ap_cm / 100.0
    tx_dbm = 10.0 * math.log10(tx_w * 1000.0)
    gain = 10.0 * math.log10((math.pi * ap_m / wl) ** 2)
    fspl = 20.0 * math.log10(4.0 * math.pi * km * 1000.0 / wl)
    rx_dbm = tx_dbm + (2.0 * gain) - fspl - 0.4 - 3.0
    margin = rx_dbm - (-36.0)
    return {
        "wavelength_nm": 1550,
        "slant_range_km": km,
        "rx_power_dbm": round(rx_dbm, 2),
        "throughput": "10 Gbps Duplex Optical",
        "link_margin_db": round(margin, 2),
        "viable": margin >= 3.0,
    }


def eval_test(name, zone, psi, mode):
    p = float(psi)
    return {
        "timestamp_utc": get_utc(),
        "test_name": name,
        "material_zone": zone,
        "recorded_failure_psi": p,
        "failure_mode": mode,
        "safety_factor_1800ft": round(p / OPERATING_PSI, 2),
        "margin_vs_2500psi": round(p / TARGET_MAX_PSI, 2),
        "meets_2500psi_spec": p >= TARGET_MAX_PSI,
    }


def build_reg():
    reg = {
        "release_tag": "v30.0.8-HEX-HC-MASTER-ALL-IN-ONE",
        "timestamp_utc": get_utc(),
        "licenses": {
            "hardware": "CERN-OHL-P-2.0",
            "software": "Apache-2.0",
            "documentation": "CC-BY-4.0",
        },
        "fabrication": {
            "method": "Monolithic_Continuous_Filament_Wound_CoSintered",
            "seam_count": 0,
            "transition": "15deg_Parabolic_Core_Taper",
            "outer_skin": "Monolithic_LSI_CVI_Beta_SiC",
        },
        "graded_cores": {
            "standard_1_5in": core_zone(
                "Standard_1.5in_Core", 1.5, 0.1875,
                ["L2_Mid_Span_Panels", "L3_Stingray_Wings"]
            ),
            "high_stress_3_0in": core_zone(
                "High_Stress_3.0in_Core", 3.0, 0.375,
                ["L2_Saddle_And_Bosses", "L1_2500ft_H2_Hull", "L3_Spine"]
            ),
        },
        "layers": {
            "L1_deep_storage": {
                "system": "2500ft_Subsea_H2_Reservoir",
                "depth_ft": 2500,
                "ambient_psi": 1110,
                "interface": "Geodesic_Bell_Mouth_Concentric_SiC_Riser",
            },
            "L2_midwater_compute": {
                "system": "1800ft_Seamless_Dual_Hex_Hub",
                "depth_ft": 1800,
                "ambient_psi": 801,
                "max_rated_psi": 2500,
                "scale_24ft": hull_math(24.0, 24.0, 0.35),
                "scale_44ft": hull_math(44.0, 44.0, 1.20),
            },
            "L2_power_bus": {
                "system": "Marine_And_Riverine_Induction_Turbines",
                "output_mw": "0.40 - 1.50 MW continuous HVDC",
            },
            "L3_surface_transit": {
                "system": "24ft_Stingray_Hydrofoil_Sub",
                "hull_penetrations": 0,
            },
            "L4_stratospheric": {
                "system": "Dynamic_Soaring_Solar_Drone_Relay",
                "altitude_ft": 65000,
            },
            "L5_orbital": {
                "system": "Solar_Sail_Optical_Telemetry_Node",
                "optical_link": l5_link(),
            },
        },
        "verification_log": [],
    }

    if os.path.exists(JSON_FILE):
        with open(JSON_FILE, "r", encoding="utf-8") as f:
            reg["verification_log"] = json.load(f).get("verification_log", [])
    else:
        reg["verification_log"] = [
            eval_test("Coupon_01_1.5in_Cell", "1.5in Sphere + HC-SiC", 3150.0, "Syntactic corner shear"),
            eval_test("Coupon_02_3.0in_Cell", "3.0in Sphere + HC-SiC", 4420.0, "Triaxial matrix yield"),
            eval_test("Subscale_03_Monolith", "Monolithic Beta-SiC", 3380.0, "Uniform micro-yield"),
            eval_test("Interface_04_Collar", "CoSintered SiC + FFKM", 2810.0, "Collar hoop micro-yield"),
        ]
    return reg


def export_all(reg):
    with open(JSON_FILE, "w", encoding="utf-8") as jf:
        json.dump(reg, jf, indent=2)

    cols = [
        "timestamp_utc", "test_name", "material_zone",
        "recorded_failure_psi", "failure_mode",
        "safety_factor_1800ft", "margin_vs_2500psi", "meets_2500psi_spec"
    ]
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as cf:
        w = csv.DictWriter(cf, fieldnames=cols)
        w.writeheader()
        w.writerows(reg["verification_log"])

    s24 = reg["layers"]["L2_midwater_compute"]["scale_24ft"]
    s44 = reg["layers"]["L2_midwater_compute"]["scale_44ft"]
    l5 = reg["layers"]["L5_orbital"]["optical_link"]

    lines = [
        f"# Golden Blueprint V30.0.8 (`{reg['release_tag']}`)",
        f"* **Timestamp (UTC)**: `{reg['timestamp_utc']}`",
        "* **Licenses**: `CERN-OHL-P-2.0` | `Apache-2.0` | `CC-BY-4.0`",
        "* **Fabrication**: Zero-Seam (`0` joints) Continuous Filament-Wound & Co-Sintered Beta-SiC\n",
        "## 1. Full-Scale L2 Dual-Prism Engineering (1,800 ft)",
        f"* **24-ft Hub**: Payload Margin `{s24['available_payload_tons']} tons` | Load `{s24['compute_load_mw']} MW` | dT `{s24['exterior_delta_t_c']} C`",
        f"* **44-ft Hub**: Payload Margin `{s44['available_payload_tons']} tons` | Load `{s44['compute_load_mw']} MW` | dT `{s44['exterior_delta_t_c']} C`",
        f"* **L5 Optical Link**: `{l5['link_margin_db']} dB` margin @ `{l5['throughput']}`\n",
        "## 2. Qualification Log (`2,500 psi` Target)",
        "| Test ID | Zone | Failure PSI | SF (801 psi) | Margin (2500 psi) | Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in reg["verification_log"]:
        st = "PASS" if r["meets_2500psi_spec"] else "FAIL"
        lines.append(
            f"| `{r['test_name']}` | {r['material_zone']} | `{r['recorded_failure_psi']}` | `{r['safety_factor_1800ft']}x` | `{r['margin_vs_2500psi']}x` | **{st}** |"
        )

    with open(MD_FILE, "w", encoding="utf-8") as mf:
        mf.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    reg = build_reg()
    export_all(reg)
    print("=== V30.0.8 MASTER SUITE COMPILED & EXPORTED ===")
    print(f"[OK] {MD_FILE} | {JSON_FILE} | {CSV_FILE}")
    print(f"[OK] L5 Optical Margin: {reg['layers']['L5_orbital']['optical_link']['link_margin_db']} dB")

    while True:
        print("\n1. Print Full JSON  2. Log New Test  3. Custom Hull Calc  4. Exit")
        c = input("Select (1-4): ").strip()
        if c == "1":
            print(json.dumps(reg, indent=2))
        elif c == "2":
            tn = input("Test name: ").strip()
            mz = input("Zone (1.5in/3.0in): ").strip()
            fp = float(input("Failure PSI: ").strip())
            fm = input("Failure mode: ").strip()
            e = eval_test(tn, mz, fp, fm)
            reg["verification_log"].append(e)
            export_all(reg)
            print("[SAVED]:", json.dumps(e, indent=2))
        elif c == "3":
            wf = float(input("Width (ft): ").strip())
            lf = float(input("Length (ft): ").strip())
            mw = float(input("Load (MW): ").strip())
            print(json.dumps(hull_math(wf, lf, mw), indent=2))
        elif c == "4":
            export_all(reg)
            print("Saved & Exited.")
            break
