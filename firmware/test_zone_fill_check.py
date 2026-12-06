"""Unit tests for zone_fill_check.py using small synthetic boards (no KiCad needed)."""
import os
import tempfile
import unittest
from zone_fill_check import canonical, main

SQUARE = '(xy 0 0) (xy 10 0) (xy 10 10) (xy 0 10)'


def board(*zones):
    return '(kicad_pcb (version 20260206)\n' + '\n'.join(zones) + '\n)'


def zone(uid, layer='"F.Cu"', fills=(), keepout=False, layers_key='layer'):
    fill_text = ''.join(f'(filled_polygon {lay} (pts {pts}))' for lay, pts in fills)
    keep = '(keepout (tracks not_allowed) (copperpour not_allowed))' if keepout else ''
    return (f'(zone (net "/GND") ({layers_key} {layer}) (uuid "{uid}") {keep} '
            f'(polygon (pts {SQUARE})) {fill_text})')


class ZoneFillCheck(unittest.TestCase):
    def check(self, checked, refilled):
        paths = []
        for text in (checked, refilled):
            fd, path = tempfile.mkstemp(suffix='.kicad_pcb')
            with os.fdopen(fd, 'w') as f:
                f.write(text)
            paths.append(path)
        try:
            return main(*paths)
        finally:
            for p in paths:
                os.remove(p)

    def test_identical_fill_passes(self):
        b = board(zone('a', fills=[('(layer "F.Cu")', SQUARE)]))
        self.assertEqual(self.check(b, b), 0)

    def test_one_nanometre_change_fails(self):
        a = board(zone('a', fills=[('(layer "F.Cu")', '(xy 0 0) (xy 10 0) (xy 10 10) (xy 0 10)')]))
        b = board(zone('a', fills=[('(layer "F.Cu")', '(xy 0.000001 0) (xy 10 0) (xy 10 10) (xy 0 10)')]))
        self.assertEqual(self.check(a, b), 1)

    def test_equal_values_with_different_spelling_pass(self):
        a = board(zone('a', fills=[('(layer "F.Cu")', '(xy 0 0) (xy 10.50 0) (xy 10 10)')]))
        b = board(zone('a', fills=[('(layer "F.Cu")', '(xy 0.0 0) (xy 10.5 0) (xy 10 10.000)')]))
        self.assertEqual(self.check(a, b), 0)

    def test_rotation_and_reversal_pass(self):
        a = board(zone('a', fills=[('(layer "F.Cu")', '(xy 0 0) (xy 10 0) (xy 10 10) (xy 0 10)')]))
        b = board(zone('a', fills=[('(layer "F.Cu")', '(xy 10 10) (xy 10 0) (xy 0 0) (xy 0 10)')]))
        self.assertEqual(self.check(a, b), 0)

    def test_repeated_minimum_vertex_normalises(self):
        ring = [(0, 0), (5, 1), (0, 0), (3, 4), (1, 2)]
        rotations = [ring[i:] + ring[:i] for i in range(len(ring))]
        forms = {canonical(r) for r in rotations} | {canonical(r[::-1]) for r in rotations}
        self.assertEqual(len(forms), 1)
        a = board(zone('a', fills=[('(layer "F.Cu")', '(xy 0 0) (xy 5 1) (xy 0 0) (xy 3 4) (xy 1 2)')]))
        b = board(zone('a', fills=[('(layer "F.Cu")', '(xy 0 0) (xy 3 4) (xy 1 2) (xy 0 0) (xy 5 1)')]))
        self.assertEqual(self.check(a, b), 0)

    def test_rule_area_is_ignored(self):
        fill = [('(layer "F.Cu")', SQUARE)]
        a = board(zone('a', fills=fill), zone('k', keepout=True))
        b = board(zone('a', fills=fill))
        self.assertEqual(self.check(a, b), 0)

    def test_no_copper_zones_fails(self):
        b = board(zone('k', keepout=True))
        self.assertEqual(self.check(b, b), 1)

    def test_extra_zone_in_refill_fails(self):
        fill = [('(layer "F.Cu")', SQUARE)]
        a = board(zone('a', fills=fill))
        b = board(zone('a', fills=fill), zone('b', fills=fill))
        self.assertEqual(self.check(a, b), 1)

    def test_unfilled_zone_fails(self):
        a = board(zone('a'))
        b = board(zone('a', fills=[('(layer "F.Cu")', SQUARE)]))
        self.assertEqual(self.check(a, b), 1)

    def test_empty_in_both_is_a_warning_not_failure(self):
        b = board(zone('a'))
        self.assertEqual(self.check(b, b), 0)

    def test_multilayer_zone_compared_per_layer(self):
        layers = '"F.Cu" "B.Cu"'
        a = board(zone('a', layer=layers, layers_key='layers',
                       fills=[('(layer "F.Cu")', SQUARE), ('(layer "B.Cu")', SQUARE)]))
        b = board(zone('a', layer=layers, layers_key='layers',
                       fills=[('(layer "F.Cu")', SQUARE), ('(layer "B.Cu")', '(xy 0 0) (xy 9 0) (xy 9 9)')]))
        self.assertEqual(self.check(a, b), 1)
        self.assertEqual(self.check(a, a), 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
