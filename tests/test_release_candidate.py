# SPDX-License-Identifier: FSL-1.1-ALv2
# === CHECKS ===
# id: release_candidate_failure_witnesses
#   proves: uchc_release_source_identity, uchc_release_prerequisites, uchc_release_immutable
#   call: python -I -m unittest discover -v -s tests -p test_release_candidate.py
#   mutates: filesystem
#   cleanup: tempdir_teardown
# === END CHECKS ===
"""Independent failure cases for distribution identity and publication prerequisites."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("release_verifier", ROOT / "tools/verify_release_candidate.py")
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)
BASE = release.manifest(ROOT / "releases/uchc-v0.2.0a11.json")
HEAD = "1" * 40


def json_bytes(value):
    return (json.dumps(value, sort_keys=True) + "\n").encode()


def qualified_record():
    result = copy.deepcopy(BASE)
    result["termux_qualification"]["status"] = "qualified"
    result["termux_qualification"]["forge"].update(
        commit="2" * 40, receipt="integration/uchc/termux_corpus/evidence/current.json",
        receipt_sha256="3" * 64)
    result["termux_qualification"]["forge"]["prerequisite_ci"]["wheel_receipt_sha256"] = "3" * 64
    return result


def successful_runs():
    return [{"id": 100 + n, "run_attempt": 1, "path": path, "head_sha": HEAD,
             "event": "push", "head_branch": "main", "status": "completed", "conclusion": "success"}
            for n, path in enumerate(BASE["publication"]["required_workflows"])]


class SourceEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.record = copy.deepcopy(BASE)
        ci = self.record["source_ci"]
        ci["installed_runtime_files"] = 2
        self.members = {"source-manifest.json": json_bytes(
            {"version": BASE["version"], "files": {"one.py": "a" * 64, "two.py": "b" * 64}})}
        ci["evidence"]["source-manifest.json"] = hashlib.sha256(self.members["source-manifest.json"]).hexdigest()
        for kind, row in self.record["artifacts"].items():
            data = (kind + " original archive").encode()
            row.update(sha256=hashlib.sha256(data).hexdigest(), size=len(data))
            self.members["dist/" + row["filename"]] = data
            self.members[f"{kind}-package.json"] = json_bytes(release.expected_package(self.record, kind))
            self.members[f"{kind}.xml"] = b'<testsuites><testsuite tests="298" failures="0" errors="0" skipped="0"/></testsuites>'
        for name in ci["evidence"]:
            ci["evidence"][name] = hashlib.sha256(self.members[name]).hexdigest()
        self.run = {"id": ci["run_id"], "run_attempt": ci["run_attempt"],
                    "head_sha": BASE["source"]["commit"], "head_branch": "main", "event": "push",
                    "status": "completed", "conclusion": "success", "path": ci["workflow"],
                    "repository": {"full_name": BASE["source"]["repository"]}}
        self.artifact = {"id": ci["artifact_id"], "name": ci["artifact_name"], "expired": False,
                         "workflow_run": {"id": ci["run_id"], "head_sha": BASE["source"]["commit"],
                                          "head_branch": "main"}}
        self.write_fixture()

    def write_fixture(self):
        archive = self.folder / "archive.zip"
        with zipfile.ZipFile(archive, "w") as target:
            for name, data in self.members.items():
                target.writestr(name, data)
        ci = self.record["source_ci"]
        ci["archive_sha256"] = release.digest(archive)
        ci["archive_size"] = archive.stat().st_size
        self.artifact.update(digest="sha256:" + ci["archive_sha256"], size_in_bytes=ci["archive_size"])
        (self.folder / "run.json").write_bytes(json_bytes(self.run))
        (self.folder / "artifacts.json").write_bytes(json_bytes({"artifacts": [self.artifact]}))

    def test_accepts_bound_successful_source_evidence(self):
        release.verify_source(self.record, self.folder)
        self.assertEqual((self.folder / "source/source-manifest.json").read_bytes(),
                         self.members["source-manifest.json"])

    def test_wrong_source_attempt_status_or_repository_is_refused(self):
        for field, bad in (("head_sha", "9" * 40), ("run_attempt", 2),
                           ("conclusion", "failure"), ("status", "in_progress"),
                           ("repository", {"full_name": "other/repository"})):
            with self.subTest(field=field):
                original = self.run[field]
                self.run[field] = bad
                self.write_fixture()
                with self.assertRaisesRegex(ValueError, "source CI"):
                    release.verify_source(self.record, self.folder)
                self.run[field] = original

    def test_artifact_of_other_run_or_expired_artifact_is_refused(self):
        self.artifact["workflow_run"]["id"] += 1
        self.write_fixture()
        with self.assertRaisesRegex(ValueError, "artifact metadata"):
            release.verify_source(self.record, self.folder)
        self.artifact["workflow_run"]["id"] -= 1
        self.artifact["expired"] = True
        self.write_fixture()
        with self.assertRaisesRegex(ValueError, "artifact metadata"):
            release.verify_source(self.record, self.folder)

    def test_changed_distribution_refused_even_with_a_new_zip_digest(self):
        name = "dist/" + self.record["artifacts"]["wheel"]["filename"]
        self.members[name] = b"substituted wheel"
        self.write_fixture()
        with self.assertRaisesRegex(ValueError, "source evidence differs"):
            release.verify_source(self.record, self.folder)

    def test_skips_and_empty_test_runs_do_not_count_as_completed_verification(self):
        xml = self.folder / "suite.xml"
        for tests, skipped in ((298, 1), (0, 0), (297, 0)):
            with self.subTest(tests=tests, skipped=skipped):
                xml.write_text(f'<testsuites><testsuite tests="{tests}" failures="0" errors="0" skipped="{skipped}"/></testsuites>')
                with self.assertRaisesRegex(ValueError, "incomplete"):
                    release.verify_junit(xml, 298)

    def test_duplicate_json_keys_are_refused(self):
        bad = self.folder / "bad.json"
        bad.write_text('{"status":"failure","status":"success"}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            release.read_json(bad)

    def test_json_object_order_does_not_change_the_published_hash_lock(self):
        record = copy.deepcopy(BASE)
        record["artifacts"] = {kind: record["artifacts"][kind] for kind in ("sdist", "wheel")}
        expected = (ROOT / "releases/uchc-v0.2.0a11.sha256").read_text()
        self.assertEqual(release.lock_text(record), expected)

    def test_published_source_reuse_never_reads_the_expiring_actions_artifact(self):
        record = self.record
        record["termux_qualification"].update(status="qualified")
        record["termux_qualification"]["forge"].update(
            commit="2" * 40, receipt="evidence/candidate.json", receipt_sha256="3" * 64)
        record["termux_qualification"]["forge"]["prerequisite_ci"]["wheel_receipt_sha256"] = "3" * 64
        manifest_path = self.folder / (record["tag"] + ".json")
        manifest_path.write_bytes(json_bytes(record))
        manifest_path.with_suffix(".sha256").write_text(release.lock_text(record))
        existing = {"tag_name": record["tag"], "draft": False, "prerelease": True,
                    "assets": [{"name": name} for name in sorted(release.published_names(record))]}
        commands = []

        def download(args, **kwargs):
            commands.append(args)
            self.assertEqual(args[:3], ["gh", "release", "download"])
            target = Path(args[args.index("--dir") + 1])
            for name in release.published_names(record):
                target.joinpath(name).write_bytes(b"verification receipt fixture")
            target.joinpath(manifest_path.name).write_bytes(manifest_path.read_bytes())
            target.joinpath(manifest_path.with_suffix(".sha256").name).write_text(release.lock_text(record))
            target.joinpath(record["source_ci"]["release_asset"]).write_bytes((self.folder / "archive.zip").read_bytes())
            for row in record["artifacts"].values():
                target.joinpath(row["filename"]).write_bytes(self.members["dist/" + row["filename"]])
            return subprocess.CompletedProcess(args, 0)

        rerun = self.folder / "rerun"
        with patch.object(release, "optional_api", return_value=existing), patch.object(release, "verify_tag"), \
             patch.object(release.subprocess, "run", side_effect=download):
            release.retrieve(record, manifest_path, rerun)
        self.assertEqual(len(commands), 1)
        self.assertFalse((rerun / "run.json").exists())
        self.assertEqual(release.read_json(rerun / "origin.json")["kind"], "published-release")


class PrerequisiteTests(unittest.TestCase):
    def test_complete_same_head_passes(self):
        pending, passed = release.workflow_state(BASE, successful_runs(), HEAD)
        self.assertEqual(pending, [])
        self.assertEqual(len(passed), len(BASE["publication"]["required_workflows"]))

    def test_missing_queued_and_wrong_head_remain_pending(self):
        for variant in ("missing", "queued", "wrong_head", "wrong_event", "wrong_branch"):
            with self.subTest(variant=variant):
                runs = successful_runs()
                expected = runs[-1]["path"]
                if variant == "missing":
                    runs.pop()
                elif variant == "queued":
                    runs[-1].update(status="queued", conclusion=None)
                elif variant == "wrong_head":
                    runs[-1]["head_sha"] = "8" * 40
                elif variant == "wrong_event":
                    runs[-1]["event"] = "pull_request"
                else:
                    runs[-1]["head_branch"] = "candidate"
                pending, _ = release.workflow_state(BASE, runs, HEAD)
                self.assertEqual(pending, [expected])

    def test_non_success_conclusions_and_additional_failed_workflows_refuse(self):
        for conclusion in ("failure", "cancelled", "skipped", "neutral", "timed_out", None):
            with self.subTest(conclusion=conclusion):
                runs = successful_runs()
                runs.append(dict(runs[0], id=400, path=".github/workflows/additional.yml",
                                 conclusion=conclusion))
                with self.assertRaisesRegex(ValueError, "prerequisite failed"):
                    release.workflow_state(BASE, runs, HEAD)

    def test_failed_rerun_cannot_reuse_an_old_success(self):
        runs = successful_runs()
        runs.append(dict(runs[0], run_attempt=2, conclusion="failure"))
        with self.assertRaisesRegex(ValueError, "prerequisite failed"):
            release.workflow_state(BASE, runs, HEAD)

    def test_only_this_release_workflow_is_excluded(self):
        runs = successful_runs()
        runs.append(dict(runs[0], path=BASE["publication"]["workflow"], status="in_progress", conclusion=None))
        self.assertEqual(release.workflow_state(BASE, runs, HEAD)[0], [])

    def test_unreviewed_paths_and_workflow_inventory_refuse(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            paths = (set(BASE["publication"]["required_workflows"]) |
                     set(BASE["publication"]["not_triggered_workflows"]) |
                     {BASE["publication"]["workflow"]})
            for name in paths:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture")
            changed = {"README.md", "docs/MIGRATION.md", "releases/uchc-v0.2.0a11.json"}
            release.verify_reviewed_scope(BASE, root, changed)
            with self.assertRaisesRegex(ValueError, "must trigger"):
                release.verify_reviewed_scope(BASE, root, changed - {"README.md"})
            with self.assertRaisesRegex(ValueError, "unreviewed paths"):
                release.verify_reviewed_scope(BASE, root, changed | {"programming/c/new.py"})
            (root / ".github/workflows/unchecked.yml").write_text("fixture")
            with self.assertRaisesRegex(ValueError, "workflow inventory"):
                release.verify_reviewed_scope(BASE, root, changed)

    def test_unresolved_corpus_pin_refuses(self):
        record = qualified_record()
        record["termux_qualification"]["forge"]["commit"] = None
        with self.assertRaisesRegex(ValueError, "exact Stack"):
            release.ready(record)
        record["termux_qualification"]["status"] = "pending"
        with self.assertRaisesRegex(ValueError, "pending"):
            release.ready(record)


class CorpusEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.record = qualified_record()
        sources = self.record["source"]
        corpus = self.record["termux_qualification"]["corpus"]
        self.contract = {
            "packages": {
                "uchc": {"commit": sources["commit"], "version": BASE["version"], "runtime_files_sha256": "a" * 64},
                "ucns": {"commit": BASE["termux_qualification"]["ucns"]["commit"], "version": "1", "runtime_files_sha256": "b" * 64}},
            "work_graph": {"repositories": [{"repository": sources["repository"], "commit": sources["commit"]}],
                           "boundaries": {"authority_transfer": False}}}
        graph = self.contract["work_graph"]
        graph["work_graph_sha256"] = release.canonical_digest(
            {key: graph[key] for key in ("repositories", "boundaries")})
        files = [{"path": f"source/{index:03}.txt", "language": language, "bytes": 1, "recovered_bytes": 1,
                  "source_sha256": "c" * 64, "recovered_sha256": "c" * 64}
                 for index, language in enumerate(["java"] * 205 + ["c"] * 2 + ["cpp"])]
        files[0]["bytes"] = files[0]["recovered_bytes"] = corpus["source_bytes"] - 207
        q = {"repository": corpus["repository"], "commit": corpus["commit"], "tree": corpus["tree"],
             "file_count": 208, "scope": "physical-and-fixed-native", "status": "passed",
             "source_bytes": corpus["source_bytes"], "recovered_bytes": corpus["source_bytes"],
             "languages": {key: {"files": count} for key, count in corpus["languages"].items()},
             "files": files, "ordered_file_receipts_sha256": release.canonical_digest(files),
             "native_witnesses": {"status": "passed", "java": {"original": 0, "mutation": 1},
                                  "c": {"original": 0, "mutation": 6}},
             "packages": copy.deepcopy(self.contract["packages"]),
             "contract_sha256": release.canonical_digest(self.contract),
             "work_graph_sha256": graph["work_graph_sha256"],
             "package_verification": {"mode": "frozen-a11"}, "hmmm": ["bounded native witnesses"]}
        self.receipts = {}
        for kind, artifact in self.record["artifacts"].items():
            self.receipts[kind] = {"schema": "uchc.termux-corpus-receipt/1",
                                  "archive": {"kind": kind, "filename": artifact["filename"], "sha256": artifact["sha256"]},
                                  "qualification": copy.deepcopy(q)}
        self.reference = copy.deepcopy(self.receipts["wheel"])
        self.reference["archive"]["sha256"] = "d" * 64
        self.reference["qualification"]["package_verification"] = {
            "mode": "source-candidate", "repository": sources["repository"],
            "commit": sources["commit"], "tree": sources["tree"],
            "source_manifest_sha256": self.record["source_ci"]["evidence"]["source-manifest.json"]}
        self.write_receipts()

    def write_receipts(self):
        for receipt in [self.reference, *self.receipts.values()]:
            q = receipt["qualification"]
            receipt["qualification_sha256"] = release.canonical_digest(q)
            receipt["observations_sha256"] = release.canonical_digest(release.observations(q))
        (self.folder / "termux-contract.json").write_bytes(json_bytes(self.contract))
        prerequisite = self.folder / "prerequisite-termux.json"
        prerequisite.write_bytes(json_bytes(self.reference))
        self.record["termux_qualification"]["forge"]["receipt_sha256"] = release.digest(prerequisite)
        ci = self.record["termux_qualification"]["forge"]["prerequisite_ci"]
        ci.update(wheel_receipt_sha256=release.digest(prerequisite),
                  qualification_sha256=self.reference["qualification_sha256"],
                  observations_sha256=self.reference["observations_sha256"])
        for kind, receipt in self.receipts.items():
            (self.folder / f"{kind}-termux.json").write_bytes(json_bytes(receipt))

    def test_distinct_modes_keep_equal_observations_and_complete_frozen_payloads(self):
        release.verify_corpus(self.record, self.folder)

    def test_recorded_ci_payload_digests_cannot_drift_from_the_pinned_receipt(self):
        ci = self.record["termux_qualification"]["forge"]["prerequisite_ci"]
        for key in ("qualification_sha256", "observations_sha256"):
            with self.subTest(key=key):
                original = ci[key]
                ci[key] = "0" * 64
                with self.assertRaisesRegex(ValueError, "recorded CI payload"):
                    release.verify_corpus(self.record, self.folder)
                ci[key] = original

    def test_changed_native_observation_refuses_even_with_self_consistent_hashes(self):
        for receipt in self.receipts.values():
            receipt["qualification"]["native_witnesses"]["java"]["mutation"] = 0
        self.write_receipts()
        with self.assertRaisesRegex(ValueError, "observations differ"):
            release.verify_corpus(self.record, self.folder)

    def test_original_archive_and_frozen_mode_are_mandatory(self):
        original = copy.deepcopy(self.receipts)
        self.receipts["wheel"]["archive"]["sha256"] = "e" * 64
        self.write_receipts()
        with self.assertRaisesRegex(ValueError, "another archive"):
            release.verify_corpus(self.record, self.folder)
        self.receipts = original
        self.receipts["sdist"]["qualification"]["package_verification"] = {"mode": "source-candidate"}
        self.write_receipts()
        with self.assertRaisesRegex(ValueError, "frozen artifact provenance"):
            release.verify_corpus(self.record, self.folder)

    def test_java_only_or_missing_cpp_does_not_satisfy_full_corpus_gate(self):
        original = copy.deepcopy(self.receipts)
        for receipt in self.receipts.values():
            receipt["qualification"]["native_witnesses"]["status"] = "java_only"
        self.write_receipts()
        with self.assertRaisesRegex(ValueError, "required native witnesses"):
            release.verify_corpus(self.record, self.folder)
        self.receipts = original
        self.receipts["wheel"]["qualification"]["files"].pop()
        self.write_receipts()
        with self.assertRaisesRegex(ValueError, "ordered corpus inventory"):
            release.verify_corpus(self.record, self.folder)

    def test_recovered_source_difference_is_not_hidden_by_matching_receipts(self):
        for receipt in self.receipts.values():
            q = receipt["qualification"]
            q["files"][0]["recovered_sha256"] = "f" * 64
            q["ordered_file_receipts_sha256"] = release.canonical_digest(q["files"])
        self.write_receipts()
        with self.assertRaisesRegex(ValueError, "recovery or required native"):
            release.verify_corpus(self.record, self.folder)


class PublicationTests(unittest.TestCase):
    def test_wrong_existing_tag_is_never_moved(self):
        with patch.object(release, "optional_api", return_value={"object": {"type": "commit", "sha": "0" * 40}}):
            with self.assertRaisesRegex(ValueError, "different source target"):
                release.verify_tag(BASE, allow_missing=True)

    def test_api_permission_errors_are_not_treated_as_a_missing_release(self):
        failure = subprocess.CompletedProcess(["gh"], 1, "", "gh: Forbidden (HTTP 403)")
        with patch.object(release.subprocess, "run", return_value=failure):
            with self.assertRaisesRegex(ValueError, "GitHub query failed"):
                release.optional_api("repos/example/project/releases/tags/candidate")

    def test_existing_assets_are_compared_without_replacement(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = qualified_record()
            manifest_path = root / (record["tag"] + ".json")
            manifest_path.write_bytes(json_bytes(record))
            lock = manifest_path.with_suffix(".sha256")
            lock.write_text(release.lock_text(record))
            distribution = root / "source/dist"
            distribution.mkdir(parents=True)
            for row in record["artifacts"].values():
                path = distribution / row["filename"]
                path.write_bytes(b"already verified by the source gate")
            (root / "archive.zip").write_bytes(b"already verified source evidence")
            (root / "current").mkdir()
            for kind in ("wheel", "sdist"):
                (root / "current" / f"{kind}-termux.json").write_bytes(json_bytes({"kind": kind}))
            assets = release.prepare_assets(record, manifest_path, root)
            (root / "publication-checks.json").write_bytes(json_bytes({
                "schema": "uchc.release-prerequisites/1", "head_sha": HEAD, "passed": successful_runs()}))
            existing = {"tag_name": record["tag"], "draft": False, "prerelease": True,
                        "assets": [{"name": p.name} for p in assets]}
            calls = []
            corrupt = [False]

            def command(args, **kwargs):
                calls.append(args)
                self.assertEqual(args[:3], ["gh", "release", "download"])
                target = Path(args[args.index("--dir") + 1])
                for asset in assets:
                    target.joinpath(asset.name).write_bytes(asset.read_bytes())
                if corrupt[0]:
                    target.joinpath(assets[0].name).write_bytes(b"changed")
                return subprocess.CompletedProcess(args, 0)

            with patch.object(release, "verify_source"), patch.object(release, "verify_current"), \
                 patch.object(release, "optional_api", return_value=existing), patch.object(release, "verify_tag"), \
                 patch.object(release, "workflow_runs", return_value=successful_runs()) as current_runs, \
                 patch.object(release.subprocess, "run", side_effect=command):
                release.publish(record, manifest_path, root, HEAD)
                corrupt[0] = True
                with self.assertRaisesRegex(ValueError, "published asset differs"):
                    release.publish(record, manifest_path, root, HEAD)
                corrupt[0] = False
                current_runs.return_value = successful_runs()
                current_runs.return_value[0]["conclusion"] = "failure"
                with self.assertRaisesRegex(ValueError, "prerequisite failed"):
                    release.publish(record, manifest_path, root, HEAD)
                current_runs.return_value[0].update(status="in_progress", conclusion=None)
                with self.assertRaisesRegex(ValueError, "became pending"):
                    release.publish(record, manifest_path, root, HEAD)
            self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
