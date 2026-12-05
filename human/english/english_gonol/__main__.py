"""Run the English ordinal constructor or query sentence relations with --relations."""
import sys

from uchc_halving.cli import main as halving_main


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["--relations"]:
        from .sentence_relations import main as relations_main
        return relations_main(args[1:])
    return halving_main(args)


if __name__ == "__main__":
    main()
