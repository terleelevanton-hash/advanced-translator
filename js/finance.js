/*
 * Финансовые расчёты: НДС, скидка, вклад, аннуитетный кредит.
 * Ставки — годовые в процентах, как их пишут в договорах.
 */
(function (global) {
  'use strict';

  var DAYS_IN_YEAR = 365;

  function round2(x) {
    return Math.round((x + Number.EPSILON) * 100) / 100;
  }

  function checkPositive(value, name) {
    if (!isFinite(value) || value <= 0) {
      throw new Error(name + ' должна быть больше нуля');
    }
  }

  // НДС: «начислить» — сверху к сумме, «выделить» — вытащить из уже включённого
  function vat(amount, ratePercent, mode) {
    if (!isFinite(amount) || amount < 0) throw new Error('Сумма должна быть неотрицательной');
    if (!isFinite(ratePercent) || ratePercent < 0) throw new Error('Ставка должна быть неотрицательной');

    var rate = ratePercent / 100;
    var tax;
    var total;

    if (mode === 'extract') {
      total = amount;
      tax = amount * rate / (1 + rate);
    } else {
      total = amount * (1 + rate);
      tax = total - amount;
    }

    return {
      tax: round2(tax),
      total: round2(total),
      net: round2(total - tax)
    };
  }

  function discount(price, percent) {
    if (!isFinite(price) || price < 0) throw new Error('Цена должна быть неотрицательной');
    if (!isFinite(percent) || percent < 0 || percent > 100) {
      throw new Error('Скидка должна быть от 0 до 100%');
    }
    var saved = price * percent / 100;
    return {
      saved: round2(saved),
      final: round2(price - saved)
    };
  }

  /*
   * Вклад. period — сколько раз в год начисляются проценты (0 — без капитализации).
   * При капитализации это сложный процент, иначе простой.
   */
  function deposit(amount, annualRate, years, period) {
    checkPositive(amount, 'Сумма');
    if (!isFinite(annualRate) || annualRate < 0) throw new Error('Ставка должна быть неотрицательной');
    checkPositive(years, 'Срок');
    if (![0, 1, 4, 12, 365].includes(period)) throw new Error('Неизвестный период капитализации');

    var rate = annualRate / 100;
    var total;
    var effective;

    if (period === 0) {
      total = amount * (1 + rate * years);
      effective = rate;
    } else {
      total = amount * Math.pow(1 + rate / period, period * years);
      effective = Math.pow(1 + rate / period, period) - 1;
    }

    return {
      total: round2(total),
      income: round2(total - amount),
      effectivePercent: round2(effective * 100)
    };
  }

  // Аннуитет: равный платёж каждый месяц
  function loan(amount, annualRate, months) {
    checkPositive(amount, 'Сумма');
    checkPositive(months, 'Срок');
    if (!isFinite(annualRate) || annualRate < 0) throw new Error('Ставка должна быть неотрицательной');

    months = Math.round(months);
    var monthlyRate = annualRate / 100 / 12;
    var payment;

    if (monthlyRate === 0) {
      payment = amount / months;
    } else {
      payment = amount * monthlyRate / (1 - Math.pow(1 + monthlyRate, -months));
    }

    var total = payment * months;
    return {
      payment: round2(payment),
      total: round2(total),
      overpay: round2(total - amount)
    };
  }

  // Сколько стоит один день пользования кредитом — иногда спрашивают
  function dailyInterest(amount, annualRate) {
    checkPositive(amount, 'Сумма');
    if (!isFinite(annualRate) || annualRate < 0) throw new Error('Ставка должна быть неотрицательной');
    return round2(amount * annualRate / 100 / DAYS_IN_YEAR);
  }

  global.Finance = {
    vat: vat,
    discount: discount,
    deposit: deposit,
    loan: loan,
    dailyInterest: dailyInterest,
    round2: round2
  };
})(typeof window !== 'undefined' ? window : globalThis);

if (typeof module !== 'undefined' && module.exports) {
  module.exports = (typeof window !== 'undefined' ? window : globalThis).Finance;
}
