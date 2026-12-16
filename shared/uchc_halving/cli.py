# ratios: loc_comments=31:2 imports_exports=4:1 calls_definitions=19:1
"""Run uchc-halving bull, or uchc-halving --sequence bull bull."""
import argparse
import json
from fractions import Fraction

from . import _native, closed_record, construct_sequence, construct_text


def main(argv=None, *, profile=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('text', nargs='+')
    parser.add_argument('--archive', action='store_true', help='emit the earlier labeled archive envelope')
    parser.add_argument('--sequence', action='store_true', help='stack each supplied text as a closed child')
    parser.add_argument('--radius', type=Fraction, default=1, help='exact parent-frame radius')
    parser.add_argument('--ucns-source-root', help='use the pinned UCNS source instead of its installation')
    args = parser.parse_args(argv)
    opts = {'ucns_source_root': args.ucns_source_root, 'profile': profile}
    if args.sequence:
        words = tuple(construct_text(text, **opts) for text in args.text)
        obj = construct_sequence(words, placement_radius=args.radius, **opts)
    else:
        if len(args.text) != 1:
            parser.error('pass one quoted text or use --sequence')
        obj = construct_text(args.text[0], placement_radius=args.radius, **opts)
    radii = [[r.radius.numerator, r.radius.denominator] for r in obj.rays]
    if args.archive:
        # Keep the three-field archive without materializing dense products.
        output = dict(closed=closed_record(obj, **opts), recovered=''.join(obj.recover()), radii=radii)
    else:
        geometry = obj.record()
        lines = _native(args.ucns_source_root, profile).origin_lines
        interior = lines.observe(lines.read_products(geometry['origins']))
        output = dict(geometry=geometry, recovered=lines.show(interior, plain=True), radii=radii)
        if profile is not None:
            output['bearing'] = profile.describe()
    print(json.dumps(output, sort_keys=True))
# ratios: loc_comments=31:2 imports_exports=4:1 calls_definitions=19:1
