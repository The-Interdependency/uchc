from fractions import Fraction as F
from unittest import TestCase

from english_gonol.inter_scale import evaluate
from ucns.normal_grid import sequence

Z = F(0)
Q = F(1, 4)
CENTER = sequence((Z,))


class InterScaleGeometry(TestCase):
    def test_ordered_turns_and_nested_normal_scale(self):
        child = sequence((Q, 1-Q))
        frame = sequence((Q, child))
        self.assertEqual([s.radius for s in frame], [F(1, 4), F(1, 2)])
        self.assertEqual([s.turn for s in child], [Q, Z])
        self.assertEqual(frame[-1].turn, Q)
        self.assertEqual(frame[-1].interior, child)
        # The second child turn contributes (3/4)*(1/2)*(1/2).
        self.assertEqual(frame[-1].vector, (((2,), Z), ((1, 2), F(3, 16))))

    def test_equal_exit_different_normals_do_not_share_closure(self):
        straight = sequence((Z, Z))
        for turn in (Q, F(1, 2), 1-Q, F(1, 2**80)):
            with self.subTest(turn=turn):
                bent = sequence((turn, 1-turn))
                a, b = straight[-1], bent[-1]
                self.assertEqual((a.turn, a.radius), (b.turn, b.radius))
                self.assertNotEqual(a.vector, b.vector)
                hits, _ = evaluate((CENTER, (), (straight, bent), (CENTER,), (), (), ()))
                self.assertEqual(set(hits[0]), {'star', 'gloss', 'chain'})
                self.assertEqual(set(hits[1]), {'star'})

    def test_span_and_gloss_cannot_replace_star(self):
        hits, _ = evaluate((CENTER, (), (CENTER,), (), (), (), ()))
        self.assertEqual(set(hits[0]), {'span', 'rigidspan', 'gloss', 'rigidgloss'})
