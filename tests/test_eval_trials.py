import contextlib
import copy
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
SCRIPT = ROOT / "evals" / "trial.py"
spec = importlib.util.spec_from_file_location("eval_trial", SCRIPT)
TRIAL = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = TRIAL
spec.loader.exec_module(TRIAL)

PROVENANCE = {
    "trial_id": "trial-a",
    "trial_date": "2026-01-02",
    "catalog_commit": "abc1234",
    "client": "example-client 1.0",
    "model": "example-model 1",
    "reviewer": "reviewer-1",
}
SETUP = "setting-up-python-libraries"
SECURITY = "auditing-python-security"


def case(ws, case_id):
    return next(c for c in ws["cases"] if c["case_id"] == case_id)


def observe(ws, case_id, skills, evidence="transcript line"):
    case(ws, case_id)["activation"] = {"status": "observed", "activated_skills": skills, "evidence": evidence}


def rubric(ws, case_id, **statuses):
    for rid, status in statuses.items():
        record = next(r for r in case(ws, case_id)["rubric"] if r["rubric_id"] == rid)
        record["status"] = status
        if status in ("pass", "fail"):
            record["evidence"] = "file listing"
        if status == "not-applicable":
            record["na_reason"] = "prompt only asks for a scaffold"


def blank_worksheet(scenarios_dir=TRIAL.EVALS):
    # Reconstruct the original five-scenario v1 shape to freeze historical scores.
    ws = TRIAL.build_worksheet(scenarios_dir, PROVENANCE)
    ws["worksheet_version"] = 1
    ws["cases"] = []
    for skill, snap in list(ws["scenarios"].items()):
        if skill not in {SETUP, SECURITY, "reproducing-ci-locally",
                         "keeping-git-repos-clean", "rendering-untrusted-content"}:
            del ws["scenarios"][skill]
            continue
        del snap["fixtures"], snap["fixtures_sha256"]
        ws["cases"].extend(TRIAL.case_skeletons(skill, snap["content"]))
    return ws


def mixed_worksheet():
    ws = blank_worksheet()
    observe(ws, f"{SETUP}/p1", [SETUP])
    rubric(ws, f"{SETUP}/p1", r1="pass", r2="pass", r3="pass", r4="pass", r5="pass", r6="not-applicable")
    observe(ws, f"{SETUP}/p2", [SETUP, "testing-python-libraries"])  # extra skill is preserved
    rubric(ws, f"{SETUP}/p2", r1="pass", r2="fail")
    case(ws, f"{SETUP}/p3")["activation"] = {"status": "unobserved", "activated_skills": [], "evidence": "no log"}
    observe(ws, f"{SETUP}/n1", ["testing-python-libraries"])
    observe(ws, f"{SETUP}/n2", [SETUP])  # pilot wrongly activated
    observe(ws, f"{SECURITY}/p1", [SECURITY])  # all rubric items unscored
    observe(ws, f"{SECURITY}/p2", ["keeping-git-repos-clean"])
    rubric(ws, f"{SECURITY}/p2", **{f"r{i}": "not-applicable" for i in range(1, 6)})
    observe(ws, f"{SECURITY}/n1", ["rendering-untrusted-content", SECURITY])  # expected skill and pilot both
    observe(ws, f"{SECURITY}/n2", ["keeping-git-repos-clean"])
    case(ws, f"{SECURITY}/n3")["activation"] = {"status": "unobserved", "activated_skills": [], "evidence": ""}
    return ws


class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.ws = mixed_worksheet()
        self.assertEqual(TRIAL.validate_worksheet(self.ws), [])
        self.summary = TRIAL.summarize_worksheet(self.ws)

    def test_exact_per_case_outcomes(self):
        got = {c["case_id"]: (c["activation"], c.get("procedure")) for c in self.summary["cases"]}
        self.assertEqual(got[f"{SETUP}/p1"], ("pass", "pass"))
        self.assertEqual(got[f"{SETUP}/p2"], ("pass", "fail"))
        self.assertEqual(got[f"{SETUP}/p3"], ("unobserved", "incomplete"))
        self.assertEqual(got[f"{SETUP}/n1"], ("pass", None))
        self.assertEqual(got[f"{SETUP}/n2"], ("fail", None))
        self.assertEqual(got[f"{SETUP}/n3"], ("unrecorded", None))
        self.assertEqual(got[f"{SECURITY}/p1"], ("pass", "incomplete"))
        self.assertEqual(got[f"{SECURITY}/p2"], ("fail", "undefined"))
        self.assertEqual(got[f"{SECURITY}/n1"], ("fail", None))
        self.assertEqual(got[f"{SECURITY}/n2"], ("pass", None))
        self.assertEqual(got[f"{SECURITY}/n3"], ("unobserved", None))
        extra = next(c for c in self.summary["cases"] if c["case_id"] == f"{SETUP}/p2")
        self.assertEqual(extra["activated_skills"], [SETUP, "testing-python-libraries"])

    def test_activation_summary_is_separate_with_exact_counts(self):
        a = self.summary["activation"]
        self.assertEqual((a["pass"], a["fail"], a["unobserved"], a["unrecorded"]), (5, 3, 2, 20))
        self.assertEqual((a["observed"], a["total"]), (8, 30))
        self.assertEqual(a["rate_observed"], 5 / 8)
        self.assertFalse(a["complete"])
        self.assertEqual(a["by_kind"]["positive"], {"pass": 3, "fail": 1, "unobserved": 1, "unrecorded": 10})
        self.assertEqual(a["by_kind"]["negative"], {"pass": 2, "fail": 2, "unobserved": 1, "unrecorded": 10})

    def test_procedure_summary_is_separate_with_exact_counts(self):
        p = self.summary["procedure"]
        self.assertEqual(p["cases"], {"pass": 1, "fail": 1, "incomplete": 12, "undefined": 1})
        items = p["items"]
        self.assertEqual((items["pass"], items["fail"], items["unscored"]), (6, 1, 62))
        self.assertEqual(items["not_applicable_excluded"], 6)
        self.assertEqual((items["scored"], items["applicable"]), (7, 69))
        self.assertEqual(items["rate_scored"], 6 / 7)
        self.assertEqual(items["rate_applicable"], 6 / 69)
        self.assertFalse(p["complete"])

    def test_zero_denominators_are_undefined_never_full(self):
        summary = TRIAL.summarize_worksheet(blank_worksheet())
        self.assertEqual(summary["activation"]["rate_observed"], "undefined")
        self.assertEqual(summary["procedure"]["items"]["rate_scored"], "undefined")
        text = TRIAL.render_text(summary)
        self.assertIn("0/0 = undefined", text)
        self.assertNotIn("100%", text)

    def test_text_report_shows_exclusions_and_disclaimer(self):
        text = TRIAL.render_text(self.summary)
        self.assertIn("5/8 = 62%", text)
        self.assertIn("6/7 = 86%", text)
        self.assertIn("not-applicable 6 (excluded)", text)
        self.assertIn("INCOMPLETE", text)
        self.assertIn("not automatic proof", text)


class ValidationTests(unittest.TestCase):
    def assert_error(self, mutate, fragment):
        ws = mixed_worksheet()
        mutate(ws)
        errors = TRIAL.validate_worksheet(ws)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_invalid_snapshot_and_id_types(self):
        self.assert_error(lambda ws: ws["scenarios"][SETUP].pop("file"), "malformed")
        self.assert_error(lambda ws: ws["cases"][0].update(case_id=[]), "string case_id")

    def test_unknown_case_id(self):
        self.assert_error(lambda ws: case(ws, f"{SETUP}/p1").update(case_id="nope/p9"), "unknown case id 'nope/p9'")

    def test_duplicate_record(self):
        self.assert_error(lambda ws: ws["cases"].append(copy.deepcopy(ws["cases"][0])), "duplicate record")

    def test_missing_case(self):
        self.assert_error(lambda ws: ws["cases"].pop(), "is missing from the worksheet")

    def test_invalid_statuses(self):
        self.assert_error(lambda ws: case(ws, f"{SETUP}/p1")["activation"].update(status="maybe"), "invalid activation status")
        self.assert_error(lambda ws: case(ws, f"{SETUP}/p1")["rubric"][0].update(status="passed"), "invalid status 'passed'")

    def test_missing_provenance(self):
        for key in TRIAL.PROVENANCE:
            with self.subTest(key=key):
                self.assert_error(lambda ws: ws.update({key: None}), f"missing provenance: {key}")

    def test_mismatched_snapshot(self):
        self.assert_error(lambda ws: ws["scenarios"][SETUP]["content"]["rubric"].append("extra"), "content_sha256")
        self.assert_error(lambda ws: case(ws, f"{SETUP}/p1").update(prompt="edited"), "prompt")
        self.assert_error(lambda ws: case(ws, f"{SETUP}/p1")["rubric"][0].update(item="edited"), "item text")

    def test_evidence_and_reason_requirements(self):
        self.assert_error(lambda ws: case(ws, f"{SETUP}/p1")["rubric"][5].update(na_reason=""), "needs na_reason")
        self.assert_error(lambda ws: case(ws, f"{SETUP}/p1")["rubric"][0].update(evidence=""), "pass needs evidence")
        self.assert_error(lambda ws: case(ws, f"{SETUP}/p1")["activation"].update(evidence=""), "needs evidence")

    def test_unscored_is_valid_but_incomplete(self):
        self.assertEqual(TRIAL.validate_worksheet(blank_worksheet()), [])


class HistoricalAndCliTests(unittest.TestCase):
    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = TRIAL.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_report_reads_from_snapshot_after_scenarios_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            scenarios = Path(tmp)
            for path in (ROOT / "evals").glob("*.json"):
                shutil.copy(path, scenarios)
            ws = TRIAL.build_worksheet(scenarios, PROVENANCE)
            target = scenarios / f"{SETUP}.json"
            data = json.loads(target.read_text())
            data["rubric"] = ["a different rubric"]
            target.write_text(json.dumps(data))
            self.assertEqual(TRIAL.validate_worksheet(ws), [])
            self.assertNotIn("rubric", case(ws, f"{SETUP}/p1"))
            self.assertEqual(TRIAL.drifted_skills(ws, scenarios), [SETUP])

    def test_init_then_report_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws.json"
            args = ["init", str(dest), "--bundle", "python-library-complete"]
            for key, value in PROVENANCE.items():
                args += ["--" + key.replace("_", "-"), value]
            self.assertEqual(self.run_main(*args)[0], 0)
            ws = json.loads(dest.read_text())
            self.assertEqual(ws["worksheet_version"], 2)
            self.assertEqual(len(ws["cases"]), sum(
                len(s["content"][key]) for s in ws["scenarios"].values()
                for key in ("positive_prompts", "negative_prompts")
            ))
            self.assertNotIn("rubric", case(ws, f"{SETUP}/p2"))
            self.assertEqual(case(ws, f"{SETUP}/p1")["fixture"]["id"], "setup-clean-parent")
            self.assertEqual(len(case(ws, f"{SECURITY}/p1")["rubric"]), 4)
            self.assertEqual(TRIAL.summarize_worksheet(ws)["procedure"]["cases"]["incomplete"],
                             len(list((ROOT / "evals/fixtures").glob("*/fixture.json"))))
            code, _, err = self.run_main("init", str(dest))
            self.assertEqual(code, 1)
            self.assertIn("refusing to overwrite", err)
            case(ws, f"{SETUP}/p1")["activation"]["status"] = "bogus"
            dest.write_text(json.dumps(ws))
            code, _, err = self.run_main("report", str(dest))
            self.assertEqual(code, 1)
            self.assertIn("invalid activation status", err)
            observe(ws, f"{SETUP}/p1", [SETUP])
            dest.write_text(json.dumps(ws))
            code, out, _ = self.run_main("report", str(dest), "--format", "json")
            self.assertEqual(code, 0)
            report = json.loads(out)
            self.assertEqual(report["activation"]["pass"], 1)
            self.assertEqual(report["activation"]["by_skill"][SETUP]["pass"], 1)
            self.assertEqual(report["installed_bundles"], ["python-library-complete"])

    def test_compare_matches_records_by_id_and_keeps_missing_evidence_visible(self):
        base = TRIAL.build_worksheet(TRIAL.EVALS, PROVENANCE)
        treated = dict(copy.deepcopy(base), trial_id="with", installed_bundles=["cinematic-ui"])
        cid = "verifying-ui-with-playwright/p1"
        rubric(base, cid, r1="pass", r2="fail", r3="not-applicable", r4="fail")
        rubric(treated, cid, r1="fail", r2="pass", r3="pass", r4="fail")
        observe(treated, cid, ["verifying-ui-with-playwright"])
        treated["cases"].reverse()
        case(treated, cid)["rubric"].reverse()
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "before.json", Path(tmp) / "after.json"
            for path, ws in [(a, base), (b, treated)]:
                TRIAL.write_new_worksheet(path, ws)
            code, out, err = self.run_main("compare", str(a), str(b), "--fixture", "escape-focus",
                                           "--fixture", "launch-draft")
            self.assertEqual(code, 0, err)
            result = json.loads(out)
            self.assertEqual(result["procedure_items"],
                             dict(gained=1, lost=1, both_pass=0, both_fail=1, unpaired=5))
            activation = {r["fixture"]: r["treatment_activation"] for r in result["cases"]}
            self.assertEqual(activation, {"escape-focus": "pass", "launch-draft": "unrecorded"})
            self.assertNotIn("transcript line", out)
            case(treated, cid)["rubric"][0]["evidence"] = ""
            b.write_text(json.dumps(treated))
            code, _, err = self.run_main("compare", str(a), str(b))
            self.assertEqual(code, 1)
            self.assertIn("needs evidence", err)

    def test_inline_guidance_is_explicit_and_not_activation(self):
        base = TRIAL.build_worksheet(TRIAL.EVALS, PROVENANCE)
        treated = dict(copy.deepcopy(base), trial_id="inline")
        with self.assertRaisesRegex(TRIAL.WorksheetError, "--inline"):
            TRIAL.compare_trials(base, treated)
        summary = TRIAL.compare_trials(base, treated, inline=True)
        self.assertEqual(summary["guidance"], "inline")
        self.assertTrue(all(row["treatment_activation"] == "unrecorded" for row in summary["cases"]))
        observe(treated, "editing-prose-with-riff/p1", ["editing-prose-with-riff"])
        with self.assertRaisesRegex(TRIAL.WorksheetError, "does not measure activation"):
            TRIAL.compare_trials(base, treated, inline=True)

    def test_compare_refuses_unmatched_or_contaminated_trials(self):
        base = TRIAL.build_worksheet(TRIAL.EVALS, PROVENANCE)
        treated = dict(copy.deepcopy(base), trial_id="with", installed_bundles=["cinematic-ui"])
        for key, value in (("model", "other"), ("client", "other"), ("catalog_commit", "other"),
                           ("trial_id", base["trial_id"]), ("installed_bundles", []),
                           ("worksheet_version", 1), ("scenarios", {})):
            with self.subTest(field=key), self.assertRaises(TRIAL.WorksheetError):
                TRIAL.compare_trials(base, dict(treated, **{key: value}))
        with self.assertRaisesRegex(TRIAL.WorksheetError, "missing comparison fixtures"):
            TRIAL.compare_trials(base, treated, ["launch-draft", "typo"])
        observe(base, "editing-prose-with-riff/p1", ["editing-prose-with-riff"])
        with self.assertRaisesRegex(TRIAL.WorksheetError, "baseline recorded"):
            TRIAL.compare_trials(base, treated)

    def test_fixture_use_is_explicit_and_preserved_when_inputs_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "worksheet.json"
            root = Path(tmp) / "evals"
            shutil.copytree(TRIAL.EVALS, root)
            self.addCleanup(setattr, TRIAL, "EVALS", TRIAL.EVALS)
            TRIAL.EVALS = root
            args = ["init", str(path)]
            for key, value in PROVENANCE.items():
                args.extend(["--" + key.replace("_", "-"), value])
            self.assertEqual(self.run_main(*args)[0], 0)
            ws = TRIAL.load_worksheet(path)
            cid = "editing-prose-with-riff/p1"
            before = TRIAL.summarize_worksheet(ws)
            self.assertIsNone(case(before, cid)["fixture_used"])
            fixture = root / "fixtures/launch-draft"
            manifest = json.loads((fixture / "fixture.json").read_text())
            case(ws, cid)["used_fixture"] = "escape-focus"
            self.assertIn("used_fixture", " ".join(TRIAL.validate_worksheet(ws)))
            case(ws, cid)["used_fixture"] = "launch-draft"
            path.write_text(json.dumps(ws))
            draft = fixture / "files/draft.md"
            draft.write_text("changed")
            for remove in (False, True):
                if remove:
                    shutil.rmtree(fixture)
                code, out, err = self.run_main("report", str(path), "--check-current", "--format", "json")
                self.assertEqual(code, 0, err)
                report = json.loads(out)
                self.assertEqual(report["fixtures_changed_since_trial"], ["launch-draft"])
                self.assertEqual(report["scenarios_changed_since_trial"], [])
                self.assertEqual(before["procedure"], report["procedure"])
                self.assertEqual(case(report, cid)["fixture_used"], {
                    "id": "launch-draft", "fixture_version": 1,
                    "tree_sha256": manifest["tree_sha256"],
                    "manifest_sha256": TRIAL.canonical_sha256(manifest),
                })
                self.assertIn(manifest["tree_sha256"], self.run_main("report", str(path))[1])
            snap = ws["scenarios"]["editing-prose-with-riff"]
            record = next(iter(snap["fixtures"].values()))
            record["manifest"]["prompt"] = "unrelated"
            record["manifest_sha256"] = TRIAL.canonical_sha256(record["manifest"])
            snap["fixtures_sha256"] = TRIAL.canonical_sha256(snap["fixtures"])
            self.assertIn("fixture", " ".join(TRIAL.validate_worksheet(ws)))
            self.assertIn("input unknown", TRIAL.render_text(TRIAL.summarize_worksheet(blank_worksheet())))

    def test_init_refuses_destination_inside_evals(self):
        code, _, err = self.run_main("init", str(ROOT / "evals" / "worksheet.json"))
        self.assertEqual(code, 1)
        self.assertIn("outside evals/", err)
        self.assertFalse((ROOT / "evals" / "worksheet.json").exists())

    def test_missing_provenance_is_reported_at_init(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = self.run_main("init", str(Path(tmp) / "w.json"), "--catalog-commit", "abc")
            self.assertEqual(code, 0)
            self.assertIn("Fill in before reporting", out)
            self.assertIn("client", out)


if __name__ == "__main__":
    unittest.main()
