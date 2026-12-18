# ratios: loc_comments=15:1 imports_exports=4:1 calls_definitions=5:1
"""Construct ordinal radii, query sentence relations or parse English punctuation."""
import sys

from .unicode_construction import main as halving_main


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["--widdershins"]:
        from .widdershins import main as reverse_main
        return reverse_main(args[1:])
    if args[:1] == ["--clockwise"]:
        from .clockwise import main as clockwise_main
        return clockwise_main(args[1:])
    if args[:1] == ["--relations"]:
        from .sentence_relations import main as relations_main
        return relations_main(args[1:])
    if args[:1] == ["--punctuation"]:
        from .punctuation import main as punctuation_main
        return punctuation_main(args[1:])
    if args in (["-h"], ["--help"]):
        print("English profiles: --clockwise, --widdershins, --relations, --punctuation (use --help after the profile)")
    return halving_main(args)


if __name__ == "__main__":
    main()
# ratios: loc_comments=15:1 imports_exports=4:1 calls_definitions=5:1
