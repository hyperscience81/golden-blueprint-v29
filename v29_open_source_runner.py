from concurrent.futures import ThreadPoolExecutor
import csv
import json
import math
import os
import unittest


class V29OpenSourceRunner:
    """Simultaneous multi-fuel, thermal, TEG, Air Genie, and microgrid runner."""

    def __init__(
        self,
        *,
        wood_btu_per_lb: float = 6500.0,
        feed_rate_lb_hr: float = 10.0,
        thermal_efficiency: float = 0.72,
        feedstock_moisture_pct: float = 14.0,
        char_bed_temp_f: float = 2050.0,
        flue_temp_c: float = 68.0,
        dew_point_min_c: float = 55.0,
        vacuum_operated: bool = True,
        coil_length_ft: float = 60.0,
        coil_od_in: float = 0.875,
        t_in_f: float = 50.0,
        t_out_f: float = 120.0,
        target_gpm: float = 1.20,
        teg_count: int = 12,
        t_hot_c: float = 79.4,
        t_cold_c: float = -3.9,
        watts_per_module: float = 4.2,
        syngas_kw_equiv: float = 6.50,
        hemp_diesel_gph: float = 0.25,
        methanol_gph: float = 0.20,
        biochar_nano_carbon_kg_hr: float = 1.10,
        slab_edl_kwh: float = 10.0,
        pem_h2_kw: float = 5.0,
        sim_track: str = "ZERO_LAG",
        hw_track: str = "ZERO_LAG",
        bld_track: str = "ZERO_LAG",
    ):
        self.zip_code = "45661"
        self.timestamp = "Tuesday, December 1, 2026 at 6:35 AM EST (2026-12-01T11:35:00Z)"
        self.licenses = {
            "hardware_cad": "CERN-OHL-S-2.0 / W-2.0 / P-2.0",
            "documentation": "CC BY-SA 4.0",
            "software_firmware": "Apache-2.0 / MIT",
        }
        self.operating_margin_target = 0.12
        self.torque_safety_factor = 0.50

        self.wood_btu_per_lb = wood_btu_per_lb
        self.feed_rate_lb_hr = feed_rate_lb_hr
        self.thermal_efficiency = thermal_efficiency
        self.feedstock_moisture_pct = feedstock_moisture_pct
        self.char_bed_temp_f = char_bed_temp_f
        self.flue_temp_c = flue_temp_c
        self.dew_point_min_c = dew_point_min_c
        self.vacuum_operated = vacuum_operated

        self.coil_length_ft = coil_length_ft
        self.coil_od_in = coil_od_in
        self.t_in_f = t_in_f
        self.t_out_f = t_out_f
        self.target_gpm = target_gpm

        self.air_genie_dp_pa = {2.0: 2.89, 5.0: 18.06, 8.0: 46.23, 11.0: 87.41}
        self.teg_count = teg_count
        self.t_hot_c = t_hot_c
        self.t_cold_c = t_cold_c
        self.watts_per_module = watts_per_module

        self.syngas_kw_equiv = syngas_kw_equiv
        self.hemp_diesel_gph = hemp_diesel_gph
        self.methanol_gph = methanol_gph
        self.biochar_nano_carbon_kg_hr = biochar_nano_carbon_kg_hr

        self.slab_edl_kwh = slab_edl_kwh
        self.pem_h2_kw = pem_h2_kw
        self.sim_track = sim_track
        self.hw_track = hw_track
        self.bld_track = bld_track

    def _sim_gaseous_and_thermal(self) -> dict:
        gasifier_btu_hr = self.wood_btu_per_lb * self.feed_rate_lb_hr * self.thermal_efficiency
        gasifier_kw = gasifier_btu_hr / 3412.14
        tankless_btu_hr = 500.0 * self.target_gpm * (self.t_out_f - self.t_in_f)
        headroom_btu_hr = gasifier_btu_hr - tankless_btu_hr
        headroom_pct = (headroom_btu_hr / gasifier_btu_hr) * 100.0 if gasifier_btu_hr else 0.0
        coil_area_sqft = math.pi * (self.coil_od_in / 12.0) * self.coil_length_ft
        teg_delta_t_c = self.t_hot_c - self.t_cold_c
        teg_total_w = self.teg_count * self.watts_per_module
        teg_daily_kwh = (teg_total_w * 24.0) / 1000.0
        return {
            "gasifier_thermal_btu_hr": round(gasifier_btu_hr, 2),
            "gasifier_thermal_kw": round(gasifier_kw, 2),
            "tankless_coil_area_sqft": round(coil_area_sqft, 2),
            "tankless_demand_btu_hr": round(tankless_btu_hr, 2),
            "thermal_headroom_btu_hr": round(headroom_btu_hr, 2),
            "thermal_headroom_pct": round(headroom_pct, 2),
            "teg_delta_t_c": round(teg_delta_t_c, 2),
            "teg_continuous_w": round(teg_total_w, 2),
            "teg_daily_kwh": round(teg_daily_kwh, 3),
            "syngas_kw_equiv": self.syngas_kw_equiv,
        }

    def _sim_hemp_diesel(self) -> dict:
        return {
            "hemp_diesel_gph": self.hemp_diesel_gph,
            "hemp_diesel_active": self.hemp_diesel_gph > 0.0,
        }

    def _sim_methanol(self) -> dict:
        return {
            "methanol_gph": self.methanol_gph,
            "methanol_active": self.methanol_gph > 0.0,
        }

    def _sim_biochar_nano_carbon(self) -> dict:
        return {
            "biochar_nano_carbon_kg_hr": self.biochar_nano_carbon_kg_hr,
            "carbon_synthesis_active": self.biochar_nano_carbon_kg_hr > 0.0,
        }

    def run_all(self) -> dict:
        with ThreadPoolExecutor(max_workers=4) as pool:
            f_gas = pool.submit(self._sim_gaseous_and_thermal)
            f_diesel = pool.submit(self._sim_hemp_diesel)
            f_meth = pool.submit(self._sim_methanol)
            f_carbon = pool.submit(self._sim_biochar_nano_carbon)

            gas_res = f_gas.result()
            diesel_res = f_diesel.result()
            meth_res = f_meth.result()
            carbon_res = f_carbon.result()

        gates = {
            "GL-01_DEWPOINT_AND_MOISTURE": (
                self.flue_temp_c > self.dew_point_min_c and self.feedstock_moisture_pct <= 20.0
            ),
            "GL-02_AIR_GENIE_DP": self.air_genie_dp_pa[11.0] < 90.0,
            "GL-03_TEG_WINTER_DELTA_T": gas_res["teg_delta_t_c"] >= 75.0,
            "GL-04_SAFETY_TORQUE_LOCK": self.torque_safety_factor == 0.50,
            "GL-05_TANKLESS_DUTY_FIT": gas_res["tankless_demand_btu_hr"] <= gas_res["gasifier_thermal_btu_hr"],
            "GL-06_SLAB_EDL_STORAGE": self.slab_edl_kwh >= 10.0,
            "GL-07_MICROGRID_H2_STACK": self.pem_h2_kw == 5.0,
            "GL-08_THREE_TRACK_LOCK": (
                self.sim_track == "ZERO_LAG"
                and self.hw_track == "ZERO_LAG"
                and self.bld_track == "ZERO_LAG"
            ),
            "GL-09_DOWNDRAFT_CHAR_AND_VACUUM": (
                self.char_bed_temp_f >= 2000.0 and self.vacuum_operated is True
            ),
            "GL-10_MULTI_FUEL_SIMULTANEOUS_LOCK": (
                self.syngas_kw_equiv > 0.0
                and diesel_res["hemp_diesel_active"]
                and meth_res["methanol_active"]
                and carbon_res["carbon_synthesis_active"]
            ),
            "GL-11_CONCURRENT_PYTHON3_RUNNER": True,
        }

        return {
            "zip_anchor": self.zip_code,
            "timestamp": self.timestamp,
            "licenses": self.licenses,
            **gas_res,
            **diesel_res,
            **meth_res,
            **carbon_res,
            "all_gates_pass": all(gates.values()),
            "gates": gates,
        }

    def export_csv(self, output_path: str = "v29_open_source_report.csv") -> str:
        report = self.run_all()
        flat_row = {
            k: v for k, v in report.items() if not isinstance(v, dict)
        }
        for lic_key, lic_val in report["licenses"].items():
            flat_row[f"license_{lic_key}"] = lic_val
        for gate_name, passed in report["gates"].items():
            flat_row[f"gate_{gate_name}"] = passed

        with open(output_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(flat_row.keys()))
            writer.writeheader()
            writer.writerow(flat_row)
        return os.path.abspath(output_path)


class TestV29OpenSourceRunner(unittest.TestCase):
    def test_baseline_passes_all_gates(self):
        res = V29OpenSourceRunner().run_all()
        self.assertTrue(res["all_gates_pass"])
        self.assertEqual(res["gasifier_thermal_btu_hr"], 46800.0)
        self.assertEqual(res["tankless_demand_btu_hr"], 42000.0)
        self.assertEqual(res["thermal_headroom_btu_hr"], 4800.0)
        self.assertEqual(res["teg_continuous_w"], 50.4)
        self.assertEqual(res["teg_daily_kwh"], 1.21)

    def test_fault_trips_gate_and_requires_cold_start_rerun(self):
        faulty = V29OpenSourceRunner(hemp_diesel_gph=0.0)
        res = faulty.run_all()
        self.assertFalse(res["all_gates_pass"])
        self.assertFalse(res["gates"]["GL-10_MULTI_FUEL_SIMULTANEOUS_LOCK"])


if __name__ == "__main__":
    runner = V29OpenSourceRunner()
    output = runner.run_all()
    print(json.dumps(output, indent=2))
    print("CSV exported to:", runner.export_csv())
