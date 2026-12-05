# ratios: loc_comments=12:1 imports_exports=3:1 calls_definitions=4:1
"""Inspect ordinal radii or parse English with --punctuation."""
import sys

from uchc_halving.cli import main as halving


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['--punctuation']:
        from .punctuation import main as parse
        return parse(argv[1:])
    if argv in (['-h'], ['--help']):
        print('English punctuation: python -m english_gonol --punctuation --help')
    return halving(argv)

if __name__ == '__main__':
    main()
# ratios: loc_comments=12:1 imports_exports=3:1 calls_definitions=4:1
