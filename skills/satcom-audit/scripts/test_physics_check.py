"""Run with unittest discovery, pytest, or directly. No solver or network access."""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import satcom_physics_check as audit


class AuditTests(unittest.TestCase):
    def run_check(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = audit.main(["--json", *args])
        doc = json.loads(out.getvalue())
        self.assertEqual(doc["schema_version"], 1)
        return code, {r["rule"]: r for r in doc["findings"]}

    def reject(self, *args):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            audit.main(list(args))
        self.assertEqual(cm.exception.code, 2)

    def test_light_time(self):
        code, r = self.run_check("geometry", "--slant-km", "810", "--one-way-ms", "2", "--atol-ms", ".005")
        self.assertEqual(code, 1)
        self.assertAlmostEqual(r["G1"]["values"]["vacuum_min_ms"], 2.701869, places=5)
        self.assertEqual(self.run_check("geometry", "--slant-km", "810", "--one-way-ms", "2.70",
                                        "--atol-ms", ".005")[0], 0)

    def test_geometry_no_measurement(self):
        self.assertEqual(self.run_check("geometry", "--slant-km", "810")[1]["G1"]["status"], "INFO")

    def test_waveform(self):
        code, r = self.run_check("waveform", "--bandwidth-mhz", "4", "--spread-us", "1.5",
                                 "--phase-budget-deg", "45", "--cp-us", "1", "--claim-cp-covers",
                                 "--residual-hz", "500", "--scs-khz", "25")
        self.assertEqual(code, 1)
        self.assertEqual([r[k]["status"] for k in ("W1","W2","W3")], ["FAIL","FAIL","INFO"])
        self.assertEqual(r["W1"]["values"]["phase_swing_deg"], 2160)
        self.assertEqual(r["W2"]["values"]["margin_us"], -.5)
        self.assertAlmostEqual(r["W3"]["values"]["normalized_cfo"], .02)

    def test_waveform_no_implicit_threshold(self):
        code, r = self.run_check("waveform", "--bandwidth-mhz", "4", "--spread-us", "1.5", "--cp-us", "1")
        self.assertEqual(code, 0)
        self.assertEqual({x["status"] for x in r.values()}, {"INFO"})

    def test_exact_cp_and_phase_limits(self):
        code, r = self.run_check("waveform", "--bandwidth-mhz", "1", "--spread-us", "1",
                                 "--phase-budget-deg", "360", "--cp-us", "1", "--claim-cp-covers")
        self.assertEqual(code, 0)
        self.assertEqual([v["status"] for v in r.values()], ["PASS", "PASS"])

    def test_missing_cp_and_partial_cfo(self):
        for partial in [("--residual-hz", "0"), ("--scs-khz","15")]:
            code, r = self.run_check("waveform","--bandwidth-mhz","1","--spread-us","0",
                                     "--claim-cp-covers",*partial)
            self.assertEqual(code, 3)
            self.assertEqual([r[k]["status"] for k in ("W2","W3")], ["INSUFFICIENT"] * 2)

    def test_power_planes(self):
        code, r = self.run_check("power","--per-sat-w","9","9","--per-sat-cap-w","10","--cluster-cap-w","14")
        self.assertEqual(code,1)
        self.assertEqual([r[k]["status"] for k in ("P1","P2")], ["FAIL","PASS"])
        self.assertEqual(r["P1"]["values"]["total_w"],18)
        self.assertEqual(self.run_check("power","--per-sat-w","5","9","--cluster-cap-w","14")[0],0)

    def test_offline_or_deadline(self):
        a = ["timing","--compute-ms","18","--update-ms","6"]
        self.assertEqual(self.run_check(*a)[1]["T1"]["status"],"INFO")
        self.assertEqual(self.run_check(*a,"--claim-serial-deadline")[0],1)
        self.assertEqual(self.run_check("timing","--compute-ms","6","--update-ms","6",
                                        "--claim-serial-deadline")[0],0)

    def test_metric_within_draw(self):
        a = ["metric","--raw-mbps","4","12","--completion","1",".25"]
        code, r = self.run_check(*a,"--claimed-mbps","5")
        self.assertEqual(code,1)
        v = r["M1"]["values"]
        self.assertEqual((v["mean_product_mbps"],v["product_means_mbps"]), (3.5,5))
        self.assertEqual(self.run_check(*a,"--claimed-mbps","3.5")[0],0)

    def test_invalid_inputs(self):
        for args in [
            ["timing","--compute-ms","1","--update-ms","0"],
            ["geometry","--slant-km","nan"], ["geometry","--slant-km","inf"],
            ["waveform","--bandwidth-mhz","1e300","--spread-us","1e300"],
            ["power","--per-sat-w","-1","--cluster-cap-w","2"],
            ["power","--per-sat-w","1"],
            ["metric","--raw-mbps","4","12","--completion","1"],
            ["metric","--raw-mbps","1","--completion","1.1"],
        ]:
            with self.subTest(args=args):
                self.reject(*args)

    def receipt_check(self, left, right, *flags):
        header = "network,slot,realization,geometry_id,visibility,selected_sat\n"
        with tempfile.TemporaryDirectory() as td:
            paths = [Path(td)/n for n in ("left.csv","right.csv")]
            for p, body in zip(paths, (left,right)):
                p.write_text(header+body,encoding="utf-8-sig")
            return self.run_check("pairs","--left",str(paths[0]),"--right",str(paths[1]),*flags)

    def test_independent_of_order_and_chosen_satellite(self):
        l = "N1,1,A,G,start,S7\nN1,2,A,H,start,S8\n"
        r = "N1,2,A,H,start,S1\nN1,1,A,G,start,S2\n"
        self.assertEqual(self.receipt_check(l,r,"--claim-matched")[0],0)

    def test_pair_mismatch(self):
        l = "N1,1,A,G,start,S7\nN1,2,A,H,start,S8\n"
        r = "N1,1,A,G,whole,S7\nN1,3,A,H,start,S9\n"
        self.assertEqual(self.receipt_check(l,r)[0],3)
        code, rec = self.receipt_check(l,r,"--claim-matched")
        self.assertEqual(code,1)
        v = rec["D1"]["values"]
        self.assertEqual((v["paired_keys"],v["discrepancies"]),(1,3))
        self.assertIn("visibility",v["examples_by_field"])

    def test_missing_keys_do_not_hide_policy_evidence(self):
        left = "".join(f"N,{i},R,G,start,S\n" for i in range(9))
        code,r = self.receipt_check(left,"N,0,R,G,whole,S\n","--claim-matched")
        v = r["D1"]["values"]
        self.assertEqual((code,v["discrepancies"]),(1,9))
        self.assertEqual(len(v["examples_by_field"]["presence"]),5)
        self.assertEqual(v["examples_by_field"]["visibility"][0]["key"],["N","0","R"])

    def test_unknown_geometry(self):
        code, r = self.receipt_check("N,1,A,,start,S7\n","N,1,A,,start,S7\n","--claim-matched")
        self.assertEqual((code,r["D1"]["status"]),(3,"INSUFFICIENT"))

    def test_invalid_csv(self):
        for content in ("","N,1,A,G,start,S\n"*2,"N,1,A,G\n",",1,A,G,start,S\n"):
            with self.subTest(content=content), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                self.receipt_check(content,"N,1,A,G,start,S\n")
            self.assertEqual(cm.exception.code,2)

    def test_example_receipts(self):
        snippet = Path(__file__).resolve().parents[3]/"examples"/"synthetic_draft_snippet.tex"
        if not snippet.exists():
            self.skipTest("repository example not distributed in skill-only install")
        source = snippet.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as td:
            paths = []
            for arm in ("LEFT","RIGHT"):
                m = re.search(r"% BEGIN "+arm+r"\n(.*?)% END "+arm,source,re.S)
                self.assertIsNotNone(m)
                p = Path(td)/(arm+".csv")
                p.write_text(m.group(1),encoding="utf-8")
                paths.append(str(p))
            code,r = self.run_check("pairs","--left",paths[0],"--right",paths[1],"--claim-matched")
            self.assertEqual((code,r["D1"]["values"]["discrepancies"]),(1,3))

    def test_cli_entrypoint(self):
        res = subprocess.run([sys.executable,"-B",audit.__file__,"--json","timing",
                              "--compute-ms","18","--update-ms","6","--claim-serial-deadline"],
                             check=False,capture_output=True,text=True)
        self.assertEqual(res.returncode,1)
        self.assertEqual(json.loads(res.stdout)["findings"][0]["values"]["ratio"],3)

if __name__ == "__main__":
    unittest.main()
