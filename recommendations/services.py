"""Django nesneleri ile öneri motoru arasındaki dönüşümler."""
from urllib.parse import urlencode

from recipes.ingredients import ingredient_key
from recipes.models import Equipment, Ingredient, Recipe
from recipes.presentation import decorate

from .engine import Candidate, STRATEGIES, recommend


COMMON = ("Yumurta", "Domates", "Yeşil biber", "Zeytinyağı", "Yoğurt", "Patates",
          "Makarna", "Soğan", "Ekmek", "Beyaz peynir", "Süt", "Su", "Sıvı yağ", "Muz")
TOOL_ORDER = ("Tava", "Tencere", "Fırın", "Blender", "Tost makinesi", "Mikrodalga")
EXAMPLES = (
    ("Menemen", "Tavada kahvaltı", ("Yumurta", "Domates", "Zeytinyağı"), ("Tava",), 1, 20),
    ("Muzlu yulaf kasesi", "Ocaksız atıştırmalık", ("Yoğurt", "Yulaf ezmesi", "Muz"), (), 0, 10),
    ("Tek tencerede salçalı makarna", "Tek tencere", ("Makarna", "Domates salçası", "Sıvı yağ", "Su"),
     ("Tencere",), 1, 20),
)


def choices():
    def ordered(items, priorities):
        rank = {name: index for index, name in enumerate(priorities)}
        return sorted(items, key=lambda x: (rank.get(x.name, len(rank)), ingredient_key(x.name)))

    foods = Ingredient.objects.filter(recipeingredient__isnull=False).distinct()
    return ordered(foods, COMMON), ordered(Equipment.objects.all(), TOOL_ORDER)


def examples(foods, tools):
    """Örnekler veri eklemez. İlgili katalog kaydı yoksa o örneği gösterme."""
    food_ids = {food.name: food.pk for food in foods}
    tool_ids = {tool.name: tool.pk for tool in tools}
    samples = Recipe.objects.filter(
        author__username="nepisirsem_editor", title__in=[entry[0] for entry in EXAMPLES],
    ).select_related("author")
    by_title = {recipe.title: recipe for recipe in samples}
    cards = []
    for title, label, food_names, tool_names, eyes, limit in EXAMPLES:
        recipe = by_title.get(title)
        if not recipe or not set(food_names) <= food_ids.keys() or not set(tool_names) <= tool_ids.keys():
            continue
        decorate(recipe)
        query = urlencode({
            "malzeme": [food_ids[n] for n in food_names], "arac": [tool_ids[n] for n in tool_names],
            "ocak": eyes, "sure": limit, "sirala": "uyum",
        }, doseq=True)
        cards.append({"title": label, "cover": recipe.cover, "foods": food_names,
                      "tools": tool_names, "burners": eyes, "minutes": limit, "query": query})
    return cards


def suggestions(kitchen, order):
    # Kullanıcı tarifleri de aynı sorgudan geçer. Ön yükleme ile tarif başına ek sorgu yok.
    # Eşleşme için en az bir zorunlu malzeme gerekir. İlk elemeyi SQL'de yap.
    possible = Recipe.objects.filter(
        ingredient_lines__optional=False, ingredient_lines__ingredient_id__in=kitchen.foods,
    )
    if kitchen.burners is not None:
        possible = possible.filter(burners_required__lte=kitchen.burners)
    queryset = possible.distinct().select_related("author", "category").prefetch_related(
        "ingredient_lines__ingredient", "equipment",
    )
    records = {}
    candidates = []
    for recipe in queryset:
        lines = [line for line in recipe.ingredient_lines.all() if not line.optional]
        tools = list(recipe.equipment.all())
        records[recipe.pk] = recipe, lines, tools
        candidates.append(Candidate(
            pk=recipe.pk, required=frozenset(line.ingredient_id for line in lines),
            tools=frozenset(tool.pk for tool in tools), burners=recipe.burners_required,
            minutes=recipe.total_minutes, cost=recipe.cost_per_serving,
        ))

    results = []
    for match in recommend(candidates, kitchen, STRATEGIES[order or "uyum"]):
        recipe, lines, tools = records[match.recipe.pk]
        decorate(recipe)
        results.append({
            "recipe": recipe, "tools": tools, "score": match.percent, "total": len(lines),
            "present": match.present, "gap": len(match.missing),
            "missing": [line for line in lines if line.ingredient_id in match.missing],
        })
    return results
