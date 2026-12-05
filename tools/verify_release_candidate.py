# SPDX-License-Identifier: FSL-1.1-ALv2
# === MODULE_BUILD ===
# id: uchc_release_candidate
#   module_name: verify_release_candidate
#   module_kind: distribution-verifier
#   summary: bind existing tested archives to exact source, corpus and publication prerequisites
#   owner: The-Interdependency/uchc
#   public_surface: retrieve, source, ready, current, wait-ci and publish CLI commands
#   storage_boundary: candidate evidence and immutable release assets
#   network_boundary: GitHub read API; publish alone may create the declared release
#   user_data_boundary: public repository and CI evidence only
#   tests: tests/test_release_candidate.py and release workflow
#   rollout: verified a11 bytes after the current corpus and same-head gates
#   rollback: fail closed; retain all historical releases and locks
#   unresolved: scoped consumer reconsumption remains separate
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: uchc_release_source_identity
#   given: the pinned package run, artifact metadata and downloaded archive
#   then: accept only successful same-source evidence and exact wheel, sdist, inventory and no-skip test bytes
# id: uchc_release_prerequisites
#   given: the reviewed release diff and same-head main-push workflow runs
#   then: refuse unknown scope and withhold publication for missing, pending or non-success prerequisites
# id: uchc_release_immutable
#   given: a ready candidate and an existing release or tag
#   then: require the declared source target and exact assets; never overwrite or move them
# === END CONTRACTS ===
"""Release verification for already-built archives; never rebuilds the candidate."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exact_hex(value: object, length: int) -> bool:
    return type(value) is str and re.fullmatch(f"[0-9a-f]{{{length}}}", value) is not None


def safe_relative(value: object) -> bool:
    return (type(value) is str and bool(value) and
            not PurePosixPath(value).is_absolute() and
            all(part not in ("", ".", "..") for part in value.split("/")) and
            "\\" not in value)


def manifest(path: Path) -> dict:
    record = read_json(path)
    require(record["schema"] == "uchc.release-candidate/1", "unknown release schema")
    require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:a|b|rc)[0-9]+", record["version"]) is not None,
            "expected a bounded prerelease version")
    require(record["tag"] == "uchc-v" + record["version"], "tag/version mismatch")
    source = record["source"]
    require(source["repository"] == "The-Interdependency/uchc", "unexpected source repository")
    require(exact_hex(source["commit"], 40) and exact_hex(source["tree"], 40),
            "source must have exact commit and tree identities")
    require(type(source["source_date_epoch"]) is int and source["source_date_epoch"] > 0,
            "source epoch must be positive")
    require(set(record["artifacts"]) == {"wheel", "sdist"}, "both distributions are required")
    names = {"wheel": f"uchc-{record['version']}-py3-none-any.whl",
             "sdist": f"uchc-{record['version']}.tar.gz"}
    for kind, row in record["artifacts"].items():
        require(row["filename"] == names[kind], "unexpected distribution filename")
        require(exact_hex(row["sha256"], 64) and type(row["size"]) is int and row["size"] > 0,
                "distribution requires digest and size")
    publication = record["publication"]
    require(publication["repository"] == source["repository"] and publication["prerelease"] is True,
            "publication must remain in the owning repository and retain prerelease status")
    require(publication["immutable_tag_target"] == source["commit"], "release source drift")
    require(all(record["boundaries"][key] is False for key in
                ("authority_transfer", "proof_status_transfer", "measurement_status_transfer")),
            "distribution evidence does not transfer authority")
    require(all(safe_relative(name) and exact_hex(sha, 64)
                for name, sha in record["source_ci"]["evidence"].items()),
            "invalid source evidence identity")
    require(record["source_ci"]["release_asset"] == record["tag"] + "-source-evidence.zip",
            "unexpected durable source evidence asset")
    return record


def ready(record: dict) -> None:
    qualification = record["termux_qualification"]
    require(qualification["status"] == "qualified",
            "hmmm: exact merged Stack qualifier and complete corpus receipt are still pending")
    forge = qualification["forge"]
    require(forge["repository"] == "The-Interdependency/stack" and exact_hex(forge["commit"], 40),
            "qualifier must name an exact Stack commit")
    require(safe_relative(forge["script"]) and safe_relative(forge["receipt"]) and
            exact_hex(forge["receipt_sha256"], 64) and exact_hex(forge["script_sha256"], 64),
            "qualifier code or receipt is unresolved")
    require(forge["receipt_mode"] == "source-candidate", "prerequisite receipt mode must remain explicit")
    ci = forge["prerequisite_ci"]
    require(ci["repository"] == forge["repository"] and exact_hex(ci["head_commit"], 40) and
            all(type(ci[key]) is int and ci[key] > 0 for key in ("run_id", "run_attempt", "artifact_id")) and
            all(exact_hex(ci[key], 64) for key in ("archive_sha256", "wheel_receipt_sha256",
                "sdist_receipt_sha256", "qualification_sha256", "observations_sha256")) and
            ci["wheel_receipt_sha256"] == forge["receipt_sha256"], "candidate prerequisite CI identity is incomplete")
    corpus = qualification["corpus"]
    require(corpus["repository"] == "The-Interdependency/termux-app" and
            exact_hex(corpus["commit"], 40) and exact_hex(corpus["tree"], 40),
            "corpus must name an exact commit and tree")
    require(corpus["files"] == 208 and corpus["languages"] == {"java": 205, "c": 2, "cpp": 1},
            "current corpus inventory must contain all 208 files")
    ucns = qualification["ucns"]
    require(ucns["repository"] == "The-Interdependency/ucns" and exact_hex(ucns["commit"], 40),
            "native geometry producer is unresolved")
    consumer = record["consumer_qualification"]
    require(consumer["repository"] == "The-Interdependency/pubskill-lib" and
            all(exact_hex(consumer[key], 40) for key in ("commit", "skill_lib_commit", "stack_witness_commit")),
            "consumer qualification requires exact source identities")
    require(all(exact_hex(sha, 40) for sha in record["installed_test_producers"].values()),
            "installed tests require exact producer identities")


def lock_text(record: dict) -> str:
    return ("".join(f"{record['artifacts'][kind]['sha256']}  {record['artifacts'][kind]['filename']}\n"
                    for kind in ("wheel", "sdist")) +
            f"{record['source_ci']['archive_sha256']}  {record['source_ci']['release_asset']}\n")


def verify_lock(record: dict, path: Path) -> None:
    require(path.read_text(encoding="ascii") == lock_text(record), "release lock differs from artifact identities")


def verify_junit(path: Path, expected_tests: int) -> None:
    suites = list(ET.parse(path).getroot().iter("testsuite"))
    require(bool(suites), "missing executed test suite")
    totals = {key: sum(int(suite.attrib.get(key, "0")) for suite in suites)
              for key in ("tests", "failures", "errors", "skipped")}
    require(totals == {"tests": expected_tests, "failures": 0, "errors": 0, "skipped": 0},
            f"installed suite is incomplete: {totals}")


def verify_source(record: dict, folder: Path) -> None:
    ci, source = record["source_ci"], record["source"]
    origin = read_json(folder / "origin.json") if (folder / "origin.json").exists() else {"kind": "actions"}
    if origin["kind"] == "published-release":
        require(origin == {"kind": "published-release", "repository": source["repository"],
                           "tag": record["tag"], "source_commit": source["commit"]},
                "published source origin differs")
        published = folder / "published"
        require(read_json(published / (record["tag"] + ".json")) == record,
                "published candidate manifest differs")
        verify_lock(record, published / (record["tag"] + ".sha256"))
        require(digest(published / ci["release_asset"]) == ci["archive_sha256"],
                "published source evidence differs")
        for row in record["artifacts"].values():
            require(digest(published / row["filename"]) == row["sha256"],
                    "published distribution differs")
    else:
        require(origin == {"kind": "actions"}, "unrecognized source origin")
        run = read_json(folder / "run.json")
        require((run["id"], run["run_attempt"], run["head_sha"], run["head_branch"], run["event"],
                 run["status"], run["conclusion"], run["path"], run["repository"]["full_name"]) ==
                (ci["run_id"], ci["run_attempt"], source["commit"], "main", "push",
                 "completed", "success", ci["workflow"], source["repository"]),
                "source CI identity or successful completion differs")
        entries = read_json(folder / "artifacts.json")["artifacts"]
        matching = [entry for entry in entries if entry["id"] == ci["artifact_id"]]
        require(len(matching) == 1, "exact source artifact is missing or duplicated")
        artifact = matching[0]
        origin = artifact["workflow_run"]
        require((artifact["name"], artifact["expired"], artifact["digest"], artifact["size_in_bytes"],
                 origin["id"], origin["head_sha"], origin["head_branch"]) ==
                (ci["artifact_name"], False, "sha256:" + ci["archive_sha256"], ci["archive_size"],
                 ci["run_id"], source["commit"], "main"),
                "source artifact metadata differs")
    archive = folder / "archive.zip"
    require(archive.stat().st_size == ci["archive_size"] and digest(archive) == ci["archive_sha256"],
            "source artifact ZIP differs")
    expected = dict(ci["evidence"])
    expected.update({"dist/" + row["filename"]: row["sha256"] for row in record["artifacts"].values()})
    destination = folder / "source"
    with zipfile.ZipFile(archive) as packed:
        require(len(packed.namelist()) == len(set(packed.namelist())), "duplicate archive member")
        for name, sha in expected.items():
            data = packed.read(name)
            require(hashlib.sha256(data).hexdigest() == sha, f"source evidence differs: {name}")
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    source_manifest = read_json(destination / "source-manifest.json")
    require(source_manifest["version"] == record["version"] and
            len(source_manifest["files"]) == ci["installed_runtime_files"], "source inventory differs")
    for kind, row in record["artifacts"].items():
        artifact_file = destination / "dist" / row["filename"]
        require(artifact_file.stat().st_size == row["size"], "distribution size differs")
        package = read_json(destination / f"{kind}-package.json")
        require(package == expected_package(record, kind), f"source {kind} installation receipt differs")
        verify_junit(destination / f"{kind}.xml", ci["installed_tests_per_artifact"])


def expected_package(record: dict, kind: str) -> dict:
    ci, artifact = record["source_ci"], record["artifacts"][kind]
    return {"artifact": artifact["filename"], "artifact_sha256": artifact["sha256"],
            "console_scripts": ci["console_scripts"], "files": ci["installed_runtime_files"],
            "source_manifest_sha256": ci["evidence"]["source-manifest.json"],
            "status": "passed", "version": record["version"]}


def canonical_digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def observations(qualification: dict) -> dict:
    # This projection is declared by the pinned Stack qualifier. Every other
    # field, including all per-file and native observations, stays in the comparison.
    return {key: value for key, value in qualification.items()
            if key not in ("package_verification", "packages", "work_graph_sha256")}


def verify_corpus(record: dict, folder: Path) -> None:
    expected = record["termux_qualification"]
    reference_path = folder / "prerequisite-termux.json"
    require(digest(reference_path) == expected["forge"]["receipt_sha256"],
            "Stack prerequisite receipt differs")
    reference = read_json(reference_path)
    prerequisite = expected["forge"]["prerequisite_ci"]
    require(reference["qualification_sha256"] == prerequisite["qualification_sha256"] and
            reference["observations_sha256"] == prerequisite["observations_sha256"],
            "candidate prerequisite differs from its recorded CI payload")
    contract = read_json(folder / "termux-contract.json")
    packages = {name: {key: spec[key] for key in ("commit", "version", "runtime_files_sha256")}
                for name, spec in contract["packages"].items()}
    require(packages["uchc"]["commit"] == record["source"]["commit"] and
            packages["uchc"]["version"] == record["version"] and
            packages["ucns"]["commit"] == expected["ucns"]["commit"],
            "qualifier package sources differ")
    graph = contract["work_graph"]
    require(graph["work_graph_sha256"] == canonical_digest(
        {key: graph[key] for key in ("repositories", "boundaries")}), "frozen work graph differs")
    records = {kind: read_json(folder / f"{kind}-termux.json") for kind in ("wheel", "sdist")}
    for kind, receipt in [("prerequisite", reference), *records.items()]:
        require(receipt["schema"] == "uchc.termux-corpus-receipt/1", "unknown corpus receipt schema")
        q = receipt["qualification"]
        require(receipt["qualification_sha256"] == canonical_digest(q) and
                receipt["observations_sha256"] == canonical_digest(observations(q)),
                "corpus receipt digest differs")
        require(q["contract_sha256"] == canonical_digest(contract) and q["packages"] == packages,
                "corpus contract or package provenance differs")
        corpus = expected["corpus"]
        require((q["repository"], q["commit"], q["tree"], q["file_count"], q["scope"], q["status"],
                 q["source_bytes"], q["recovered_bytes"]) ==
                (corpus["repository"], corpus["commit"], corpus["tree"], corpus["files"],
                 "physical-and-fixed-native", "passed", corpus["source_bytes"], corpus["source_bytes"]),
                "corpus scope, identity or recovery total differs")
        require({language: row["files"] for language, row in q["languages"].items()} == corpus["languages"] and
                len(q["files"]) == corpus["files"] and
                len({row["path"] for row in q["files"]}) == corpus["files"] and
                q["ordered_file_receipts_sha256"] == canonical_digest(q["files"]),
                "complete ordered corpus inventory differs")
        require(all(row["source_sha256"] == row["recovered_sha256"] and row["bytes"] == row["recovered_bytes"]
                    for row in q["files"]) and q["native_witnesses"]["status"] == "passed" and
                {"java", "c"} <= set(q["native_witnesses"]), "recovery or required native witnesses are incomplete")
        verification = q["package_verification"]
        if kind == "prerequisite":
            require(verification["mode"] == "source-candidate" and
                    verification["repository"] == record["source"]["repository"] and
                    verification["commit"] == record["source"]["commit"] and
                    verification["tree"] == record["source"]["tree"] and
                    verification["source_manifest_sha256"] == record["source_ci"]["evidence"]["source-manifest.json"],
                    "candidate prerequisite was relabeled or built from another source")
        else:
            artifact = record["artifacts"][kind]
            require(receipt["archive"] == {"kind": kind, "filename": artifact["filename"], "sha256": artifact["sha256"]},
                    "frozen corpus receipt used another archive")
            require(verification == {"mode": "frozen-a11"} and q["work_graph_sha256"] == graph["work_graph_sha256"],
                    "frozen artifact provenance differs")
            require(observations(q) == observations(reference["qualification"]),
                    "complete frozen corpus observations differ from the candidate prerequisite")
    require(records["wheel"]["qualification"] == records["sdist"]["qualification"],
            "complete frozen wheel and sdist payloads differ")


def verify_current(record: dict, folder: Path) -> None:
    ready(record)
    for kind in ("wheel", "sdist"):
        require(read_json(folder / f"{kind}-package.json") == expected_package(record, kind),
                f"fresh {kind} installation differs from the candidate")
        verify_junit(folder / f"{kind}.xml", record["source_ci"]["installed_tests_per_artifact"])
        require((folder / f"{kind}-termux.json").is_file(), f"fresh {kind} corpus receipt is missing")
    require(read_json(folder / "pubskill-uchc-package.json") == expected_package(record, "wheel"),
            "consumer did not use the exact candidate wheel")
    verify_junit(folder / "pubskill.xml", record["consumer_qualification"]["test_count"])
    consumer = record["consumer_qualification"]
    require(read_json(folder / "pubskill-install.json") == {
        "repository": consumer["repository"], "source_commit": consumer["commit"], "version": consumer["version"],
        "installation": "noneditable", "imports": "installed-package",
        "skill_lib_commit": consumer["skill_lib_commit"], "stack_witness_commit": consumer["stack_witness_commit"]},
        "consumer installation provenance differs")
    verify_corpus(record, folder)


def verify_reviewed_scope(record: dict, root: Path, changed: set[str]) -> None:
    publication = record["publication"]
    require(changed and changed <= set(publication["reviewed_change_paths"]),
            "publishing diff contains unreviewed paths")
    required = publication["required_workflows"]
    optional = publication["not_triggered_workflows"]
    require(len(required) == len(set(required)) and not set(required) & set(optional),
            "workflow prerequisites overlap or repeat")
    actual = {path.relative_to(root).as_posix() for path in (root / ".github/workflows").glob("*.yml")}
    actual |= {path.relative_to(root).as_posix() for path in (root / ".github/workflows").glob("*.yaml")}
    require(actual == set(required) | set(optional) | {publication["workflow"]},
            "workflow inventory changed; review release prerequisites")
    # The reviewed filtered lanes require these concrete changed files.
    require({"README.md", "docs/MIGRATION.md"} <= changed,
            "README and migration projections must trigger their reviewed same-head gates")


def workflow_state(record: dict, runs: list[dict], head: str) -> tuple[list[str], list[dict]]:
    publication = record["publication"]
    latest = {}
    for run in runs:
        if run["head_sha"] != head or run["event"] != "push" or run["head_branch"] != "main":
            continue
        path = run["path"]
        if path == publication["workflow"]:
            continue
        previous = latest.get(path)
        if previous is None or (run["id"], run["run_attempt"]) > (previous["id"], previous["run_attempt"]):
            latest[path] = run
    required = set(publication["required_workflows"]) | set(latest)
    pending, passed = [], []
    for path in sorted(required):
        run = latest.get(path)
        if run is None or run["status"] != "completed":
            pending.append(path)
            continue
        require(run["conclusion"] == "success", f"same-head prerequisite failed: {path}: {run['conclusion']}")
        passed.append({key: run[key] for key in
                       ("id", "run_attempt", "path", "head_sha", "event", "head_branch", "status", "conclusion")})
    return pending, passed


def gh_json(endpoint: str) -> object:
    return json.loads(subprocess.check_output(["gh", "api", endpoint], text=True))


def workflow_runs(repo: str, head: str) -> list[dict]:
    pages = json.loads(subprocess.check_output(
        ["gh", "api", "--paginate", "--slurp",
         f"repos/{repo}/actions/runs?head_sha={head}&event=push&per_page=100"], text=True))
    return [run for page in pages for run in page["workflow_runs"]]


def wait_ci(record: dict, root: Path, event_path: Path, head: str, output: Path) -> None:
    ready(record)
    require(exact_hex(head, 40), "publishing commit is not exact")
    event = read_json(event_path)
    require(event["after"] == head and event["ref"] == "refs/heads/main", "unexpected publishing event")
    before = event["before"]
    require(exact_hex(before, 40) and before != "0" * 40, "publishing push baseline is unresolved")
    changed = set(subprocess.check_output(
        ["git", "-C", str(root), "diff", "--name-only", before, head], text=True).splitlines())
    verify_reviewed_scope(record, root, changed)
    repo = record["source"]["repository"]
    last_pending = None
    while True:
        pending, passed = workflow_state(record, workflow_runs(repo, head), head)
        if not pending:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps({"schema": "uchc.release-prerequisites/1", "head_sha": head,
                "changed_paths": sorted(changed), "required_workflows": publication_list(record),
                "not_triggered_workflows": record["publication"]["not_triggered_workflows"],
                "passed": passed}, indent=2) + "\n")
            return
        if pending != last_pending:
            print("Waiting for same-head workflows: " + ", ".join(pending), flush=True)
            last_pending = pending
        time.sleep(20)


def publication_list(record: dict) -> list[str]:
    return record["publication"]["required_workflows"]


def optional_api(endpoint: str) -> dict | None:
    result = subprocess.run(["gh", "api", endpoint], text=True, capture_output=True)
    if result.returncode:
        require("(HTTP 404)" in result.stderr, "GitHub query failed: " + result.stderr.strip())
        return None
    return json.loads(result.stdout)


def verify_tag(record: dict, *, allow_missing: bool) -> None:
    repo, tag = record["publication"]["repository"], record["tag"]
    reference = optional_api(f"repos/{repo}/git/ref/tags/{tag}")
    if reference is None:
        require(allow_missing, "published release tag is missing")
        return
    obj = reference["object"]
    seen = set()
    while obj["type"] == "tag":
        require(obj["sha"] not in seen, "cyclic annotated tag")
        seen.add(obj["sha"])
        obj = gh_json(f"repos/{repo}/git/tags/{obj['sha']}")["object"]
    require(obj["type"] == "commit" and obj["sha"] == record["source"]["commit"],
            "immutable release tag has a different source target")


def published_names(record: dict) -> set[str]:
    tag = record["tag"]
    return ({row["filename"] for row in record["artifacts"].values()} |
            {tag + ".json", tag + ".sha256", record["source_ci"]["release_asset"],
             tag + "-wheel-termux.json", tag + "-sdist-termux.json", tag + "-verification.sha256"})


def verify_release_index(record: dict, release: dict) -> None:
    require(release["tag_name"] == record["tag"] and release["draft"] is False and release["prerelease"] is True,
            "published release identity or status differs")
    require({asset["name"] for asset in release["assets"]} == published_names(record) and
            len(release["assets"]) == len(published_names(record)), "published release asset inventory differs")


def retrieve(record: dict, manifest_path: Path, folder: Path) -> None:
    """Bootstrap once from Actions; prefer the durable immutable public release thereafter."""
    ready(record)
    folder.mkdir(parents=True, exist_ok=True)
    repo, ci, tag = record["publication"]["repository"], record["source_ci"], record["tag"]
    existing = optional_api(f"repos/{repo}/releases/tags/{tag}")
    verify_tag(record, allow_missing=existing is None)
    if existing is not None:
        verify_release_index(record, existing)
        published = folder / "published"
        published.mkdir()
        subprocess.run(["gh", "release", "download", tag, "--repo", repo, "--dir", str(published)], check=True)
        for local in (manifest_path, manifest_path.with_suffix(".sha256")):
            require((published / local.name).read_bytes() == local.read_bytes(),
                    "published release manifest or lock differs")
        shutil.copyfile(published / ci["release_asset"], folder / "archive.zip")
        origin = {"kind": "published-release", "repository": repo, "tag": tag,
                  "source_commit": record["source"]["commit"]}
    else:
        endpoints = {
            "run.json": f"repos/{repo}/actions/runs/{ci['run_id']}",
            "artifacts.json": f"repos/{repo}/actions/runs/{ci['run_id']}/artifacts?per_page=100",
            "archive.zip": f"repos/{repo}/actions/artifacts/{ci['artifact_id']}/zip",
        }
        for name, endpoint in endpoints.items():
            with (folder / name).open("wb") as output:
                subprocess.run(["gh", "api", endpoint], stdout=output, check=True)
        origin = {"kind": "actions"}
    (folder / "origin.json").write_text(json.dumps(origin, sort_keys=True) + "\n")
    verify_source(record, folder)


def prepare_assets(record: dict, manifest_path: Path, folder: Path) -> list[Path]:
    publication = folder / "publication"
    publication.mkdir(exist_ok=True)
    archive = publication / record["source_ci"]["release_asset"]
    shutil.copyfile(folder / "archive.zip", archive)
    receipts = []
    for kind in ("wheel", "sdist"):
        target = publication / f"{record['tag']}-{kind}-termux.json"
        shutil.copyfile(folder / "current" / f"{kind}-termux.json", target)
        receipts.append(target)
    lock = publication / (record["tag"] + "-verification.sha256")
    lock.write_text("".join(f"{digest(path)}  {path.name}\n" for path in receipts), encoding="ascii")
    return ([folder / "source/dist" / row["filename"] for row in record["artifacts"].values()] +
            [manifest_path, manifest_path.with_suffix(".sha256"), archive, *receipts, lock])


def publish(record: dict, manifest_path: Path, folder: Path, head: str) -> None:
    ready(record)
    require(exact_hex(head, 40), "publishing commit is not exact")
    verify_source(record, folder)
    verify_current(record, folder / "current")
    verify_lock(record, manifest_path.with_suffix(".sha256"))
    checks = read_json(folder / "publication-checks.json")
    require(checks["schema"] == "uchc.release-prerequisites/1" and checks["head_sha"] == head,
            "publication prerequisites are for a different commit")
    pending, _ = workflow_state(record, checks["passed"], head)
    require(not pending, "publication prerequisites are incomplete")
    repo, tag = record["publication"]["repository"], record["tag"]
    release = optional_api(f"repos/{repo}/releases/tags/{tag}")
    if (folder / "origin.json").exists() and read_json(folder / "origin.json")["kind"] == "published-release":
        require(release is not None, "previously published release disappeared; refuse to recreate it")
    verify_tag(record, allow_missing=release is None)
    assets = prepare_assets(record, manifest_path, folder)
    pending, _ = workflow_state(record, workflow_runs(repo, head), head)
    require(not pending, "a same-head prerequisite became pending before publication")
    if release is None:
        with tempfile.TemporaryDirectory() as temporary:
            notes = Path(temporary) / "notes.md"
            notes.write_text(record["publication"]["notes"] + "\n", encoding="utf-8")
            subprocess.run(["gh", "release", "create", tag, *map(str, assets), "--repo", repo,
                "--target", record["source"]["commit"], "--prerelease",
                "--title", f"UCHC {record['version']}", "--notes-file", str(notes)], check=True)
        release = gh_json(f"repos/{repo}/releases/tags/{tag}")
    verify_release_index(record, release)
    verify_tag(record, allow_missing=False)
    with tempfile.TemporaryDirectory() as temporary:
        subprocess.run(["gh", "release", "download", tag, "--repo", repo, "--dir", temporary], check=True)
        for asset in assets:
            require((Path(temporary) / asset.name).read_bytes() == asset.read_bytes(),
                    f"immutable published asset differs: {asset.name}")
    print(f"Verified immutable release {repo}/{tag}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("retrieve", "source", "ready", "current", "wait-ci", "publish"))
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--event", type=Path)
    parser.add_argument("--head")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    record = manifest(args.manifest)
    verify_lock(record, args.manifest.with_suffix(".sha256"))
    if args.command == "ready":
        ready(record)
    elif args.command == "retrieve":
        retrieve(record, args.manifest, args.folder)
    elif args.command == "source":
        verify_source(record, args.folder)
    elif args.command == "current":
        verify_current(record, args.folder)
    elif args.command == "wait-ci":
        wait_ci(record, args.root, args.event, args.head, args.out)
    else:
        publish(record, args.manifest, args.folder, args.head)


if __name__ == "__main__":
    main()
