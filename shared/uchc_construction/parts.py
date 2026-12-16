"""Enumerate qualified spellings and reopen their archived UCHC constructions."""
import base64
from copy import deepcopy
from dataclasses import dataclass, field
from functools import lru_cache
from hashlib import sha256
from importlib.resources import files
import json
import lzma

from uchc_construction import SUPPORTED_LANGUAGES, recover_glyph, spelling_slots
from uchc_construction.records import recover_record
from uchc_halving import replay_closed

__all__ = ("LanguagePart", "LanguageParts", "LanguageDeclaration", "CatalogGlyph", "language_parts")


def _read(*path):
    return files("uchc_construction").joinpath("data", *path).read_bytes()


@lru_cache(maxsize=1)
def _manifest():
    data = json.loads(_read("catalog.json"))
    if data["format"] != 1 or set(data["languages"]) != set(SUPPORTED_LANGUAGES):
        raise ValueError("language catalog manifest mismatch")
    return data["languages"]


def _resource(language, kind):
    data = _read(kind, language + ".json")
    if sha256(data).hexdigest() != _manifest()[language][kind + "_sha256"]:
        raise ValueError(f"{language} {kind} failed its catalog digest")
    return json.loads(data)


@lru_cache(maxsize=len(SUPPORTED_LANGUAGES))
def _graphs(language):
    archive = _resource(language, "graphs")
    if archive["compression"] != "xz+base64":
        raise ValueError(f"{language} graph compression differs")
    pool = json.loads(lzma.decompress(base64.b64decode(archive["data"], validate=True), format=lzma.FORMAT_XZ))
    expected = _manifest()[language]
    if (pool["format"] != 1 or len(pool["nodes"]) != expected["nodes"]
            or len(pool["frames"]) != expected["parts"] + expected["declarations"] + expected["glyphs"]):
        raise ValueError(f"{language} native graph inventory differs")
    return pool


def _packet(language, root):
    pool = _graphs(language)
    receipt, order, vectors = pool["frames"][root]
    header = pool["header"]
    graph = dict(header["graph"], root=root, receipt=receipt,
                 nodes=[{"receipt": key, "construction": pool["nodes"][key]} for key in order])
    return deepcopy(dict(header["packet"], graph=graph, vectors=vectors))


def _declaration_payload(language, category, row):
    # Separate the reusable pattern/token definition from the sites referencing it.
    definition = {key: value for key, value in row.items() if key != "uses"}
    return {"language": language, "category": category, "declaration": definition}


@dataclass(frozen=True, slots=True)
class LanguagePart:
    """One exact physical spelling with a prebuilt language-specific native root."""
    language: str
    spelling: str
    root: str
    _uses: tuple = field(repr=False, compare=False)

    @property
    def uses(self):
        """Source-qualified uses. One spelling can occur at multiple grammar addresses."""
        return deepcopy(self._uses)

    def record(self):
        """Return the complete native packet assembled from the archived interiors."""
        return _packet(self.language, self.root)

    def construct(self):
        """Replay the archived record and verify its language and physical spelling."""
        packet = self.record()
        frame = replay_closed(packet)
        if packet["graph"]["root"] != self.root:
            raise ValueError("language part native root mismatch")
        characters = []
        for child in frame.participants:
            name, scalar = child.interior.participants
            if name.interior.identity != self.language:
                raise ValueError("language part contains a foreign slot")
            characters.append(scalar.identity)
        if "".join(characters) != self.spelling:
            raise ValueError("language part native spelling mismatch")
        return frame


@dataclass(frozen=True, slots=True)
class CatalogGlyph:
    """A language/scalar slot appearing in at least one archived spelling."""
    language: str
    character: str
    root: str

    def record(self):
        item = _graphs(self.language)["glyphs"][self.character]
        return {"language": self.language, "identity": _packet(self.language, self.root),
                "glyph": deepcopy(item["glyph"]), "placement": deepcopy(item["placement"])}

    def construct(self):
        return recover_glyph(self.record())


@dataclass(frozen=True, slots=True)
class LanguageDeclaration:
    """A pattern, composite token rule or scanner declaration, distinct from entered text."""
    language: str
    kind: str
    root: str
    _category: str = field(repr=False)
    _row: dict = field(repr=False, compare=False)

    @property
    def definition(self):
        return deepcopy(self._row)

    def record(self):
        return _packet(self.language, self.root)

    def construct(self):
        packet = self.record()
        frame = replay_closed(packet)
        expected = _declaration_payload(self.language, self._category, self._row)
        if recover_record(frame) != expected or packet["graph"]["root"] != self.root:
            raise ValueError("language declaration native record mismatch")
        return frame

    def construct_member(self, text):
        """Construct an exact member of a source-proven Cartesian character family."""
        choices = self._row.get("choices")
        if not choices:
            raise ValueError("declaration has no exact per-position choices")
        if (not isinstance(text, str) or len(text) != len(choices)
                or any(char not in slot for char, slot in zip(text, choices, strict=True))):
            raise ValueError("spelling outside the declared character choices")
        return spelling_slots(self.language, text)


class LanguageParts:
    """The finite, source-qualified physical parts for a single language."""
    __slots__ = ("_language", "_inventory", "_parts", "_index")

    def __init__(self, language, inventory):
        self._language = language
        self._inventory = inventory
        self._parts = tuple(LanguagePart(language, row["spelling"], row["root"], tuple(row["uses"]))
                           for row in inventory["parts"])
        self._index = {part.spelling: part for part in self.parts}
        if (inventory["language"] != language or len(self._index) != len(self.parts)
                or len(self.parts) != _manifest()[language]["parts"]):
            raise ValueError(f"{language} part inventory differs")

    @property
    def language(self):
        return self._language

    @property
    def parts(self):
        return self._parts

    def __iter__(self):
        return iter(self.parts)

    def __len__(self):
        return len(self.parts)

    def lookup(self, spelling):
        """Look up an exact sequence of Unicode scalars; an unlisted spelling raises KeyError."""
        return self._index[spelling]

    def glyph(self, character):
        slot = _graphs(self.language)["glyphs"][character]
        return CatalogGlyph(self.language, character, slot["root"])

    @property
    def glyphs(self):
        return tuple(self.glyph(char) for char in _graphs(self.language)["glyphs"])

    @property
    def aliases(self):
        return deepcopy(tuple(row for row in self._inventory["families"] if row["kind"] == "anonymous_alias"))

    @property
    def declarations(self):
        pool = _graphs(self.language)
        return tuple(
            LanguageDeclaration(self.language, row.get("kind", category), root, category, row)
            for category in ("families", "externals")
            for row, root in zip(self._inventory.get(category, ()), pool["declarations"][category], strict=True)
        )

    @property
    def source(self):
        return deepcopy(self._inventory["source"])

    @property
    def families(self):
        return deepcopy(tuple(self._inventory["families"]))

    @property
    def externals(self):
        return deepcopy(tuple(self._inventory["externals"]))


@lru_cache(maxsize=len(SUPPORTED_LANGUAGES))
def language_parts(language):
    """Read one installed catalog. Enumerating parts requires no native parser or checkout."""
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"UNSUPPORTED_LANGUAGE: {language}")
    return LanguageParts(language, _resource(language, "parts"))


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", choices=SUPPORTED_LANGUAGES)
    parser.add_argument("spelling", nargs="?", help="exact spelling to look up")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--record", action="store_true", help="emit the complete native spelling graph")
    group.add_argument("--declarations", action="store_true", help="list pattern, token and scanner declarations")
    args = parser.parse_args()
    catalog = language_parts(args.language)
    if args.spelling is not None:
        if args.declarations:
            parser.error("--declarations takes a language only")
        try:
            part = catalog.lookup(args.spelling)
        except KeyError:
            parser.error(f"spelling outside the {args.language} inventory: {args.spelling!r}")
        output = part.record() if args.record else {
            "language": part.language, "spelling": part.spelling, "root": part.root, "uses": part.uses}
    elif args.record:
        parser.error("--record requires a spelling")
    elif args.declarations:
        output = [{"root": item.root, "kind": item.kind, "definition": item.definition}
                  for item in catalog.declarations]
    else:
        output = [part.spelling for part in catalog]
    print(json.dumps(output, ensure_ascii=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
