import importlib.util
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"services"))
from math_ink import validate_ink
from math_solver import latex_to_text, solve

class InkTest(unittest.TestCase):
    def test_stroke_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)/"ink.scgink"
            path.write_text("SCG_INK\n2\n2\n1 2\n4 5\n1\n8 2\n")
            validate_ink(path)
            path.write_text("SCG_INK\n1\n2\n1 2\n")
            with self.assertRaises(ValueError):validate_ink(path)
    def test_latex(self):
        self.assertEqual(latex_to_text(r"\frac{1}{2}"),"((1)/(2))")
        self.assertEqual(latex_to_text(r"\int_{0}^{1}x^2dx"),"integrate(x^2,x,0,1)")

@unittest.skipUnless(importlib.util.find_spec("sympy"),"SymPy not installed")
class SolverTest(unittest.TestCase):
    def test_equations(self):
        self.assertIn("{2, 3}",solve("x^2-5x+6=0"))
        self.assertIn("14",solve("2+3*4"))
        self.assertIn("7/2",solve(r"\frac{1}{2}+\sqrt{9}"))
        self.assertIn("-4",solve("-2^2"))
        self.assertIn("512",solve("2^3^2"))
    def test_calculus(self):
        self.assertIn("3*x**2",solve("diff(x^3,x)"))
        self.assertIn("1/3",solve(r"\int_{0}^{1}x^2dx"))
        self.assertIn("Result: 1",solve(r"\lim_{x\to0}\frac{\sin{x}}{x}"))
    def test_unrecognized_code(self):
        for expression in ("__import__('os')","2^999999999","2+","x=2=3"):
            with self.assertRaises(ValueError):solve(expression)
