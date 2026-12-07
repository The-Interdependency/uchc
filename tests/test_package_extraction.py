# ratios: loc_comments=213:16 imports_exports=6:7 calls_definitions=114:8
# === CHECKS ===
# id: scoped_package_extraction_check
#   proves: uchc_package_extraction_complete, uchc_package_extraction_no_authority_transfer
#   call: self::test_scoped_override_preserves_the_package_baseline
#   requires: pytest, git
#   timeout: 60
#   mutates: filesystem
#   cleanup: tmp_path
# id: scoped_package_extraction_rejection_check
#   proves: uchc_package_extraction_complete
#   call: self::test_override_cannot_hide_wrong_source_or_target_bytes
#   requires: pytest, git
#   timeout: 60
#   mutates: filesystem
#   cleanup: tmp_path
# === END CHECKS ===
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess

import pytest

TOOLS = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'tools/verify_package_extraction.py'))
VERIFY = TOOLS['verify']


@pytest.fixture
def package(tmp_path):
    forge, root = tmp_path/'forge', tmp_path/'package'
    forge.mkdir()
    def git(*args):
        return subprocess.check_output(['git','-C',str(forge),'-c','user.name=Fixture',
                                        '-c','user.email=fixture@example.invalid','-c','commit.gpgsign=false',
                                        *args],stderr=subprocess.DEVNULL,text=True).strip()
    git('init','-q')
    directory=forge/'research/english-gonol/english_gonol'
    directory.mkdir(parents=True)
    (directory/'changed.py').write_text('value = 1\n')
    (directory/'unchanged.py').write_text('value = 3\n')
    git('add','.')
    git('commit','-qm','baseline')
    base=git('rev-parse','HEAD')
    (directory/'changed.py').write_text('value = 2\n')
    git('add','.')
    git('commit','-qm','scoped increment')
    increment=git('rev-parse','HEAD')
    files=[]
    for name in ('changed.py','unchanged.py'):
        target=root/'human/english/english_gonol'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((directory/name).read_bytes())
        digest=sha256(target.read_bytes()).hexdigest()
        item={'source':str((directory/name).relative_to(forge)),
              'target':str(target.relative_to(root)), 'kind':'runtime',
              'source_sha256':digest,'target_sha256':digest,'adaptation':None}
        if name=='changed.py':item['source_commit']=increment
        files.append(item)
    record={'schema':'uchc.package-extraction','version':'1.1.0','source_commit':base,
            'authority_transfer':False,'files':files,'forge_only':[]}
    (root/'docs').mkdir()
    manifest=root/'docs/package-extraction.json'
    manifest.write_text(json.dumps(record))
    return forge,root,manifest,record,increment


def test_scoped_override_preserves_the_package_baseline(package):
    forge,root,_,record,increment=package
    result=VERIFY(forge,root)
    assert result['source_commit']==record['source_commit']
    assert result['runtime_files']==result['files']==2
    assert result['source_commit_overrides']=={'human/english/english_gonol/changed.py':increment}
    assert result['standing']=='exact extraction; graduation gates remain separate'


def test_override_cannot_hide_wrong_source_or_target_bytes(package):
    forge,root,manifest,record,increment=package
    record['files'][0].pop('source_commit')
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError,match='producer digest mismatch'):
        VERIFY(forge,root)
    record['files'][0]['source_commit']=increment
    manifest.write_text(json.dumps(record))
    (root/record['files'][0]['target']).write_text('forged = True\n')
    with pytest.raises(ValueError,match='extracted digest mismatch'):
        VERIFY(forge,root)

def test_cpp_runtime_must_exist_at_the_new_domain_pin(package):
    forge, root, manifest, record, increment = package
    record.update(version="1.2.0", cpp_source_commit=increment)
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError, match=r"C\+\+ runtime"):
        VERIFY(forge, root)

    module = forge/"research/cpp-gonol/cpp_gonol/new.py"
    module.parent.mkdir(parents=True)
    module.write_text("cpp = True\n")
    subprocess.run(["git", "-C", str(forge), "add", "."], check=True)
    subprocess.run(["git", "-C", str(forge), "-c", "user.name=Fixture", "-c",
                    "user.email=fixture@example.invalid", "commit", "-qm", "new language"], check=True)
    record["cpp_source_commit"] = subprocess.check_output(
        ["git", "-C", str(forge), "rev-parse", "HEAD"], text=True).strip()
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError, match=r"C\+\+ runtime"):
        VERIFY(forge, root)
    dest = root/"programming/cpp/cpp_gonol/new.py"
    dest.parent.mkdir(parents=True)
    dest.write_bytes(module.read_bytes())
    digest = sha256(dest.read_bytes()).hexdigest()
    record["files"].append({"kind": "runtime", "source": str(module.relative_to(forge)),
                            "target": str(dest.relative_to(root)), "source_commit": record["cpp_source_commit"],
                            "source_sha256": digest, "target_sha256": digest, "adaptation": None})
    manifest.write_text(json.dumps(record))
    assert VERIFY(forge, root)["runtime_files"] == 3


@pytest.mark.parametrize(("domain", "version", "predecessors"), [
    ("java", "1.3.0", ("cpp",)),
    ("c", "1.4.0", ("cpp", "java")),
    ("rust", "1.5.0", ("cpp", "java", "c")),
])
def test_exact_language_profile_requires_complete_test_and_target_inventory(
    package, domain, version, predecessors,
):
    forge, root, manifest, record, _ = package
    sources = []
    for prior in predecessors:
        sources.append((prior, f"{prior}_gonol/entry.py", "runtime"))
        if prior != "cpp":
            sources.append((prior, "tests/test_source.py", "test"))
    sources.extend([
        (domain, f"{domain}_gonol/entry.py", "runtime"),
        (domain, "tests/test_source.py", "test"),
        (domain, "tests/test_bindings.py", "test"),
    ])
    entries = []
    for entry_domain, name, kind in sources:
        source = Path("research") / f"{entry_domain}-gonol" / name
        target = Path("programming") / entry_domain / name
        data = f"# {name}\n".encode()
        for path in (forge / source, root / target):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        digest = sha256(data).hexdigest()
        entries.append({"kind": kind, "source": source.as_posix(), "target": target.as_posix(),
                        "source_sha256": digest, "target_sha256": digest, "adaptation": None})
    subprocess.run(["git", "-C", str(forge), "add", "research"], check=True)
    subprocess.run(["git", "-C", str(forge), "-c", "user.name=Fixture", "-c",
                    "user.email=fixture@example.invalid", "commit", "-qm", "add domains"], check=True)
    commit = subprocess.check_output(["git", "-C", str(forge), "rev-parse", "HEAD"], text=True).strip()
    record["version"] = version
    for entry_domain, _, _ in sources:
        record[f"{entry_domain}_source_commit"] = commit
    for item in entries:
        item["source_commit"] = commit
    record["files"].extend(entries[:-1])
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="test extraction is incomplete"):
        VERIFY(forge, root)
    record["files"].append(entries[-1])
    manifest.write_text(json.dumps(record))
    assert VERIFY(forge, root)["runtime_files"] == (2 + len(predecessors) + 1)
    extra = root / "programming" / domain / f"{domain}_gonol" / "extra.py"
    extra.write_text("local = True\n")
    with pytest.raises(ValueError, match="target inventory differs"):
        VERIFY(forge, root)
    extra.unlink()
    entries[-1]["target"] = entries[-2]["target"]
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="preserve the forge path"):
        VERIFY(forge, root)


def test_punctuation_increment_binds_both_runtime_and_tests(package):
    forge, root, _, record, _ = package
    entries = []
    for relative, kind in [("english_gonol/punctuation.py", "runtime"),
                           ("english_gonol/punctuation_geometry.py", "runtime"),
                           ("tests/test_punctuation_geometry.py", "test")]:
        source = Path("research/english-gonol") / relative
        target = Path("human/english") / relative
        for path in (forge / source, root / target):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# punctuation fixture\n")
        entries.append({"source": source.as_posix(), "target": target.as_posix(),
                        "adaptation": None, "kind": kind})
    subprocess.run(["git", "-C", str(forge), "add", "research"], check=True)
    subprocess.run(["git", "-C", str(forge), "-c", "user.name=Fixture", "-c",
                    "user.email=fixture@example.invalid", "commit", "-qm", "add punctuation"], check=True)
    revision = subprocess.check_output(["git", "-C", str(forge), "rev-parse", "HEAD"], text=True).strip()
    record["punctuation_source_commit"] = revision
    for entry in entries:
        entry["source_commit"] = revision
    record["files"].extend(entries[:2])
    verify_scope = TOOLS["punctuation_inventory"]
    with pytest.raises(ValueError, match="incomplete"):
        verify_scope(forge, root, record)
    record["files"].append(entries[2])
    assert verify_scope(forge, root, record) == {entries[i]["source"] for i in (0, 1)}
    entries[2]["source_commit"] = record["source_commit"]
    with pytest.raises(ValueError, match="source revision"):
        verify_scope(forge, root, record)


def test_construction_inventory_requires_the_pinned_runtime_and_forge_tests(tmp_path):
    check = TOOLS["physical_inventory"]
    pin = "a" * 40
    entries = []
    for source, target, kind in (
        ("integration/uchc/grammar_inventory/void.py", "shared/uchc_construction/__init__.py", "runtime"),
        ("research/rust-gonol/rust_gonol/ordered_ir.py", "shared/uchc_construction/ordered_tree.py", "runtime"),
        ("integration/uchc/skill_resolver/geometry.py", "shared/uchc_construction/records.py", "runtime"),
        ("integration/uchc/skill_resolver/test_geometry.py", "tests/test_record_construction.py", "test"),
        ("integration/uchc/grammar_inventory/test_void.py", "tests/test_physical_construction.py", "test"),
    ):
        path = tmp_path / target
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# fixture\n")
        entries.append(dict(source=source, target=target, source_commit=pin,
                            kind=kind, adaptation="public API extraction"))
    manifest = dict(physical_source_commit=pin, files=entries)
    assert check(tmp_path, manifest) == {entry["source"] for entry in entries if entry["kind"] == "runtime"}
    with pytest.raises(ValueError, match="incomplete"):
        check(tmp_path, dict(manifest, files=entries[:-1]))
    with pytest.raises(ValueError, match="source pin"):
        check(tmp_path, dict(manifest, physical_source_commit="b" * 40))
    package = tmp_path / "shared/uchc_construction"
    extra = package / "undeclared.py"
    extra.touch()
    with pytest.raises(ValueError, match="target inventory differs"):
        check(tmp_path, manifest)
    extra.unlink()

    manifest["version"] = "1.9.0"
    (package / "parts.py").touch()
    for group in ("graphs", "parts"):
        directory = package / "data" / group
        directory.mkdir(parents=True)
        for language in ("c", "cpp", "fortran", "java", "python", "ruby", "rust", "typescript"):
            (directory / f"{language}.json").touch()
    (package / "data/catalog.json").touch()
    expected_sources = {entry["source"] for entry in entries if entry["kind"] == "runtime"}
    assert check(tmp_path, manifest) == expected_sources
    (package / "data/graphs/java.json").unlink()
    with pytest.raises(ValueError, match="target inventory differs"):
        check(tmp_path, manifest)

# ratios: loc_comments=213:16 imports_exports=6:7 calls_definitions=114:8
