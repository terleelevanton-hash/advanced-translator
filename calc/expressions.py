"""
Разбор и вычисление выражений.

Строка превращается в дерево (лексер → парсер), дерево считается рекурсивно.
eval() и exec() не используются — так можно объяснять ошибки словами
и не выполнять произвольный код из поля ввода.

Грамматика:
    expr    := term (('+' | '-') term)*
    term    := unary (('*' | '/' | 'mod') unary | unary)*
    unary   := ('-' | '+') unary | power
    power   := postfix ('^' unary)?
    postfix := primary ('!' | '%')*
    primary := число | константа | функция '(' вызов ')' | '(' expr ')'
"""

import math
import re

MAX_INPUT = 200
EPS = 1e-12


class CalcError(Exception):
    """Ошибка разбора или вычисления с понятным пользователю текстом."""


# ---------------------------------------------------------------- лексер

_CONSTANTS = {
    "pi": math.pi,
    "tau": math.tau,
    "e": math.e,
    "phi": (1 + math.sqrt(5)) / 2,
}

_FUNCTIONS = {
    "sin", "cos", "tan", "asin", "acos", "atan",
    "sinh", "cosh", "tanh", "asinh", "acosh", "atanh",
    "sqrt", "cbrt", "abs", "exp", "ln", "lg", "log", "log2",
    "round", "floor", "ceil", "sign", "fact",
    "gcd", "lcm", "min", "max", "avg", "comb", "perm", "root",
}

_KNOWN = _FUNCTIONS | set(_CONSTANTS) | {"ans", "mod"}

# Красивые символы могут прийти из кнопок интерфейса или вставки —
# приводим их к обычным до разбора.
_SYMBOLS = {
    "\u2212": "-",  # длинный минус
    "\u2013": "-",  # короткое тире
    "\u2014": "-",  # длинное тире
    "\u00d7": "*",  # ×
    "\u00b7": "*",  # ·
    "\u22c5": "*",  # ⋅
    "\u00f7": "/",  # ÷
    "\u2215": "/",  # ∕
    "\u060c": ",",
}


def normalize(source):
    """Убирает лишние пробелы и заменяет юникодные знаки на ASCII."""
    out = []
    i = 0
    n = len(source)
    while i < n:
        ch = source[i]
        if ch in " \t\n\r\u00a0":
            # пробел между двумя словами оставляем (нужен для «10 mod 3»),
            # внутри чисел и около знаков он только мешает
            left_letter = bool(out) and (out[-1].isalpha() or out[-1] == "_")
            j = i + 1
            while j < n and source[j] in " \t\n\r\u00a0":
                j += 1
            right = source[j] if j < n else ""
            right_word = right.isalpha() or right.isdigit() or right == "_"
            # «10 mod 3» и «2 sin(30)» пробел не ломает, а вот «1 000» —
            # это разделитель разрядов, его надо убрать
            if left_letter and right_word:
                out.append(" ")
            i = j
            continue
        out.append(_SYMBOLS.get(ch, ch))
        i += 1
    return "".join(out)


def tokenize(source):
    """Возвращает список токенов: (вид, значение, позиция)."""
    src = normalize(source)
    tokens = []
    i = 0
    n = len(src)

    while i < n:
        ch = src[i]

        if ch == " ":
            i += 1
            continue

        if ch.isdigit() or ch == "." or (ch == "," and i + 1 < n and src[i + 1].isdigit()):
            start = i
            if ch in ",.":
                i += 1
            while i < n and src[i].isdigit():
                i += 1
            if i < n and src[i] in ",.":
                i += 1
                while i < n and src[i].isdigit():
                    i += 1
            # экспонента: 1e-9, 2.5e6. Буква e без цифр остаётся константой Эйлера.
            if i < n and src[i] in "eE":
                j = i + 1
                if j < n and src[j] in "+-":
                    j += 1
                if j < n and src[j].isdigit():
                    i = j
                    while i < n and src[i].isdigit():
                        i += 1
            text = src[start:i].replace(",", ".")
            try:
                value = float(text)
            except ValueError:
                raise CalcError("Не получается прочитать число «%s»" % text)
            tokens.append(("число", value, start))
            continue

        if ch.isalpha() or ch == "_":
            start = i
            i += 1
            while i < n and (src[i].isalnum() or src[i] == "_"):
                i += 1
            name = src[start:i].lower()
            if name not in _KNOWN:
                raise CalcError("Не знаю, что такое «%s»" % name)
            tokens.append(("имя", name, start))
            continue

        if src.startswith("**", i):
            tokens.append(("знак", "^", i))
            i += 2
            continue

        if ch in "+-*/^%!(),;":
            kind = "знак" if ch in "+-*/^%!" else "символ"
            tokens.append((kind, ch, i))
            i += 1
            continue

        raise CalcError("Не понимаю символ «%s»" % ch)

    tokens.append(("конец", "", n))
    return tokens


# ---------------------------------------------------------------- парсер

class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def take(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def at(self, kind, value=None):
        tok = self.peek()
        return tok[0] == kind and (value is None or tok[1] == value)

    def expect(self, symbol):
        tok = self.take()
        if tok[1] != symbol:
            raise CalcError("Похоже, не хватает «%s»" % symbol)

    def expression(self):
        node = self.term()
        while self.at("знак", "+") or self.at("знак", "-"):
            op = self.take()[1]
            node = ("бинарь", op, node, self.term())
        return node

    def term(self):
        node = self.unary()
        while True:
            tok = self.peek()
            if tok[0] == "знак" and tok[1] in "*/":
                self.take()
                node = ("бинарь", tok[1], node, self.unary())
            elif tok[0] == "имя" and tok[1] == "mod":
                self.take()
                node = ("бинарь", "mod", node, self.unary())
            elif tok[0] in ("число", "имя") or (tok[0] == "символ" and tok[1] == "("):
                # неявное умножение: 2pi, 3(4+5), (1+2)(3+4)
                node = ("бинарь", "*", node, self.unary())
            else:
                break
        return node

    def unary(self):
        if self.at("знак", "-"):
            self.take()
            return ("унарный", "-", self.unary())
        if self.at("знак", "+"):
            self.take()
            return self.unary()
        return self.power()

    def power(self):
        base = self.postfix()
        if self.at("знак", "^"):
            self.take()
            # степень право-ассоциативная: 2^3^2 = 2^9
            return ("бинарь", "^", base, self.unary())
        return base

    def postfix(self):
        node = self.primary()
        while True:
            if self.at("знак", "!"):
                self.take()
                node = ("факториал", node)
            elif self.at("знак", "%"):
                self.take()
                node = ("процент", node)
            else:
                return node

    def primary(self):
        tok = self.peek()

        if tok[0] == "число":
            self.take()
            return ("число", tok[1])

        if tok[0] == "имя":
            self.take()
            name = tok[1]

            if name in _CONSTANTS:
                if self.at("символ", "("):
                    raise CalcError("«%s» — это число, после него скобки не нужны" % name)
                return ("число", _CONSTANTS[name])

            if name == "ans":
                raise CalcError("Прошлого результата пока нет")

            if name == "mod":
                raise CalcError("«mod» пишется между числами: 10 mod 3")

            if not self.at("символ", "("):
                raise CalcError("После %s нужны скобки с аргументом" % name)

            self.take()
            args = []
            if not self.at("символ", ")"):
                args.append(self.expression())
                while self.at("символ", ";"):
                    self.take()
                    args.append(self.expression())
            self.expect(")")

            low, high = _ARITY.get(name, (1, 1))
            if len(args) < low:
                raise CalcError("Функции %s() не хватает аргументов" % name)
            if high is not None and len(args) > high:
                raise CalcError("У функции %s() слишком много аргументов" % name)
            return ("вызов", name, args)

        if tok[0] == "символ" and tok[1] == "(":
            self.take()
            inner = self.expression()
            self.expect(")")
            return ("скобка", inner)

        if tok[0] == "конец":
            raise CalcError("Выражение не закончено")
        raise CalcError("Здесь чего-то не хватает")


# ---------------------------------------------------------------- функции

def _factorial(n):
    if n < 0:
        raise CalcError("Факториал отрицательного числа не определён")
    if abs(n - round(n)) > EPS:
        raise CalcError("Факториал работает только с целыми")
    n = int(round(n))
    if n > 170:
        return math.inf
    return float(math.factorial(n))


def _integer(value, label="Число"):
    if not math.isfinite(value) or abs(value - round(value)) > EPS:
        raise CalcError("%s должно быть целым" % label)
    return int(round(value))


def _gcd2(a, b):
    a, b = abs(int(a)), abs(int(b))
    while b:
        a, b = b, a % b
    return a


def _combinations(n, k):
    if n < 0 or k < 0:
        raise CalcError("Сочетания считаются для неотрицательных чисел")
    n, k = int(round(n)), int(round(k))
    if k > n:
        return 0.0
    return float(math.comb(n, k))


class _Context:
    """Единицы угла и прошлый результат — то, что влияет на вычисление."""

    def __init__(self, degrees=True, ans=None):
        self.degrees = degrees
        self.ans = ans

    def angle_in(self, x):
        return math.radians(x) if self.degrees else x

    def angle_out(self, x):
        return math.degrees(x) if self.degrees else x


def _unary(name, x):
    if name == "sin":
        return math.sin(_CTX.angle_in(x))
    if name == "cos":
        return math.cos(_CTX.angle_in(x))
    if name == "tan":
        return math.tan(_CTX.angle_in(x))
    if name == "asin":
        return _CTX.angle_out(math.asin(x))
    if name == "acos":
        return _CTX.angle_out(math.acos(x))
    if name == "atan":
        return _CTX.angle_out(math.atan(x))
    if name == "sinh":
        return math.sinh(x)
    if name == "cosh":
        return math.cosh(x)
    if name == "tanh":
        return math.tanh(x)
    if name == "asinh":
        return math.asinh(x)
    if name == "acosh":
        return math.acosh(x)
    if name == "atanh":
        return math.atanh(x)
    if name == "sqrt":
        if x < 0:
            raise CalcError("Корень из отрицательного числа не существует")
        return math.sqrt(x)
    if name == "cbrt":
        return math.cbrt(x) if hasattr(math, "cbrt") else math.copysign(abs(x) ** (1 / 3), x)
    if name == "abs":
        return abs(x)
    if name == "exp":
        return math.exp(x)
    if name == "ln":
        if x <= 0:
            raise CalcError("Логарифм определён только для положительных чисел")
        return math.log(x)
    if name == "lg":
        if x <= 0:
            raise CalcError("Логарифм определён только для положительных чисел")
        return math.log10(x)
    if name == "log2":
        if x <= 0:
            raise CalcError("Логарифм определён только для положительных чисел")
        return math.log2(x)
    if name == "round":
        # как в школе: .5 всегда в большую сторону по модулю
        return float(math.floor(x + 0.5) if x >= 0 else math.ceil(x - 0.5))
    if name == "floor":
        return math.floor(x)
    if name == "ceil":
        return math.ceil(x)
    if name == "sign":
        return float((x > 0) - (x < 0))
    if name == "fact":
        return _factorial(x)
    raise CalcError("Функция %s() с одним аргументом не поддерживается" % name)


def _log(args):
    x = args[0]
    base = args[1] if len(args) == 2 else 10
    if x <= 0:
        raise CalcError("Логарифм определён только для положительных чисел")
    if base <= 0 or abs(base - 1) < EPS:
        raise CalcError("Основание логарифма должно быть положительным и не равным 1")
    return math.log(x) / math.log(base)


def _root(args):
    x, n = args
    if n == 0:
        raise CalcError("Корень нулевой степени не существует")
    if x < 0:
        ni = _integer(n, "Степень корня")
        if ni % 2 == 0:
            raise CalcError("Корень чётной степени из отрицательного числа не существует")
        return -((-x) ** (1 / ni))
    return x ** (1 / n)


def _variadic(name, args):
    if name == "min":
        return float(min(args))
    if name == "max":
        return float(max(args))
    if name == "avg":
        return sum(args) / len(args)
    if name == "gcd":
        g = _integer(args[0])
        for value in args[1:]:
            g = _gcd2(g, _integer(value))
        return float(g)
    if name == "lcm":
        l = abs(_integer(args[0]))
        for value in args[1:]:
            b = _integer(value)
            l = 0 if (l == 0 or b == 0) else abs(l * b) // _gcd2(l, b)
        return float(l)
    if name == "comb":
        return _combinations(args[0], args[1])
    if name == "perm":
        n = _integer(args[0])
        k = _integer(args[1]) if len(args) == 2 else n
        if k < 0 or k > n:
            raise CalcError("Число размещений: k должно быть от 0 до n")
        return float(math.perm(n, k))
    if name == "root":
        return _root(args)
    raise CalcError("Неизвестная функция %s()" % name)


# Арность: (минимум, максимум или None для «сколько угодно»)
_ARITY = {
    "log": (1, 2),
    "root": (2, 2),
    "comb": (2, 2),
    "perm": (1, 2),
    "gcd": (2, None),
    "lcm": (2, None),
    "min": (1, None),
    "max": (1, None),
    "avg": (1, None),
}

_CTX = _Context()


# ---------------------------------------------------------------- вычисление

def _eval(node, base=None):
    """
    base — «от чего считается процент». Он идёт сверху вниз:
    в сумме правая часть считает процент от левой, внутри произведения
    процент наследует базу всей суммы. «200 + 10%» = 220,
    «100 + 5% * 2» = 110, а «200 * 10%» = 20.
    """
    kind = node[0]

    if kind == "число":
        return node[1]

    if kind == "скобка":
        return _eval(node[1], base)

    if kind == "унарный":
        return -_eval(node[2], base)

    if kind == "процент":
        part = _eval(node[1], None)
        return part / 100 if base is None else base * part / 100

    if kind == "факториал":
        return _factorial(_eval(node[1], base))

    if kind == "бинарь":
        _, op, left_node, right_node = node

        if op in "+-":
            left = _eval(left_node, base)
            right = _eval(right_node, left)
            return left + right if op == "+" else left - right

        left = _eval(left_node, base)
        right = _eval(right_node, base)

        if op == "*":
            return left * right
        if op == "/":
            if right == 0:
                raise CalcError("На ноль делить нельзя")
            return left / right
        if op == "^":
            try:
                value = left ** right
            except OverflowError:
                raise CalcError("Получилось слишком большое число")
            if isinstance(value, complex) or (isinstance(value, float) and math.isnan(value)):
                raise CalcError("Такая степень не имеет смысла")
            return value
        if op == "mod":
            if right == 0:
                raise CalcError("Остаток от деления на ноль не определён")
            return left - right * math.floor(left / right)
        raise CalcError("Неизвестная операция")

    if kind == "вызов":
        _, name, arg_nodes = node
        # внутри функции процент остаётся обычной долей: sin(50%) = sin(0,5)
        args = [_eval(item, None) for item in arg_nodes]

        if name == "log":
            return _log(args)
        if len(args) > 1 or _ARITY.get(name, (1, 1))[1] is None:
            return _variadic(name, args)
        return _unary(name, args[0])

    raise CalcError("Не получается вычислить выражение")


def _replace_ans(source, ans):
    """Подставляет прошлый результат вместо слова ans."""
    if ans is None:
        return source

    try:
        value = float(ans)
    except (TypeError, ValueError):
        value = 0.0

    if not math.isfinite(value):
        value = 0.0

    text = repr(value).rstrip("0").rstrip(".") if value != int(value) else str(int(value))
    if text.startswith("-"):
        text = "(%s)" % text
    return re.sub(r"\bans\b", text, source, flags=re.IGNORECASE)


def parse(source):
    """Строка → дерево. Бросает CalcError с понятным текстом."""
    text = str(source).strip()
    if not text:
        raise CalcError("Пустое выражение")
    if len(text) > MAX_INPUT:
        raise CalcError("Слишком длинное выражение")

    parser = _Parser(tokenize(text))
    tree = parser.expression()
    if parser.peek()[0] != "конец":
        raise CalcError("Лишние символы в конце")
    return tree


def evaluate(source, degrees=True, ans=None):
    """Считает выражение и возвращает float."""
    global _CTX

    text = _replace_ans(str(source), ans)
    tree = parse(text)

    previous = _CTX
    _CTX = _Context(degrees=degrees, ans=ans)
    try:
        value = _eval(tree)
    finally:
        _CTX = previous

    if isinstance(value, complex):
        raise CalcError("Результат не является обычным числом")

    value = float(value)
    if math.isnan(value):
        raise CalcError("Результат не является числом")
    if math.isinf(value):
        raise CalcError("Получилось слишком большое число")
    return value


# ---------------------------------------------------------------- формат

_GROUP = re.compile(r"(\d)(?=(\d{3})+(?!\d))")
MINUS = "\u2212"


def format_number(value, digits=12, group=True):
    """Число для показа: запятая как разделитель, пробелы между разрядами."""
    if value == 0 or (isinstance(value, float) and value == 0.0):
        return "0"

    value = float(value)
    if math.isnan(value):
        return "не число"
    if math.isinf(value):
        return "∞" if value > 0 else MINUS + "∞"

    negative = value < 0
    abs_value = abs(value)

    if abs_value >= 1e15 or abs_value < 1e-9:
        text = "{:.8e}".format(value)
        text = re.sub(r"\.?0+e", "e", text)
        text = text.replace("e+", "e").replace("e-", "e" + MINUS)
        return text.replace(".", ",")

    # округляем к значащим цифрам и убираем хвостовые нули
    rounded = float("{:.{}g}".format(abs_value, digits))
    if rounded == int(rounded) and rounded < 9e15:
        text = str(int(rounded))
        if group:
            text = _GROUP.sub(r"\1 ", text)
        return (MINUS if negative else "") + text

    text = "{:.{}g}".format(abs_value, digits)
    int_part, _, frac = text.partition(".")
    if group:
        int_part = _GROUP.sub(r"\1 ", int_part)
    frac = frac.rstrip("0")
    body = int_part + ("," + frac if frac else "")
    return (MINUS if negative else "") + body


def format_compact(value):
    """Короткая запись крупных сумм: 1,26 млн, 12,5 тыс."""
    value = float(value)
    sign = MINUS if value < 0 else ""
    abs_value = abs(value)

    for limit, unit in ((1e12, "трлн"), (1e9, "млрд"), (1e6, "млн"), (1e5, "тыс.")):
        if abs_value >= limit:
            short = float("{:.4g}".format(abs_value / limit))
            return sign + format_number(short, digits=4, group=False) + " " + unit
    return format_number(value)


def to_input(value):
    """Число в виде строки, которую поле ввода снова поймёт."""
    value = float(value)
    if value == 0:
        return "0"
    if abs(value) >= 1e15 or abs(value) < 1e-9:
        return "{:.8e}".format(value).replace(".0e", "e").replace("e+", "e")
    if value == int(value) and abs(value) < 9e15:
        return str(int(value))
    return repr(value)
