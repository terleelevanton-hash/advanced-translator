/*
 * Конвертер единиц.
 * Внутри каждой категории значение приводится к базовой единице
 * умножением на коэффициент, а потом делится на коэффициент нужной.
 * Температура так не работает, поэтому у неё отдельные функции.
 */
(function (global) {
  'use strict';

  function lin(label, factor) {
    return { label: label, factor: factor };
  }

  var CATEGORIES = {
    length: {
      title: 'Длина',
      base: 'м',
      units: {
        mm: lin('миллиметр', 0.001),
        cm: lin('сантиметр', 0.01),
        m: lin('метр', 1),
        km: lin('километр', 1000),
        inch: lin('дюйм', 0.0254),
        ft: lin('фут', 0.3048),
        yd: lin('ярд', 0.9144),
        mile: lin('миля', 1609.344),
        nmi: lin('морская миля', 1852)
      }
    },

    mass: {
      title: 'Масса',
      base: 'кг',
      units: {
        mg: lin('миллиграмм', 0.000001),
        g: lin('грамм', 0.001),
        kg: lin('килограмм', 1),
        t: lin('тонна', 1000),
        oz: lin('унция', 0.028349523125),
        lb: lin('фунт', 0.45359237),
        stone: lin('стоун', 6.35029318)
      }
    },

    area: {
      title: 'Площадь',
      base: 'м²',
      units: {
        mm2: lin('мм²', 0.000001),
        cm2: lin('см²', 0.0001),
        m2: lin('м²', 1),
        sotka: lin('сотка', 100),
        ha: lin('гектар', 10000),
        km2: lin('км²', 1000000),
        ft2: lin('фут²', 0.09290304),
        acre: lin('акр', 4046.8564224)
      }
    },

    volume: {
      title: 'Объём',
      base: 'л',
      units: {
        ml: lin('миллилитр', 0.001),
        cm3: lin('см³', 0.001),
        l: lin('литр', 1),
        m3: lin('м³', 1000),
        gal: lin('галлон (US)', 3.785411784),
        pint: lin('пинта (US)', 0.473176473),
        barrel: lin('баррель нефтяной', 158.987294928)
      }
    },

    speed: {
      title: 'Скорость',
      base: 'м/с',
      units: {
        ms: lin('м/с', 1),
        kmh: lin('км/ч', 1 / 3.6),
        mph: lin('миль/ч', 0.44704),
        knot: lin('узел', 0.514444444)
      }
    },

    time: {
      title: 'Время',
      base: 'с',
      units: {
        ms: lin('миллисекунда', 0.001),
        s: lin('секунда', 1),
        min: lin('минута', 60),
        h: lin('час', 3600),
        day: lin('сутки', 86400),
        week: lin('неделя', 604800)
      }
    },

    angle: {
      title: 'Угол',
      base: '°',
      units: {
        deg: lin('градус', 1),
        rad: lin('радиан', 180 / Math.PI),
        turn: lin('оборот', 360)
      }
    },

    temp: {
      title: 'Температура',
      base: '°C',
      units: {
        c: { label: '°C' },
        f: { label: '°F' },
        k: { label: 'K' }
      }
    },

    data: {
      title: 'Данные',
      base: 'байт',
      units: {
        bit: lin('бит', 0.125),
        b: lin('байт', 1),
        kb: lin('КБ', 1024),
        mb: lin('МБ', 1024 * 1024),
        gb: lin('ГБ', 1024 * 1024 * 1024),
        tb: lin('ТБ', 1024 * 1024 * 1024 * 1024)
      }
    },

    energy: {
      title: 'Энергия',
      base: 'Дж',
      units: {
        j: lin('джоуль', 1),
        kj: lin('килоджоуль', 1000),
        cal: lin('калория', 4.184),
        kcal: lin('килокалория', 4184),
        kwh: lin('кВт·ч', 3600000)
      }
    },

    power: {
      title: 'Мощность',
      base: 'Вт',
      units: {
        w: lin('ватт', 1),
        kw: lin('киловатт', 1000),
        hp: lin('лошадиная сила', 735.49875)
      }
    },

    pressure: {
      title: 'Давление',
      base: 'Па',
      units: {
        pa: lin('паскаль', 1),
        kpa: lin('килопаскаль', 1000),
        bar: lin('бар', 100000),
        atm: lin('атмосфера', 101325),
        mmhg: lin('мм рт. ст.', 133.322387415)
      }
    }
  };

  function toCelsius(value, unit) {
    if (unit === 'f') return ((value - 32) * 5) / 9;
    if (unit === 'k') return value - 273.15;
    return value;
  }

  function fromCelsius(celsius, unit) {
    if (unit === 'f') return (celsius * 9) / 5 + 32;
    if (unit === 'k') return celsius + 273.15;
    return celsius;
  }

  function convert(categoryId, fromUnit, toUnit, value) {
    var cat = CATEGORIES[categoryId];
    if (!cat) throw new Error('Нет такой категории');
    if (!cat.units[fromUnit] || !cat.units[toUnit]) throw new Error('Нет такой единицы');

    if (categoryId === 'temp') {
      return fromCelsius(toCelsius(value, fromUnit), toUnit);
    }

    var baseValue = value * cat.units[fromUnit].factor;
    return baseValue / cat.units[toUnit].factor;
  }

  function unitsOf(categoryId) {
    var cat = CATEGORIES[categoryId];
    if (!cat) return [];
    return Object.keys(cat.units).map(function (id) {
      return { id: id, label: cat.units[id].label };
    });
  }

  function defaultPair(categoryId) {
    var ids = Object.keys(CATEGORIES[categoryId].units);
    return { from: ids[0], to: ids[1] };
  }

  global.Units = {
    CATEGORIES: CATEGORIES,
    convert: convert,
    unitsOf: unitsOf,
    defaultPair: defaultPair
  };
})(typeof window !== 'undefined' ? window : globalThis);

if (typeof module !== 'undefined' && module.exports) {
  module.exports = (typeof window !== 'undefined' ? window : globalThis).Units;
}
