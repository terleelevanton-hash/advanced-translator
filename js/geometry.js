/*
 * Геометрические формулы: плоские фигуры и тела.
 * Каждая формула знает свои поля и как посчитать результат.
 * Значение результата форматирует интерфейс, здесь только числа.
 */
(function (global) {
  'use strict';

  var PI = Math.PI;

  function result(lines) {
    return { lines: lines };
  }

  function f(key, label, value, unit) {
    return { key: key, label: label, default: value, unit: unit || '' };
  }

  function line(label, value, unit) {
    return { label: label, value: value, unit: unit || '' };
  }

  var FORMULAS = [
    {
      group: 'Круг и окружность',
      name: 'Площадь круга',
      formula: 'S = πr²',
      fields: [f('r', 'r', 5, 'см')],
      compute: function (v) {
        return result([line('Площадь', PI * v.r * v.r, 'см²')]);
      }
    },
    {
      group: 'Круг и окружность',
      name: 'Длина окружности',
      formula: 'C = 2πr',
      fields: [f('r', 'r', 5, 'см')],
      compute: function (v) {
        return result([line('Длина', 2 * PI * v.r, 'см')]);
      }
    },
    {
      group: 'Треугольник',
      name: 'Площадь через основание и высоту',
      formula: 'S = ½ · a · h',
      fields: [f('a', 'a', 6, 'см'), f('h', 'h', 4, 'см')],
      compute: function (v) {
        return result([line('Площадь', 0.5 * v.a * v.h, 'см²')]);
      }
    },
    {
      group: 'Треугольник',
      name: 'Гипотенуза по Пифагору',
      formula: 'c = √(a² + b²)',
      fields: [f('a', 'катет a', 3, 'см'), f('b', 'катет b', 4, 'см')],
      compute: function (v) {
        return result([line('Гипотенуза', Math.sqrt(v.a * v.a + v.b * v.b), 'см')]);
      }
    },
    {
      group: 'Треугольник',
      name: 'Площадь по трём сторонам (Герон)',
      formula: 'S = √(p(p−a)(p−b)(p−c))',
      fields: [f('a', 'a', 3, 'см'), f('b', 'b', 4, 'см'), f('c', 'c', 5, 'см')],
      compute: function (v) {
        var p = (v.a + v.b + v.c) / 2;
        var inner = p * (p - v.a) * (p - v.b) * (p - v.c);
        if (inner < 0) throw new Error('Таких сторон у треугольника не бывает');
        return result([line('Периметр', 2 * p, 'см'), line('Площадь', Math.sqrt(inner), 'см²')]);
      }
    },
    {
      group: 'Четырёхугольники',
      name: 'Площадь прямоугольника',
      formula: 'S = a · b',
      fields: [f('a', 'a', 6, 'см'), f('b', 'b', 4, 'см')],
      compute: function (v) {
        return result([line('Площадь', v.a * v.b, 'см²'), line('Периметр', 2 * (v.a + v.b), 'см')]);
      }
    },
    {
      group: 'Четырёхугольники',
      name: 'Площадь трапеции',
      formula: 'S = ½ · (a + b) · h',
      fields: [f('a', 'a', 8, 'см'), f('b', 'b', 5, 'см'), f('h', 'h', 4, 'см')],
      compute: function (v) {
        return result([line('Площадь', 0.5 * (v.a + v.b) * v.h, 'см²')]);
      }
    },
    {
      group: 'Четырёхугольники',
      name: 'Площадь ромба по диагоналям',
      formula: 'S = (d₁ · d₂) / 2',
      fields: [f('d1', 'd₁', 6, 'см'), f('d2', 'd₂', 8, 'см')],
      compute: function (v) {
        var area = (v.d1 * v.d2) / 2;
        var side = Math.sqrt(Math.pow(v.d1 / 2, 2) + Math.pow(v.d2 / 2, 2));
        return result([line('Площадь', area, 'см²'), line('Сторона', side, 'см')]);
      }
    },
    {
      group: 'Многоугольники',
      name: 'Правильный n-угольник',
      formula: 'S = n · a² / (4 · tg(π/n))',
      fields: [f('n', 'n сторон', 6, ''), f('a', 'сторона a', 4, 'см')],
      compute: function (v) {
        var n = Math.round(v.n);
        if (n < 3) throw new Error('У многоугольника минимум три стороны');
        var tan = Math.tan(PI / n);
        return result([
          line('Площадь', (n * v.a * v.a) / (4 * tan), 'см²'),
          line('Периметр', n * v.a, 'см')
        ]);
      }
    },
    {
      group: 'Тела',
      name: 'Шар',
      formula: 'V = 4/3πr³, S = 4πr²',
      fields: [f('r', 'r', 5, 'см')],
      compute: function (v) {
        return result([
          line('Объём', (4 / 3) * PI * Math.pow(v.r, 3), 'см³'),
          line('Поверхность', 4 * PI * v.r * v.r, 'см²')
        ]);
      }
    },
    {
      group: 'Тела',
      name: 'Цилиндр',
      formula: 'V = πr²h, S = 2πr(r + h)',
      fields: [f('r', 'r', 4, 'см'), f('h', 'h', 10, 'см')],
      compute: function (v) {
        return result([
          line('Объём', PI * v.r * v.r * v.h, 'см³'),
          line('Поверхность', 2 * PI * v.r * (v.r + v.h), 'см²')
        ]);
      }
    },
    {
      group: 'Тела',
      name: 'Конус',
      formula: 'V = ⅓πr²h',
      fields: [f('r', 'r', 4, 'см'), f('h', 'h', 9, 'см')],
      compute: function (v) {
        var l = Math.sqrt(v.r * v.r + v.h * v.h);
        return result([
          line('Объём', (PI * v.r * v.r * v.h) / 3, 'см³'),
          line('Образующая', l, 'см'),
          line('Полная поверхность', PI * v.r * (v.r + l), 'см²')
        ]);
      }
    },
    {
      group: 'Тела',
      name: 'Прямоугольный параллелепипед',
      formula: 'V = a·b·c, S = 2(ab + bc + ac)',
      fields: [f('a', 'a', 6, 'см'), f('b', 'b', 4, 'см'), f('c', 'c', 3, 'см')],
      compute: function (v) {
        return result([
          line('Объём', v.a * v.b * v.c, 'см³'),
          line('Поверхность', 2 * (v.a * v.b + v.b * v.c + v.a * v.c), 'см²'),
          line('Диагональ', Math.sqrt(v.a * v.a + v.b * v.b + v.c * v.c), 'см')
        ]);
      }
    }
  ];

  global.Geometry = { FORMULAS: FORMULAS };
})(typeof window !== 'undefined' ? window : globalThis);

if (typeof module !== 'undefined' && module.exports) {
  module.exports = (typeof window !== 'undefined' ? window : globalThis).Geometry;
}
