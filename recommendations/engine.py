"""Veritabanından ve arayüzden bağımsız eşleştirme ve sıralama kuralları."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction


@dataclass(frozen=True)
class Kitchen:
    foods: frozenset[int]
    tools: frozenset[int]
    burners: int | None = None
    minutes: int | None = None


@dataclass(frozen=True)
class Candidate:
    pk: int
    required: frozenset[int]
    tools: frozenset[int]
    burners: int
    minutes: int
    cost: Decimal | None


@dataclass(frozen=True)
class Match:
    recipe: Candidate
    missing: frozenset[int]

    @property
    def present(self):
        return len(self.recipe.required) - len(self.missing)

    @property
    def coverage(self):
        return Fraction(self.present, len(self.recipe.required))

    @property
    def percent(self):
        return round(100 * self.coverage)


def compare(recipe, kitchen):
    """İmkânlar kesin koşuldur. Yalnızca zorunlu malzemelerden en çok ikisi eksik olabilir."""
    if kitchen.burners is not None and recipe.burners > kitchen.burners:
        return None
    if kitchen.minutes is not None and recipe.minutes > kitchen.minutes:
        return None
    if not recipe.tools.issubset(kitchen.tools):
        return None
    if not recipe.required.intersection(kitchen.foods):
        return None
    missing = recipe.required - kitchen.foods
    return Match(recipe, missing) if len(missing) <= 2 else None


# Strategy deseni. Aynı uygunluk kurallarıyla farklı sıralamalar üretilebilir.
def by_coverage(match):
    return -match.coverage, match.recipe.minutes


def by_time(match):
    return match.recipe.minutes, -match.coverage


def by_cost(match):
    # Bilinmeyen fiyat, ücretsiz bir porsiyon gibi değerlendirilmez.
    return match.recipe.cost is None, match.recipe.cost, -match.coverage, match.recipe.minutes


STRATEGIES = {"uyum": by_coverage, "sure": by_time, "maliyet": by_cost}


def recommend(candidates, kitchen, strategy=by_coverage):
    matches = []
    for recipe in candidates:
        result = compare(recipe, kitchen)
        if result is not None:
            matches.append(result)
    # Önce tam, sonra bir, sonra iki eksik. Eşitlikte kimlik sırayı kararlı tutar.
    return sorted(matches, key=lambda m: (len(m.missing), strategy(m), m.recipe.pk))
