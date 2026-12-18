# ratios: loc_comments=200:40 imports_exports=5:4 calls_definitions=95:5
# SPDX-License-Identifier: FSL-1.1-ALv2
# === MODULE_BUILD ===
# id: uchc_package_extraction
#   module_name: verify_package_extraction
#   module_kind: verification-tool
#   summary: verify the complete runtime migration against exact forge Git objects
#   owner: The-Interdependency/uchc
#   public_surface: verify, CLI
#   storage_boundary: read-only Git objects and declared extraction files
#   network_boundary: none
#   user_data_boundary: public project source only
#   tests: package-completeness workflow; source inventory and digest verification
#   rollout: required package provenance gate
#   rollback: retain historical candidate identities
#   unresolved: release and scoped authority transition
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: uchc_package_extraction_complete
#   given: exact forge Git source and declared extraction inventory
#   then: reject missing runtime files, changed source bytes or unrecorded adaptations
# id: uchc_package_extraction_no_authority_transfer
#   given: matching source and target files
#   then: provenance verification grants no implementation or domain authority
# === END CONTRACTS ===
"""Verify the complete declared Stack runtime extraction without executing it.

Usage: python tools/verify_package_extraction.py /path/to/stack
Reads exact Git objects, so the forge may be checked out at a later commit.
The complete baseline inventory remains pinned by source_commit. A file-level
source_commit binds a separately scoped increment without silently migrating
other runtime files or domains. Both source and target digests still verify.
This proves byte provenance only; it does not transfer domain authority.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


# Last UCHC tree before the explicit removal of repository tests.
HISTORICAL = "6e7b9bf0781562d67070d5457c795cfa68e0f560"


def historical_bytes(root, target):
    return subprocess.check_output(["git", "-C", str(root), "show", HISTORICAL + ":" + target])


# These four local bindings consume the selected English profile. Both source
# and target digests are still checked below. Every other extraction in these
# two domains retains the original byte-for-byte policy.
_ENGLISH_PROFILE_ADAPTATIONS = {
    "human/english/english_gonol/punctuation.py",
    "human/english/english_gonol/punctuation_geometry.py",
    "programming/mermaid/mermaid_gonol/exporter.py",
    "programming/mermaid/mermaid_gonol/ordinal_views.py",
}


def _expected_adaptation(target):
    if target in _ENGLISH_PROFILE_ADAPTATIONS:
        return "Replay native local rays under the declared English or Unicode carrier, retaining historical origin-product reads."
    return None


def punctuation_inventory(forge: Path, root: Path, record: dict) -> set[str]:
    """Verify the complete punctuation profile at its own English forge revision."""
    revision = record["punctuation_source_commit"]
    if len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        raise ValueError("punctuation source requires an exact forge commit")
    source_root = "research/english-gonol/"
    target_root = root / "human/english"
    globs = ("english_gonol/punctuation*.py", "tests/test_punctuation*.py")
    paths = subprocess.check_output(
        ["git", "-C", str(forge), "ls-tree", "-r", "--name-only", revision, "--", source_root],
        text=True,
    ).splitlines()
    expected = {path for path in paths if any(Path(path).match(glob) for glob in globs)}
    entries = [item for item in record["files"]
               if item["source"].startswith(source_root) and
               any(Path(item["source"]).match(glob) for glob in globs)]
    test_suite = ("test_punctuation_geometry.py" if source_root + "english_gonol/punctuation_geometry.py" in expected
                  else "test_punctuation.py")
    if (not {source_root + "english_gonol/punctuation.py", source_root + "tests/" + test_suite} <= expected
            or len(entries) != len(expected) or {item["source"] for item in entries} != expected):
        raise ValueError("punctuation runtime and test extraction is incomplete")
    installed = {path.relative_to(target_root).as_posix() for glob in globs for path in target_root.glob(glob)}
    if installed != {path.removeprefix(source_root) for path in expected if "/tests/" not in path}:
        raise ValueError("punctuation target inventory differs from its forge extraction")
    for item in entries:
        relative = item["source"].removeprefix(source_root)
        kind = "runtime" if relative.startswith("english_gonol/") else "test"
        if (item.get("source_commit") != revision
                or item["adaptation"] != _expected_adaptation(item["target"])
                or item["kind"] != kind or item["target"] != "human/english/" + relative):
            raise ValueError("punctuation extraction must preserve its source revision, paths and kinds")
    return {item["source"] for item in entries if item["kind"] == "runtime"}


def physical_inventory(root: Path, record: dict) -> set[str]:
    """Bind the transferred public API and its adapted conformance tests to one forge."""
    revision = record["physical_source_commit"]
    if len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        raise ValueError("physical construction requires an exact forge commit")
    source_root = "integration/uchc/grammar_inventory/"
    runtime = source_root + "void.py"
    ordered = "research/rust-gonol/rust_gonol/ordered_ir.py"
    records = "integration/uchc/skill_resolver/geometry.py"
    expected = {
        runtime: ("shared/uchc_construction/__init__.py", "runtime"),
        ordered: ("shared/uchc_construction/ordered_tree.py", "runtime"),
        records: ("shared/uchc_construction/records.py", "runtime"),
        "integration/uchc/skill_resolver/test_geometry.py": ("tests/test_record_construction.py", "test"),
        source_root + "test_void.py": ("tests/test_physical_construction.py", "test"),
    }
    entries = [item for item in record["files"]
               if item["source"].startswith(source_root) or item["source"] in expected]
    if len(entries) != len(expected) or {item["source"] for item in entries} != set(expected):
        raise ValueError("physical construction extraction is incomplete")
    for item in entries:
        if ((item["target"], item["kind"]) != expected[item["source"]]
                or item.get("source_commit") != revision or not item.get("adaptation")):
            raise ValueError("physical construction extraction requires its source pin, paths and adaptation")
    installed = {path.relative_to(root).as_posix()
                 for path in (root / "shared/uchc_construction").rglob("*")
                 if path.is_file() and path.suffix in (".py", ".json")}
    expected_targets = {target for target, kind in expected.values() if kind == "runtime"}
    if record.get("version") == "1.9.0":
        # The catalog and its reader are generated/authored here. They do not
        # acquire forge provenance from the older physical construction files.
        package = "shared/uchc_construction/"
        languages = ("c", "cpp", "fortran", "java", "python", "ruby", "rust", "typescript")
        expected_targets.update({package + "parts.py", package + "data/catalog.json"})
        expected_targets.update(f"{package}data/{group}/{language}.json"
                                for group in ("parts", "graphs") for language in languages)
    if installed != expected_targets:
        raise ValueError("physical construction target inventory differs from its extraction")
    return {runtime, ordered, records}


def verify(forge: Path, root: Path) -> dict:
    record = json.loads((root / "docs/package-extraction.json").read_text())
    commit = record["source_commit"]
    paths = subprocess.check_output(
        ["git", "-C", str(forge), "ls-tree", "-r", "--name-only", commit,
         "research/english-gonol/english_gonol", "research/python-gonol/python_gonol"],
        text=True,
    ).splitlines()
    runtime = {p for p in paths if p.endswith((".py", ".json"))}
    versions = {
        "1.1.0": (), "1.2.0": ("cpp",), "1.3.0": ("cpp", "java"),
        "1.4.0": ("cpp", "java", "c"), "1.5.0": ("cpp", "java", "c", "rust"),
        "1.6.0": ("cpp", "java", "c", "rust"),
        "1.7.0": ("cpp", "java", "c", "rust", "mermaid"),
        "1.8.0": ("cpp", "java", "c", "rust", "mermaid"),
        "1.9.0": ("cpp", "java", "c", "rust", "mermaid"),
    }
    if record["version"] not in versions:
        raise ValueError("unsupported extraction inventory version")
    if ((root / "human/english/english_gonol/punctuation.py").exists()
            and record["version"] not in ("1.6.0", "1.7.0", "1.8.0", "1.9.0")):
        raise ValueError("punctuation extraction requires the versioned inventory")
    if (root / "programming/mermaid/mermaid_gonol").exists() and record["version"] not in ("1.7.0", "1.8.0", "1.9.0"):
        raise ValueError("Mermaid extraction requires the versioned inventory")
    if (root / "shared/uchc_construction").exists() and record["version"] not in ("1.8.0", "1.9.0"):
        raise ValueError("physical construction extraction requires the versioned inventory")
    physical = physical_inventory(root, record) if record["version"] in ("1.8.0", "1.9.0") else set()
    runtime.update(physical)
    if record["version"] in ("1.6.0", "1.7.0", "1.8.0", "1.9.0"):
        runtime.update(punctuation_inventory(forge, root, record))
    for domain in versions[record["version"]]:
        label = {"cpp": "C++", "java": "Java", "c": "C", "rust": "Rust", "mermaid": "Mermaid"}[domain]
        revision = record[f"{domain}_source_commit"]
        if len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
            raise ValueError(f"{label} source requires an exact forge commit")
        domain_root = f"research/{domain}-gonol/"
        package_root = domain_root + f"{domain}_gonol/"
        paths = subprocess.check_output(
            ["git", "-C", str(forge), "ls-tree", "-r", "--name-only", revision, "--", domain_root],
            text=True,
        ).splitlines()
        domain_runtime = {p for p in paths if p.startswith(package_root) and p.endswith((".py", ".json"))}
        entries = [item for item in record["files"] if item["source"].startswith(domain_root)
                   and item["source"] not in physical]
        pinned_runtime = {item["source"] for item in entries if item["kind"] == "runtime"
                          and item.get("source_commit") == revision}
        if not domain_runtime or domain_runtime != pinned_runtime:
            raise ValueError(f"{label} runtime extraction is incomplete or uses a different revision")
        runtime.update(domain_runtime)
        if domain in ("java", "c", "rust", "mermaid"):
            domain_tests = {p for p in paths if p.startswith(domain_root + "tests/") and p.endswith(".py")}
            pinned_tests = {item["source"] for item in entries if item["kind"] == "test"
                            and item.get("source_commit") == revision}
            if not domain_tests or domain_tests != pinned_tests:
                raise ValueError(f"{label} test extraction is incomplete or uses a different revision")
            for item in entries:
                expected_target = f"programming/{domain}/" + item["source"].removeprefix(domain_root)
                adapted = (item["kind"] == "runtime" and item.get("previous_target_sha256")
                           and item["adaptation"] and Path(expected_target).name in
                           (("__init__.py", "binding_views.py") if domain == "mermaid" else ("source.py", "bindings.py", "__main__.py")))
                if item["target"] != expected_target or (item["adaptation"] != _expected_adaptation(expected_target) and not adapted):
                    raise ValueError(f"{label} extraction must preserve the forge path and bytes")
            target_root = root / "programming" / domain
            installed_sources = {p.relative_to(root).as_posix()
                                 for folder in (f"{domain}_gonol", "tests")
                                 for p in (target_root / folder).rglob("*")
                                 if p.is_file() and p.suffix in (".py", ".json")}
            if installed_sources != {item["target"] for item in entries if item["kind"] == "runtime"}:
                raise ValueError(f"{label} target inventory differs from its forge extraction")
    declared = {item["source"] for item in record["files"] if item["kind"] == "runtime"}
    excluded = set(record["forge_only"])
    if runtime != declared | excluded or declared & excluded:
        raise ValueError("runtime extraction inventory is incomplete or overlapping")
    overrides = {}
    for item in record["files"]:
        source_commit = item.get("source_commit", commit)
        original = subprocess.check_output(
            ["git", "-C", str(forge), "show", source_commit + ":" + item["source"]]
        )
        path = root / item["target"]
        if item["kind"] == "test":
            if "tests" not in path.parts or path.exists():
                raise ValueError("unexpected retired target: " + item["target"])
            target = historical_bytes(root, item["target"])
        elif item["kind"] == "runtime":
            target = path.read_bytes()
        else:
            raise ValueError("unrecognized extraction kind")
        if "previous_target_sha256" in item:
            previous = historical_bytes(root, item["target"])
            if (not item["adaptation"] or item["kind"] != "runtime"
                    or hashlib.sha256(previous).hexdigest() != item["previous_target_sha256"]):
                raise ValueError("invalid adaptation lineage: " + item["target"])
        if hashlib.sha256(original).hexdigest() != item["source_sha256"]:
            raise ValueError("producer digest mismatch: " + item["source"])
        if hashlib.sha256(target).hexdigest() != item["target_sha256"]:
            raise ValueError("extracted digest mismatch: " + item["target"])
        if item["adaptation"] is None and original != target:
            raise ValueError("unrecorded extraction change: " + item["target"])
        if source_commit != commit:
            overrides[item["target"]] = source_commit
    if record["authority_transfer"] is not False:
        raise ValueError("extraction cannot transfer authority")
    return {"source_commit": commit, "files": len(record["files"]),
            "runtime_files": len(declared), "forge_only": len(excluded), "source_commit_overrides": overrides,
            "historical_target_commit": HISTORICAL,
            "archived_tests": sum(x["kind"] == "test" for x in record["files"]),
            "adapted_runtime": sum(bool(x["adaptation"]) and x["kind"] == "runtime"
                                   for x in record["files"]),
            "standing": "verified runtime lineage and historical test bytes, no test execution"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forge", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.forge, Path(__file__).resolve().parents[1]), sort_keys=True))
# ratios: loc_comments=200:40 imports_exports=5:4 calls_definitions=95:5
