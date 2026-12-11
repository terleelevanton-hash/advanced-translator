/*
 * Разбор и вычисление выражений для калькулятора.
 * Никакого eval и Function: строка превращается в дерево, дерево считается.
 *
 * Грамматика (сверху вниз):
 *   expr    := term (('+' | '-') term)*
 *   term    := unary (('*' | '/' | 'mod') unary | unary)*   // последнее — неявное умножение
 *   unary   := ('-' | '+') unary | power
 *   power   := postfix ('^' unary)?
 *   postfix := primary ('!' | '%')*
 *   primary := число | константа | функция '(' ... ')' | '(' expr ')'
 *
 * Встроенные имена (pi, e, sin, sqrt...) переопределить нельзя.
 */
(function (global) {
  'use strict';

  var EPS = 1e-12;
  var MAX_INPUT = 200;
  var angleUnit = 'deg';

  function CalcError(message) {
    this.name = 'CalcError';
    this.message = message;
  }
  CalcError.prototype = Object.create(Error.prototype);
  CalcError.prototype.constructor = CalcError;

  function fail(message) {
    throw new CalcError(message);
  }

  // ---------- лексер ----------

  function isDigit(ch) {
    return ch >= '0' && ch <= '9';
  }

  var CONSTS = {
    pi: Math.PI,
    tau: Math.PI * 2,
    e: Math.E,
    phi: (1 + Math.sqrt(5)) / 2
  };

  var KNOWN = [
    'sin', 'cos', 'tan', 'asin', 'acos', 'atan',
    'sinh', 'cosh', 'tanh', 'asinh', 'acosh', 'atanh',
    'sqrt', 'cbrt', 'abs', 'exp', 'ln', 'lg', 'log', 'log2',
    'round', 'floor', 'ceil', 'sign', 'mod', 'fact',
    'gcd', 'lcm', 'min', 'max', 'avg', 'comb', 'perm', 'root',
    'pi', 'e', 'tau', 'phi', 'ans'
  ];

  // Кнопки и результаты могут содержать красивые символы: ×, ÷, −, неразрывные пробелы.
  // Приводим их к обычным, чтобы разбор не спотыкался.
  var NORMALIZE = {
    '\u2212': '-', // минус
    '\u2013': '-', // короткое тире
    '\u2014': '-', // длинное тире
    '\u00D7': '*', // ×
    '\u00B7': '*', // ·
    '\u22C5': '*', // ⋅
    '\u00F7': '/', // ÷
    '\u2215': '/', // ∕
    '\uFF05': '%',
    '\u060C': ','
  };

  /*
   * Убираем пробелы, но не склеиваем слова: «10 mod 3» — остаток от деления,
   * а не «mod3». Пробел сохраняется, если справа и слева от него буквы.
   * Символы вроде ×, ÷ и длинного минуса приводим к обычным.
   */
  function normalize(src) {
    var out = '';
    for (var i = 0; i < src.length; i++) {
      var ch = src.charAt(i);
      if (ch === ' ' || ch === '\t' || ch === '\n' || ch === '\u00A0') {
        // пробел оставляем только между двумя буквами/словами — этого хватает
        // для «mod» и служебных слов, а в числах он только мешает
        var leftLetter = /[a-zA-Z_]/.test(out.charAt(out.length - 1));
        var j = i + 1;
        while (j < src.length && /\s/.test(src.charAt(j))) j++;
        var rightLetter = /[a-zA-Z_]/.test(src.charAt(j));
        if (leftLetter && rightLetter) out += ' ';
        else if (leftLetter && isDigit(src.charAt(j))) out += ' ';
        i = j - 1;
        continue;
      }
      out += NORMALIZE[ch] || ch;
    }
    return out;
  }

  function tokenize(input) {
    var src = normalize(input);
    var tokens = [];
    var i = 0;

    while (i < src.length) {
      var ch = src.charAt(i);


      var startNum = i;
      if (isDigit(ch) || (ch === ',' && isDigit(src.charAt(i + 1))) || (ch === '.' && isDigit(src.charAt(i + 1)))) {
        // ручной скан, чтобы «1,5» и «1.5» читались одинаково
        if (ch !== ',' && ch !== '.') i++;
        if (ch === ',' || ch === '.') i++;
        while (isDigit(src.charAt(i))) i++;
        if (src.charAt(i) === ',' || src.charAt(i) === '.') {
          i++;
          while (isDigit(src.charAt(i))) i++;
        }
        // экспонента: 1e-9, 2.5e6. Буква e без цифр после неё остаётся числом Эйлера.
        if ((src.charAt(i) === 'e' || src.charAt(i) === 'E')) {
          var j = i + 1;
          if (src.charAt(j) === '+' || src.charAt(j) === '-') j++;
          if (isDigit(src.charAt(j))) {
            i = j;
            while (isDigit(src.charAt(i))) i++;
          }
        }
        tokens.push({
          t: 'num',
          value: parseFloat(src.slice(startNum, i).replace(',', '.')),
          start: startNum,
          end: i
        });
        continue;
      }

      if (/[a-zA-Z_]/.test(ch)) {
        var start = i;
        i++;
        while (i < src.length && /[a-zA-Z0-9_]/.test(src.charAt(i))) i++;
        var name = src.slice(start, i).toLowerCase();
        if (KNOWN.indexOf(name) === -1) {
          fail('Не знаю, что такое «' + name + '»');
        }
        tokens.push({ t: 'ident', name: name, start: start, end: i });
        continue;
      }

      if (src.slice(i, i + 2) === '**') {
        tokens.push({ t: 'op', op: '^', start: i, end: i + 2 });
        i += 2;
        continue;
      }

      if (ch === ' ') {
        // пробел остался между словами (например, «10 mod 3») — просто пропускаем,
        // он не мешает разбору, но и не склеивает имена
        i++;
        continue;
      }

      if ('+-*/^%!(),;'.indexOf(ch) !== -1) {
        var isOp = '+-*/^%!'.indexOf(ch) !== -1;
        tokens.push({ t: isOp ? 'op' : 'sym', op: ch, start: i, end: i + 1 });
        i++;
        continue;
      }

      fail('Не понимаю символ «' + ch + '»');
    }

    tokens.push({ t: 'end', start: src.length, end: src.length });
    return tokens;
  }

  // ---------- парсер ----------

  function Parser(tokens) {
    this.tokens = tokens;
    this.pos = 0;
  }

  Parser.prototype.peek = function () {
    return this.tokens[this.pos];
  };

  Parser.prototype.next = function () {
    return this.tokens[this.pos++];
  };

  Parser.prototype.at = function (type, value) {
    var tok = this.peek();
    return tok.t === type && (value == null || tok.op === value || tok.name === value);
  };

  Parser.prototype.expect = function (op) {
    var tok = this.next();
    if (tok.op !== op) fail('Похоже, не хватает «' + op + '»');
    return tok;
  };

  Parser.prototype.parseExpression = function () {
    var node = this.parseTerm();
    for (;;) {
      if (this.at('op', '+') || this.at('op', '-')) {
        var op = this.next().op;
        node = { type: 'binary', op: op, left: node, right: this.parseTerm() };
      } else {
        break;
      }
    }
    return node;
  };

  Parser.prototype.parseTerm = function () {
    var node = this.parseUnary();
    for (;;) {
      var tok = this.peek();
      if (tok.t === 'op' && (tok.op === '*' || tok.op === '/')) {
        this.next();
        node = { type: 'binary', op: tok.op, left: node, right: this.parseUnary() };
      } else if (tok.t === 'ident' && tok.name === 'mod') {
        this.next();
        node = { type: 'binary', op: 'mod', left: node, right: this.parseUnary() };
      } else if (tok.t === 'num' || tok.t === 'ident' || (tok.t === 'sym' && tok.op === '(')) {
        // неявное умножение: 2pi, 3(4+5), (1+2)(3+4)
        node = { type: 'binary', op: '*', left: node, right: this.parseUnary(), implicit: true };
      } else {
        break;
      }
    }
    return node;
  };

  Parser.prototype.parseUnary = function () {
    if (this.at('op', '-')) {
      this.next();
      return { type: 'unary', op: '-', arg: this.parseUnary() };
    }
    if (this.at('op', '+')) {
      this.next();
      return this.parseUnary();
    }
    return this.parsePower();
  };

  Parser.prototype.parsePower = function () {
    var base = this.parsePostfix();
    if (this.at('op', '^')) {
      this.next();
      // степень право-ассоциативная: 2^3^2 = 2^9
      return { type: 'binary', op: '^', left: base, right: this.parseUnary() };
    }
    return base;
  };

  Parser.prototype.parsePostfix = function () {
    var node = this.parsePrimary();
    for (;;) {
      if (this.at('op', '!')) {
        this.next();
        node = { type: 'factorial', arg: node };
      } else if (this.at('op', '%')) {
        this.next();
        node = { type: 'percent', arg: node };
      } else {
        break;
      }
    }
    return node;
  };

  Parser.prototype.parsePrimary = function () {
    var tok = this.peek();

    if (tok.t === 'num') {
      this.next();
      return { type: 'number', value: tok.value };
    }

    if (tok.t === 'ident') {
      this.next();
      var name = tok.name;

      if (Object.prototype.hasOwnProperty.call(CONSTS, name)) {
        if (this.at('sym', '(')) {
          fail('«' + name + '» — это число, после него скобки не нужны');
        }
        return { type: 'number', value: CONSTS[name] };
      }

      if (name === 'ans') {
        fail('Прошлого результата пока нет');
      }

      if (name === 'mod') {
        fail('«mod» пишется между числами: 10 mod 3');
      }

      var fn = FUNCS[name];
      if (!this.at('sym', '(')) {
        fail('После ' + name + ' нужны скобки с аргументом');
      }

      this.next();
      var args = [];
      if (!this.at('sym', ')')) {
        args.push(this.parseExpression());
        while (this.at('sym', ';')) {
          this.next();
          args.push(this.parseExpression());
        }
      }
      this.expect(')');

      if (args.length < fn.min) {
        fail('Функции ' + name + '() не хватает аргументов');
      }
      if (fn.max !== null && args.length > fn.max) {
        fail('У функции ' + name + '() слишком много аргументов');
      }

      return { type: 'call', name: name, args: args };
    }

    if (tok.t === 'sym' && tok.op === '(') {
      this.next();
      var inner = this.parseExpression();
      this.expect(')');
      return { type: 'group', arg: inner };
    }

    if (tok.t === 'end') fail('Выражение не закончено');
    fail('Здесь чего-то не хватает');
  };

  // ---------- вспомогательная математика ----------

  function factorial(n) {
    if (n < 0) fail('Факториал отрицательного числа не определён');
    if (Math.abs(n - Math.round(n)) > EPS) fail('Факториал работает только с целыми');
    if (n > 170) return Infinity;
    var r = 1;
    for (var k = 2; k <= n; k++) r *= k;
    return r;
  }

  function gcd2(a, b) {
    a = Math.abs(Math.round(a));
    b = Math.abs(Math.round(b));
    while (b) {
      var t = a % b;
      a = b;
      b = t;
    }
    return a;
  }

  function countComb(n, k) {
    if (n < 0 || k < 0) fail('Сочетания считаются для неотрицательных чисел');
    n = Math.round(n);
    k = Math.round(k);
    if (k > n) return 0;
    var res = 1;
    for (var i = 1; i <= k; i++) res = (res * (n - k + i)) / i;
    return res;
  }

  function toInteger(x, label) {
    if (!isFinite(x) || Math.abs(x - Math.round(x)) > EPS) {
      fail(label + ' должно быть целым');
    }
    return Math.round(x);
  }

  // Для тригонометрических функций угол приходит в той единице,
  // которая сейчас выбрана в интерфейсе (DEG или RAD).
  var ctx = {
    angle: function (x) {
      return angleUnit === 'deg' ? (x * Math.PI) / 180 : x;
    },
    back: function (x) {
      return angleUnit === 'deg' ? (x * 180) / Math.PI : x;
    }
  };

  var FUNCS = {
    sin: { min: 1, max: 1, fn: function (x) { return Math.sin(ctx.angle(x)); } },
    cos: { min: 1, max: 1, fn: function (x) { return Math.cos(ctx.angle(x)); } },
    tan: { min: 1, max: 1, fn: function (x) { return Math.tan(ctx.angle(x)); } },
    asin: { min: 1, max: 1, fn: function (x) { return ctx.back(Math.asin(x)); } },
    acos: { min: 1, max: 1, fn: function (x) { return ctx.back(Math.acos(x)); } },
    atan: { min: 1, max: 1, fn: function (x) { return ctx.back(Math.atan(x)); } },

    sinh: { min: 1, max: 1, fn: function (x) { return Math.sinh(x); } },
    cosh: { min: 1, max: 1, fn: function (x) { return Math.cosh(x); } },
    tanh: { min: 1, max: 1, fn: function (x) { return Math.tanh(x); } },
    asinh: { min: 1, max: 1, fn: function (x) { return Math.asinh(x); } },
    acosh: { min: 1, max: 1, fn: function (x) { return Math.acosh(x); } },
    atanh: { min: 1, max: 1, fn: function (x) { return Math.atanh(x); } },

    sqrt: { min: 1, max: 1, fn: function (x) {
      if (x < 0) fail('Корень из отрицательного числа не существует');
      return Math.sqrt(x);
    } },
    cbrt: { min: 1, max: 1, fn: function (x) { return Math.cbrt(x); } },
    abs: { min: 1, max: 1, fn: function (x) { return Math.abs(x); } },
    exp: { min: 1, max: 1, fn: function (x) { return Math.exp(x); } },
    ln: { min: 1, max: 1, fn: function (x) {
      if (x <= 0) fail('Логарифм определён только для положительных чисел');
      return Math.log(x);
    } },
    lg: { min: 1, max: 1, fn: function (x) {
      if (x <= 0) fail('Логарифм определён только для положительных чисел');
      return Math.log10(x);
    } },
    log2: { min: 1, max: 1, fn: function (x) {
      if (x <= 0) fail('Логарифм определён только для положительных чисел');
      return Math.log2(x);
    } },
    log: { min: 1, max: 2, raw: true, fn: function (args) {
      var x = args[0];
      var base = args.length === 2 ? args[1] : 10;
      if (x <= 0) fail('Логарифм определён только для положительных чисел');
      if (base <= 0 || Math.abs(base - 1) < EPS) {
        fail('Основание логарифма должно быть положительным и не равным 1');
      }
      return Math.log(x) / Math.log(base);
    } },

    round: { min: 1, max: 1, fn: function (x) { return Math.round(x); } },
    floor: { min: 1, max: 1, fn: function (x) { return Math.floor(x); } },
    ceil: { min: 1, max: 1, fn: function (x) { return Math.ceil(x); } },
    sign: { min: 1, max: 1, fn: function (x) { return Math.sign(x); } },
    fact: { min: 1, max: 1, fn: function (x) { return factorial(x); } },

    root: { min: 2, max: 2, raw: true, fn: function (args) {
      var x = args[0];
      var n = args[1];
      if (n === 0) fail('Корень нулевой степени не существует');
      if (x < 0) {
        var ni = toInteger(n, 'Степень корня');
        if (ni % 2 === 0) fail('Корень чётной степени из отрицательного числа не существует');
        return -Math.pow(-x, 1 / ni);
      }
      return Math.pow(x, 1 / n);
    } },

    min: { min: 1, max: null, raw: true, fn: function (args) { return Math.min.apply(null, args); } },
    max: { min: 1, max: null, raw: true, fn: function (args) { return Math.max.apply(null, args); } },
    avg: { min: 1, max: null, raw: true, fn: function (args) {
      var s = 0;
      for (var i = 0; i < args.length; i++) s += args[i];
      return s / args.length;
    } },
    gcd: { min: 2, max: null, raw: true, fn: function (args) {
      var g = toInteger(args[0], 'Число');
      for (var i = 1; i < args.length; i++) g = gcd2(g, toInteger(args[i], 'Число'));
      return g;
    } },
    lcm: { min: 2, max: null, raw: true, fn: function (args) {
      var l = Math.abs(toInteger(args[0], 'Число'));
      for (var i = 1; i < args.length; i++) {
        var b = toInteger(args[i], 'Число');
        l = l === 0 || b === 0 ? 0 : Math.abs((l * b) / gcd2(l, b));
      }
      return l;
    } },
    comb: { min: 2, max: 2, raw: true, fn: function (args) {
      return countComb(args[0], args[1]);
    } },
    perm: { min: 1, max: 2, raw: true, fn: function (args) {
      var n = toInteger(args[0], 'Число');
      var k = args.length === 2 ? toInteger(args[1], 'Число') : n;
      if (k < 0 || k > n) fail('Число размещений не посчитать: k должно быть от 0 до n');
      var res = 1;
      for (var i = 0; i < k; i++) res *= n - i;
      return res;
    } }
  };

  // ---------- вычисление ----------

  /*
   * base — это «от чего считается процент». Он передаётся сверху вниз:
   * в сумме правая часть считает процент от левой, а внутри произведения
   * процент наследует базу всей суммы. «200 + 10%» = 220,
   * «100 + 5% * 2» = 110, а «200 * 10%» = 20.
   */
  function evalNode(node, base) {
    if (base === undefined) base = null;

    switch (node.type) {
      case 'number':
        return node.value;

      case 'group':
        return evalNode(node.arg, base);

      case 'unary':
        return -evalNode(node.arg, base);

      case 'percent': {
        var part = evalNode(node.arg, null);
        return base === null ? part / 100 : (base * part) / 100;
      }

      case 'factorial':
        return factorial(evalNode(node.arg, base));

      case 'binary': {
        if (node.op === '+' || node.op === '-') {
          var l = evalNode(node.left, base);
          var r = evalNode(node.right, l);
          return node.op === '+' ? l + r : l - r;
        }

        var left = evalNode(node.left, base);
        var right = evalNode(node.right, base);

        if (node.op === '*') return left * right;
        if (node.op === '/') {
          if (right === 0) fail('На ноль делить нельзя');
          return left / right;
        }
        if (node.op === '^') {
          var value = Math.pow(left, right);
          if (Number.isNaN(value)) fail('Такая степень не имеет смысла');
          return value;
        }
        if (node.op === 'mod') {
          if (right === 0) fail('Остаток от деления на ноль не определён');
          return left - right * Math.floor(left / right);
        }
        fail('Неизвестная операция');
      }

      case 'call': {
        var def = FUNCS[node.name];
        var args = [];
        for (var i = 0; i < node.args.length; i++) {
          // внутри функции процент остаётся обычной долей: sin(50%) = sin(0,5)
          args.push(evalNode(node.args[i], null));
        }
        return def.raw ? def.fn(args) : def.fn(args[0]);
      }

      default:
        fail('Что-то пошло не так при вычислении');
    }
  }

  function setAngleUnit(unit) {
    angleUnit = unit === 'rad' ? 'rad' : 'deg';
  }

  function getAngleUnit() {
    return angleUnit;
  }

  function parse(source) {
    var src = String(source).trim();
    if (!src) fail('Пустое выражение');
    if (src.length > MAX_INPUT) fail('Слишком длинное выражение');
    var parser = new Parser(tokenize(src));
    var ast = parser.parseExpression();
    if (parser.peek().t !== 'end') fail('Лишние символы в конце');
    return ast;
  }

  function evaluate(source, options) {
    var opts = options || {};
    var src = typeof source === 'string' ? source : null;
    if (src !== null && opts.ans !== undefined && opts.ans !== null) {
      src = withAns(src, opts.ans);
    }
    var ast = src === null ? source : parse(src);

    var savedAngle = angleUnit;
    if (opts.angle) angleUnit = opts.angle === 'rad' ? 'rad' : 'deg';

    try {
      var value = evalNode(ast, null);
      if (typeof value !== 'number' || Number.isNaN(value)) fail('Результат не является числом');
      if (!Number.isFinite(value)) fail('Получилось слишком большое число');
      return value;
    } finally {
      angleUnit = savedAngle;
    }
  }

  // Подстановка прошлого результата вместо ans
  function withAns(source, ansValue) {
    if (typeof source !== 'string') return source;
    var s = Number(ansValue);
    if (!isFinite(s)) s = 0;
    s = String(s);
    // отрицательное число оборачиваем в скобки, иначе «-5^2» изменит знак
    if (s.charAt(0) === '-') s = '(' + s + ')';
    return source.replace(/\bans\b/gi, s);
  }

  // ---------- форматирование ----------

  var GROUP_RE = /(\d)(?=(\d{3})+(?!\d))/g;
  var MINUS = '\u2212';

  /*
   * Строка для повторного ввода: всё, что поле принимает на вход.
   * Без пробелов между разрядами и только с ASCII-минусом,
   * иначе «−3 × 2» после подстановки в строку не разберётся.
   */
  function toInputString(value) {
    if (!isFinite(value)) return formatNumber(value);
    if (value === 0) return '0';
    var abs = Math.abs(value);
    if (abs >= 1e15 || abs < 1e-9) {
      return value.toExponential(8).replace(/\.?0+e/, 'e').replace('e+', 'e');
    }
    return String(value);
  }

  function formatNumber(value, options) {
    var opts = options || {};
    var group = opts.group !== false;
    var maxDigits = opts.digits != null ? opts.digits : 12;

    if (value === 0) return '0';
    if (Number.isNaN(value)) return 'не число';
    if (!Number.isFinite(value)) return value > 0 ? '∞' : '−∞';

    var abs = Math.abs(value);
    var negative = value < 0;

    if (abs >= 1e15 || abs < 1e-9) {
      var exp = value.toExponential(8)
        .replace(/\.?0+e/, 'e')
        .replace('e+', 'e')
        .replace('e-', 'e−');
      return exp.replace('.', ',');
    }

    var text;
    if (Number.isInteger(value) && abs < 9e15) {
      text = String(Math.abs(value));
      if (group) text = text.replace(GROUP_RE, '$1 ');
      return negative ? '−' + text : text;
    }

    var rounded = parseFloat(abs.toPrecision(maxDigits));
    var parts = String(rounded).split('.');
    var intPart = parts[0];
    var frac = parts[1] || '';

    if (group) intPart = intPart.replace(GROUP_RE, '$1 ');
    if (frac) frac = frac.replace(/0+$/, '');

    text = frac ? intPart + ',' + frac : intPart;
    return negative ? '−' + text : text;
  }

  function formatCompact(value) {
    if (!isFinite(value)) return formatNumber(value);
    var sign = value < 0 ? '−' : '';
    var abs = Math.abs(value);
    if (abs >= 1e12) return sign + trimZeros(abs / 1e12) + ' трлн';
    if (abs >= 1e9) return sign + trimZeros(abs / 1e9) + ' млрд';
    if (abs >= 1e6) return sign + trimZeros(abs / 1e6) + ' млн';
    if (abs >= 1e5) return sign + trimZeros(abs / 1e3) + ' тыс.';
    return formatNumber(value);
  }

  function trimZeros(x) {
    return String(parseFloat(x.toPrecision(4))).replace('.', ',');
  }

  var api = {
    CalcError: CalcError,
    parse: parse,
    evaluate: evaluate,
    withAns: withAns,
    formatNumber: formatNumber,
    formatCompact: formatCompact,
    toInputString: toInputString,
    setAngleUnit: setAngleUnit,
    getAngleUnit: getAngleUnit
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  global.Expressions = api;
})(typeof window !== 'undefined' ? window : globalThis);
