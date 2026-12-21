"""Aynı menüdeki tarifleri, kayıtlı porsiyon sayılarına göre birleştirir."""
from decimal import Decimal

from recipes.quantities import aggregate_amounts


def summarize_plan(items):
    groups = {}
    total = Decimal("0")
    portions = minutes = 0
    known = True
    for item in items:
        recipe = item.recipe
        portions += recipe.servings
        minutes += recipe.total_minutes
        if recipe.cost_per_serving is None:
            known = False
            item.full_cost = None
        else:
            item.full_cost = recipe.cost_per_serving * recipe.servings
            total += item.full_cost
        for line in recipe.ingredient_lines.all():
            key = line.ingredient_id, line.optional
            if key not in groups:
                groups[key] = {"name": line.ingredient.name, "optional": line.optional, "amounts": []}
            groups[key]["amounts"].append(line.amount)
    rows = [
        {"name": info["name"], "optional": info["optional"], "amount": aggregate_amounts(info["amounts"])}
        for info in groups.values()
    ]
    return {
        "total": total if portions and known else None, "portions": portions, "minutes": minutes,
        "rows": sorted(rows, key=lambda row: row["optional"]),
    }
