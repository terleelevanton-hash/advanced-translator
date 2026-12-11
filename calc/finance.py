"""
Финансовые расчёты: НДС, скидка, вклад, аннуитетный кредит.
Ставки здесь везде годовые и в процентах, как их пишут в договорах.
"""


def round2(value):
    """Деньги округляем до копеек."""
    return round(value + 1e-9, 2)


def _positive(value, label):
    if value is None or value <= 0:
        raise ValueError("%s должна быть больше нуля" % label)


def vat(amount, rate_percent, mode="add"):
    """
    НДС.

    mode="add"     — сумма без налога, налог начисляется сверху;
    mode="extract" — сумма уже с налогом, налог выделяется из неё.
    """
    if amount is None or amount < 0:
        raise ValueError("Сумма должна быть неотрицательной")
    if rate_percent is None or rate_percent < 0:
        raise ValueError("Ставка должна быть неотрицательной")

    rate = rate_percent / 100

    if mode == "extract":
        total = amount
        tax = amount * rate / (1 + rate)
    else:
        total = amount * (1 + rate)
        tax = total - amount

    return {
        "net": round2(total - tax),
        "tax": round2(tax),
        "total": round2(total),
    }


def discount(price, percent):
    """Скидка: сколько сэкономим и сколько платить."""
    if price is None or price < 0:
        raise ValueError("Цена должна быть неотрицательной")
    if percent is None or percent < 0 or percent > 100:
        raise ValueError("Скидка должна быть от 0 до 100%")

    saved = price * percent / 100
    return {"saved": round2(saved), "final": round2(price - saved)}


def deposit(amount, annual_rate, years, period=12):
    """
    Вклад.

    period — сколько раз в год начисляются проценты; 0 означает
    «без капитализации», то есть простой процент.
    """
    _positive(amount, "Сумма")
    if annual_rate is None or annual_rate < 0:
        raise ValueError("Ставка должна быть неотрицательной")
    _positive(years, "Срок")
    if period not in (0, 1, 4, 12, 365):
        raise ValueError("Неизвестный период капитализации")

    rate = annual_rate / 100

    if period == 0:
        total = amount * (1 + rate * years)
        effective = rate
    else:
        total = amount * (1 + rate / period) ** (period * years)
        effective = (1 + rate / period) ** period - 1

    return {
        "total": round2(total),
        "income": round2(total - amount),
        "effective_percent": round2(effective * 100),
    }


def loan(amount, annual_rate, months):
    """Аннуитет: одинаковый платёж каждый месяц."""
    _positive(amount, "Сумма")
    _positive(months, "Срок")
    if annual_rate is None or annual_rate < 0:
        raise ValueError("Ставка должна быть неотрицательной")

    months = int(round(months))
    monthly_rate = annual_rate / 100 / 12

    if monthly_rate == 0:
        payment = amount / months
    else:
        payment = amount * monthly_rate / (1 - (1 + monthly_rate) ** -months)

    total = payment * months
    return {
        "payment": round2(payment),
        "total": round2(total),
        "overpay": round2(total - amount),
    }


def daily_interest(amount, annual_rate):
    """Сколько процентов набегает за день — иногда спрашивают в банке."""
    _positive(amount, "Сумма")
    if annual_rate is None or annual_rate < 0:
        raise ValueError("Ставка должна быть неотрицательной")
    return round2(amount * annual_rate / 100 / 365)
