"""
Тесты калькулятора.

Запуск:  python3 -m unittest discover -s tests -v

Интерфейс на Tkinter проверяется отдельно от расчётов: расчёты — настоящие,
а виджеты подменены лёгкими заглушками, чтобы тесты шли на машинах без экрана.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from calc import expressions, finance, geometry, units


class ExpressionTests(unittest.TestCase):
    def check(self, source, expected, places=9):
        result = expressions.evaluate(source)
        self.assertAlmostEqual(result, expected, places=places, msg=source)

    def test_arithmetic(self):
        self.check("2+2*2", 6)
        self.check("(2+3)*4", 20)
        self.check("2^10", 1024)
        self.check("2^3^2", 512)
        self.check("-2^2", -4)
        self.check("2^2!", 4)
        self.check("--5", 5)
        self.check("3 * -2", -6)
        self.check("2^-1", 0.5)
        self.check("10 mod 3", 1)
        self.check("-10 mod 3", 2)
        self.check("2**3", 8)

    def test_implicit_multiplication(self):
        self.check("2pi", 2 * 3.141592653589793)
        self.check("3(4+5)", 27)
        self.check("(1+2)(3+4)", 21)
        self.check("2sin(30)", 1)
        self.check("2e", 2 * 2.718281828459045)

    def test_percents(self):
        self.check("10%", 0.1)
        self.check("200+10%", 220)
        self.check("200-10%", 180)
        self.check("200*10%", 20)
        self.check("200 + 10% + 5", 225)
        self.check("100+5%*2", 110)
        self.check("(100+10%)*2", 220)
        self.check("50%×200", 100)

    def test_functions(self):
        self.check("sqrt(16)", 4)
        self.check("cbrt(27)", 3)
        self.check("root(27; 3)", 3)
        self.check("root(-8; 3)", -2)
        self.check("log(8; 2)", 3)
        self.check("log(100)", 2)
        self.check("lg(1000)", 3)
        self.check("ln(e)", 1)
        self.check("fact(5)", 120)
        self.check("5!", 120)
        self.check("gcd(12; 18)", 6)
        self.check("lcm(4; 6)", 12)
        self.check("comb(5; 2)", 10)
        self.check("perm(5; 2)", 20)
        self.check("avg(1; 2; 3)", 2)
        self.check("min(3; -1; 7)", -1)
        self.check("max(3; -1; 7)", 7)
        self.check("round(2.5)", 3)
        self.check("round(-2.5)", -3)
        self.check("floor(2.9)", 2)
        self.check("ceil(2.1)", 3)
        self.check("sign(-3)", -1)
        self.check("abs(-5)", 5)

    def test_trigonometry(self):
        self.check("sin(30)", 0.5)
        self.check("cos(60)", 0.5)
        self.check("tan(45)", 1)
        self.check("asin(0.5)", 30)
        # кнопка DEG переключит режим, но в тестах он по умолчанию градусный
        self.assertAlmostEqual(expressions.evaluate("sin(pi/2)", degrees=True), 0.027412133592044294)
        self.assertEqual(expressions.evaluate("sin(pi/2)", degrees=False), 1.0)

    def test_number_formats(self):
        self.check("2,5+2,5", 5)
        self.check("2.5*4", 10)
        self.check("1e-9*2", 2e-9)
        self.check("2,5e6", 2500000)
        self.check("3E2", 300)
        self.check("1 000 + 1", 1001)

    def test_unicode_symbols(self):
        self.check("2×(3+4)", 14)
        self.check("10÷4", 2.5)
        self.check("−5+2", -3)
        self.check("12 × −3", -36)

    def test_ans(self):
        self.assertEqual(expressions.evaluate("ans*2", ans=21), 42)
        self.assertEqual(expressions.evaluate("ans^2", ans=-3), 9)

    def test_errors(self):
        for source in (
            "1.5!", "5/0", "sqrt(-1)", "ln(0)", "foo(2)", "2+", "", "3(4",
            "sin()", "mod 3", "pi(2)", "((2+3)", "2^", "root(4)", "gcd(5)",
            "ans", "root(-4; 2)",
        ):
            with self.assertRaises(expressions.CalcError, msg=source):
                expressions.evaluate(source)

    def test_formatting(self):
        self.assertEqual(expressions.format_number(1234567.891), "1 234 567,891")
        self.assertEqual(expressions.format_number(0.1 + 0.2), "0,3")
        self.assertEqual(expressions.format_number(0), "0")
        self.assertEqual(expressions.format_number(-2.5), "−2,5")
        self.assertEqual(expressions.format_compact(1250000), "1,25 млн")

    def test_to_input_roundtrip(self):
        for value in (-3, 0.1, 1e-10, 2500000.5, 1234567.891):
            again = expressions.evaluate(expressions.to_input(value))
            self.assertAlmostEqual(again, value, places=9, msg=str(value))


class UnitTests(unittest.TestCase):
    def test_conversions(self):
        checks = [
            ("length", "m", "km", 1, 0.001),
            ("length", "mile", "km", 1, 1.609344),
            ("mass", "kg", "lb", 1, 2.2046226218),
            ("temp", "c", "f", 100, 212),
            ("temp", "f", "c", 32, 0),
            ("temp", "c", "k", 0, 273.15),
            ("area", "ha", "m2", 1, 10000),
            ("volume", "gal", "l", 1, 3.785411784),
            ("speed", "kmh", "ms", 36, 10),
            ("time", "day", "h", 1, 24),
            ("angle", "deg", "rad", 180, 3.141592653589793),
            ("data", "kb", "b", 1, 1024),
            ("power", "hp", "w", 1, 735.49875),
            ("pressure", "atm", "pa", 1, 101325),
        ]
        for category, source, target, value, expected in checks:
            result = units.convert(category, source, target, value)
            self.assertAlmostEqual(result, expected, places=6, msg="%s %s→%s" % (category, source, target))

    def test_unknown_units(self):
        with self.assertRaises(ValueError):
            units.convert("length", "m", "парасек", 1)
        with self.assertRaises(ValueError):
            units.convert("нет такой", "m", "km", 1)

    def test_categories_complete(self):
        for category, (title, table) in units.CATEGORIES.items():
            self.assertTrue(title)
            self.assertGreaterEqual(len(table), 2, category)
            self.assertEqual(len(units.unit_list(category)), len(table))


class FinanceTests(unittest.TestCase):
    def test_vat(self):
        added = finance.vat(1000, 20, "add")
        self.assertEqual(added["total"], 1200)
        self.assertEqual(added["tax"], 200)
        extracted = finance.vat(1200, 20, "extract")
        self.assertEqual(extracted["net"], 1000)
        self.assertEqual(extracted["tax"], 200)

    def test_discount(self):
        data = finance.discount(2500, 15)
        self.assertEqual(data["saved"], 375)
        self.assertEqual(data["final"], 2125)

    def test_deposit(self):
        monthly = finance.deposit(100000, 12, 1, 12)
        self.assertAlmostEqual(monthly["total"], 112682.5, places=2)
        plain = finance.deposit(100000, 12, 1, 0)
        self.assertAlmostEqual(plain["total"], 112000, places=2)

    def test_loan(self):
        data = finance.loan(500000, 16, 36)
        self.assertAlmostEqual(data["payment"], 17578.52, places=2)
        self.assertAlmostEqual(data["total"] - data["overpay"], 500000, places=2)

    def test_loan_without_rate(self):
        self.assertEqual(finance.loan(120000, 0, 12)["payment"], 10000)

    def test_validation(self):
        for call, args in (
            (finance.vat, (-1, 20)),
            (finance.discount, (100, 150)),
            (finance.loan, (0, 10, 12)),
            (finance.deposit, (1000, 10, 0)),
        ):
            with self.assertRaises(ValueError):
                call(*args)


class GeometryTests(unittest.TestCase):
    def test_all_formulas_compute(self):
        for formula in geometry.FORMULAS:
            values = {field["key"]: float(field["default"]) for field in formula["fields"]}
            lines = formula["compute"](values)
            self.assertTrue(lines, formula["name"])
            for line in lines:
                self.assertGreater(line["value"], 0, formula["name"])

    def test_heron(self):
        lines = geometry.FORMULAS[4]["compute"]({"a": 3, "b": 4, "c": 5})
        self.assertEqual(lines[0]["value"], 12)
        self.assertEqual(lines[1]["value"], 6)

    def test_impossible_triangle(self):
        with self.assertRaises(ValueError):
            geometry.FORMULAS[4]["compute"]({"a": 1, "b": 1, "c": 10})

    def test_groups(self):
        groups = geometry.grouped()
        self.assertTrue(groups)
        total = sum(len(items) for _, items in groups)
        self.assertEqual(total, len(geometry.FORMULAS))


if __name__ == "__main__":
    unittest.main()
