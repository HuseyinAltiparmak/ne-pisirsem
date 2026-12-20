"""Tarif ölçülerini ve alışveriş listelerini aynı kesin kesir kurallarıyla hesaplar."""
from dataclasses import dataclass
from fractions import Fraction
import re


@dataclass(frozen=True)
class Measure:
    value: Fraction
    unit: str


# Açıkça tanınan ölçüleri hesapla. Aralık, paket açıklaması ve serbest metni koru.
UNITS = {
    "", "adet", "dilim", "diş", "yaprak", "dal", "tutam", "demet", "avuç", "parça",
    "orta boy", "küçük boy", "büyük boy", "küçük kutu", "kutu", "paket", "kase", "kâse",
    "çay bardağı", "su bardağı", "bardak", "fincan", "kahve fincanı", "yemek kaşığı",
    "tatlı kaşığı", "çay kaşığı", "kaşık", "litre", "ml", "kg", "g", "cl", "mg", "dl",
}
ALIASES = {"gr": "g", "gram": "g", "kilogram": "kg", "lt": "litre", "l": "litre",
           "mililitre": "ml", "kâse": "kase"}
SPECIAL = {"yarım": Fraction(1, 2), "çeyrek": Fraction(1, 4),
           "½": Fraction(1, 2), "¼": Fraction(1, 4), "¾": Fraction(3, 4)}
PATTERN = re.compile(
    r"(?P<number>(?:\d+ )?\d+/\d+|\d+ ?[½¼¾]|\d+(?:[.,]\d+)?|yarım|çeyrek|[½¼¾])"
    r" *(?P<unit>.*)"
)


def parse_amount(text):
    clean = " ".join(text.strip().translate(str.maketrans("İI", "iı")).lower().split())
    pieces = PATTERN.fullmatch(clean)
    if not pieces:
        return None
    number, unit = pieces.groups()
    unit = ALIASES.get(unit, unit)
    if unit not in UNITS:
        return None
    try:
        if number in SPECIAL:
            value = SPECIAL[number]
        elif number[-1] in SPECIAL:
            value = int(number[:-1]) + SPECIAL[number[-1]]
        else:
            value = sum(Fraction(part.replace(",", ".")) for part in number.split())
    except (ValueError, ZeroDivisionError):
        return None
    return Measure(value, unit) if value > 0 else None


def formatted(measure):
    value = measure.value
    whole, remainder = divmod(value.numerator, value.denominator)
    if not remainder:
        number = str(whole)
    elif 1000 % value.denominator == 0:
        decimal = str(remainder * 1000 // value.denominator).zfill(3).rstrip("0")
        number = f"{whole},{decimal}"
    else:
        number = (f"{whole} " if whole else "") + f"{remainder}/{value.denominator}"
    return f"{number} {measure.unit}".strip()


def scaled_amount(original, factor):
    if factor == 1:
        return original, False
    measure = parse_amount(original)
    if measure is None:
        return original, True
    return formatted(Measure(measure.value * factor, measure.unit)), False


def aggregate_amounts(amounts):
    """Toplanabilen birimler birleşir. Örneğin dilim ile gram ayrı görünür."""
    buckets, free = {}, []
    for text in amounts:
        measure = parse_amount(text)
        if measure is None:
            free.append(text)
        else:
            buckets[measure.unit] = buckets.get(measure.unit, Fraction(0)) + measure.value
    for large, small in (("kg", "g"), ("litre", "ml")):
        if large in buckets and small in buckets:
            buckets[small] += 1000 * buckets.pop(large)
    parts = [formatted(Measure(value, unit)) for unit, value in buckets.items()]
    return " + ".join(parts + free)


def portion_summary(recipe, lines, count):
    factor = Fraction(count, recipe.servings)
    amounts = []
    for line in lines:
        text, unchanged = scaled_amount(line.amount, factor)
        amounts.append({"pk": line.pk, "text": text, "unchanged": unchanged})
    cost = recipe.cost_per_serving
    return {
        "count": count, "amounts": amounts,
        "total": cost * count if cost is not None else None,
        "has_unscaled": any(item["unchanged"] for item in amounts),
    }
