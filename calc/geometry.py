"""
Геометрические формулы.

Каждая формула знает свои поля (ключ, подпись, значение по умолчанию,
единицу) и умеет посчитать результат по словарю значений.
Никакой привязки к интерфейсу: строки для показа собирает вызывающий код.
"""

import math

PI = math.pi


def _field(key, label, default, unit=""):
    return {"key": key, "label": label, "default": default, "unit": unit}


def _line(label, value, unit=""):
    return {"label": label, "value": value, "unit": unit}


def _heron(v):
    a, b, c = v["a"], v["b"], v["c"]
    p = (a + b + c) / 2
    inner = p * (p - a) * (p - b) * (p - c)
    if inner < 0:
        raise ValueError("Таких сторон у треугольника не бывает")
    return [_line("Периметр", 2 * p, "см"), _line("Площадь", math.sqrt(inner), "см²")]


def _regular_polygon(v):
    n = int(round(v["n"]))
    if n < 3:
        raise ValueError("У многоугольника минимум три стороны")
    side = v["a"]
    area = n * side ** 2 / (4 * math.tan(PI / n))
    return [_line("Площадь", area, "см²"), _line("Периметр", n * side, "см")]


def _cone(v):
    r, h = v["r"], v["h"]
    slant = math.hypot(r, h)
    return [
        _line("Объём", PI * r ** 2 * h / 3, "см³"),
        _line("Образующая", slant, "см"),
        _line("Полная поверхность", PI * r * (r + slant), "см²"),
    ]


def _box(v):
    a, b, c = v["a"], v["b"], v["c"]
    return [
        _line("Объём", a * b * c, "см³"),
        _line("Поверхность", 2 * (a * b + b * c + a * c), "см²"),
        _line("Диагональ", math.sqrt(a * a + b * b + c * c), "см"),
    ]




FORMULAS = [
    {
        "group": "Круг и окружность",
        "name": "Площадь круга",
        "formula": "S = πr²",
        "fields": [_field("r", "r", 5, "см")],
        "compute": lambda v: [_line("Площадь", PI * v["r"] ** 2, "см²")],
    },
    {
        "group": "Круг и окружность",
        "name": "Длина окружности",
        "formula": "C = 2πr",
        "fields": [_field("r", "r", 5, "см")],
        "compute": lambda v: [_line("Длина", 2 * PI * v["r"], "см")],
    },
    {
        "group": "Треугольник",
        "name": "Площадь через основание и высоту",
        "formula": "S = ½ · a · h",
        "fields": [_field("a", "a", 6, "см"), _field("h", "h", 4, "см")],
        "compute": lambda v: [_line("Площадь", 0.5 * v["a"] * v["h"], "см²")],
    },
    {
        "group": "Треугольник",
        "name": "Гипотенуза по Пифагору",
        "formula": "c = √(a² + b²)",
        "fields": [_field("a", "катет a", 3, "см"), _field("b", "катет b", 4, "см")],
        "compute": lambda v: [_line("Гипотенуза", math.hypot(v["a"], v["b"]), "см")],
    },
    {
        "group": "Треугольник",
        "name": "Площадь по трём сторонам (Герон)",
        "formula": "S = √(p(p−a)(p−b)(p−c))",
        "fields": [
            _field("a", "a", 3, "см"),
            _field("b", "b", 4, "см"),
            _field("c", "c", 5, "см"),
        ],
        "compute": _heron,
    },
    {
        "group": "Четырёхугольники",
        "name": "Площадь прямоугольника",
        "formula": "S = a · b",
        "fields": [_field("a", "a", 6, "см"), _field("b", "b", 4, "см")],
        "compute": lambda v: [
            _line("Площадь", v["a"] * v["b"], "см²"),
            _line("Периметр", 2 * (v["a"] + v["b"]), "см"),
        ],
    },
    {
        "group": "Четырёхугольники",
        "name": "Площадь трапеции",
        "formula": "S = ½ · (a + b) · h",
        "fields": [
            _field("a", "a", 8, "см"),
            _field("b", "b", 5, "см"),
            _field("h", "h", 4, "см"),
        ],
        "compute": lambda v: [_line("Площадь", 0.5 * (v["a"] + v["b"]) * v["h"], "см²")],
    },
    {
        "group": "Четырёхугольники",
        "name": "Площадь ромба по диагоналям",
        "formula": "S = (d₁ · d₂) / 2",
        "fields": [_field("d1", "d₁", 6, "см"), _field("d2", "d₂", 8, "см")],
        "compute": lambda v: [
            _line("Площадь", v["d1"] * v["d2"] / 2, "см²"),
            _line("Сторона", math.hypot(v["d1"] / 2, v["d2"] / 2), "см"),
        ],
    },
    {
        "group": "Многоугольники",
        "name": "Правильный n-угольник",
        "formula": "S = n · a² / (4 · tg(π/n))",
        "fields": [_field("n", "n сторон", 6, ""), _field("a", "сторона a", 4, "см")],
        "compute": _regular_polygon,
    },
    {
        "group": "Тела",
        "name": "Шар",
        "formula": "V = 4/3πr³, S = 4πr²",
        "fields": [_field("r", "r", 5, "см")],
        "compute": lambda v: [
            _line("Объём", 4 / 3 * PI * v["r"] ** 3, "см³"),
            _line("Поверхность", 4 * PI * v["r"] ** 2, "см²"),
        ],
    },
    {
        "group": "Тела",
        "name": "Цилиндр",
        "formula": "V = πr²h, S = 2πr(r + h)",
        "fields": [_field("r", "r", 4, "см"), _field("h", "h", 10, "см")],
        "compute": lambda v: [
            _line("Объём", PI * v["r"] ** 2 * v["h"], "см³"),
            _line("Поверхность", 2 * PI * v["r"] * (v["r"] + v["h"]), "см²"),
        ],
    },
    {
        "group": "Тела",
        "name": "Конус",
        "formula": "V = ⅓πr²h",
        "fields": [_field("r", "r", 4, "см"), _field("h", "h", 9, "см")],
        "compute": _cone,
    },
    {
        "group": "Тела",
        "name": "Прямоугольный параллелепипед",
        "formula": "V = a·b·c, S = 2(ab + bc + ac)",
        "fields": [
            _field("a", "a", 6, "см"),
            _field("b", "b", 4, "см"),
            _field("c", "c", 3, "см"),
        ],
        "compute": _box,
    },
]


def grouped():
    """Формулы, сгруппированные по разделам, с сохранением порядка."""
    order = []
    groups = {}
    for formula in FORMULAS:
        name = formula["group"]
        if name not in groups:
            groups[name] = []
            order.append(name)
        groups[name].append(formula)
    return [(name, groups[name]) for name in order]
