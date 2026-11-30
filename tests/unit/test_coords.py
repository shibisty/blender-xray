"""coords: Blender (Z вверх, правая) -> X-Ray (Y вверх, левая)."""
import unittest

from helpers import addon_module

coords = addon_module("coords")


class _Col:
    def __init__(self, cols):
        self.col = cols


class CoordsTest(unittest.TestCase):
    def test_vec_swaps_y_z(self):
        self.assertEqual(coords.vec((1, 2, 3)), [1.0, 3.0, 2.0])

    def test_identity_matrix(self):
        m = _Col([(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)])
        self.assertEqual(coords.matrix(m), [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])

    def test_translation_goes_to_last_row(self):
        m = _Col([(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (5, 6, 7, 1)])
        self.assertEqual(coords.matrix(m)[12:], [5.0, 7.0, 6.0, 1.0])

    def test_rotation_axes(self):
        # поворот 90° вокруг Z Blender: X -> Y, Y -> -X. В X-Ray ось i = vec(X') = (0, 0, 1)
        m = _Col([(0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)])
        r = coords.matrix(m)
        self.assertEqual(r[0:3], [0.0, 0.0, 1.0])      # i
        self.assertEqual(r[4:7], [0.0, 1.0, 0.0])      # j — вверх (Z Blender)
        self.assertEqual(r[8:11], [-1.0, 0.0, 0.0])    # k — образ Y Blender


if __name__ == "__main__":
    unittest.main()
