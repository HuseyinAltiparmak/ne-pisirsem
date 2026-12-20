"""Önce kayıtları kontrol et, sonra eksikleri tek işlemde toplu ekle."""
import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from recipes.ingredients import ingredient_key
from recipes.models import Category, Equipment, Ingredient, Recipe, RecipeIngredient, RecipeStep
from recipes.quantities import parse_amount
from .seed_recipes import get_editor

DATA = Path(__file__).resolve().parents[2] / "data"


def key(name):
    return ingredient_key(" ".join(name.split()))


def read_archive():
    rows = json.loads((DATA / "arsiv.json").read_text(encoding="utf-8"))
    covers = json.loads((DATA / "arsiv_gorselleri.json").read_text(encoding="utf-8"))
    seen = set()
    for row in rows:
        title = row["title"]
        ingredients = row["ingredients"]
        tools = row["equipment"]
        if not title.strip() or len(title) > 150 or key(title) in seen:
            raise CommandError(f"Boş, uzun veya yinelenen başlık — {title}")
        seen.add(key(title))
        if not (title in covers and len(row["steps"]) >= 3 and all(s.strip() for s in row["steps"])
                and row["difficulty"] in Recipe.Difficulty.values and row["category"].strip()
                and 0 < row["servings"] <= 32767 and 0 < Decimal(row["cost_per_serving"]) < 1000000
                and min(row["prep_minutes"], row["cook_minutes"]) >= 0
                and row["prep_minutes"] + row["cook_minutes"] > 0
                and bool(set(tools) & {"Tava", "Tencere"}) == bool(row["burners_required"])
                and len(set(tools)) == len(tools) and all(0 < len(n.strip()) <= 90 for n in tools)
                and any(not x["optional"] for x in ingredients)
                and len({key(x["name"]) for x in ingredients}) == len(ingredients)
                and all(0 < len(x["name"].strip()) <= 90 and parse_amount(x["amount"]) is not None
                        and len(x["amount"]) <= 80 for x in ingredients)):
            raise CommandError(f"Geçersiz tarif verisi — {title}")
    if not rows or set(covers) != {r["title"] for r in rows}:
        raise CommandError("Kapak listesi tariflerle uyuşmuyor.")
    for tag in set(covers.values()):
        if not (settings.BASE_DIR / "static" / "images" / "arsiv" / f"{tag}.jpg").is_file():
            raise CommandError(f"Eksik katalog fotoğrafı — {tag}")
    return rows


def get_names(model, names):
    # Örneğin kullanıcının daha önce eklediği "avokado" kaydı yeniden kullanılır.
    existing = {key(obj.name): obj for obj in model.objects.order_by("-pk")}
    needed = {key(name): name for name in names if key(name) not in existing}
    if needed:
        model.objects.bulk_create([model(name=name) for name in sorted(needed.values())])
        existing.update({key(item.name): item for item in model.objects.filter(name__in=needed.values())})
    return existing


@transaction.atomic
def insert(rows):
    editor = get_editor()
    titles = {key(name) for name in Recipe.objects.values_list("title", flat=True)}
    new = [r for r in rows if key(r["title"]) not in titles]
    if not new:
        return 0
    categories = get_names(Category, (r["category"] for r in new))
    foods = get_names(Ingredient, (x["name"] for r in new for x in r["ingredients"]))
    tools = get_names(Equipment, (name for r in new for name in r["equipment"]))

    fields = ("title", "summary", "servings", "prep_minutes", "cook_minutes",
              "difficulty", "is_student", "burners_required")
    recipes = [
        Recipe(author=editor, category=categories[key(r["category"])],
               cost_per_serving=Decimal(r["cost_per_serving"]), **{k: r[k] for k in fields})
        for r in new
    ]
    Recipe.objects.bulk_create(recipes, batch_size=60)
    if recipes[0].pk is None:
        by_name = dict(Recipe.objects.filter(author=editor).values_list("title", "pk"))
        for recipe in recipes:
            recipe.pk = by_name[recipe.title]

    through = Recipe.equipment.through
    # SQLite değişken sayısı ve bellek kullanımı için küçük gruplar kullanılır.
    for start in range(0, len(new), 120):
        requirements, measures, instructions = [], [], []
        for recipe, r in zip(recipes[start:start + 120], new[start:start + 120]):
            for name in r["equipment"]:
                requirements.append(through(recipe_id=recipe.pk, equipment_id=tools[key(name)].pk))
            for line in r["ingredients"]:
                measures.append(RecipeIngredient(
                    recipe_id=recipe.pk, ingredient=foods[key(line["name"])],
                    amount=line["amount"], optional=line["optional"],
                ))
            for number, step in enumerate(r["steps"], 1):
                instructions.append(RecipeStep(recipe_id=recipe.pk, number=number, description=step))
        through.objects.bulk_create(requirements, batch_size=300)
        RecipeIngredient.objects.bulk_create(measures, batch_size=180)
        RecipeStep.objects.bulk_create(instructions, batch_size=240)
    return len(new)


class Command(BaseCommand):
    help = "Genişletilmiş arşivi yükler. Üye tariflerini ve aynı başlıklı mevcut kayıtları korur."

    def handle(self, *args, **options):
        rows = read_archive()
        with transaction.atomic():
            created = insert(rows)
            all_recipes = Recipe.objects.all()
            self.stdout.write(f"Yeni tarif: {created} | Zaten vardı: {len(rows) - created}")
            self.stdout.write(f"Toplam: {all_recipes.count()} tarif | "
                              f"{all_recipes.filter(is_student=True).count()} öğrenci işi | "
                              f"{all_recipes.filter(burners_required=0).count()} ocaksız")
            self.stdout.write(f"Kategori: {Category.objects.count()} | Malzeme: {Ingredient.objects.count()} | "
                              f"Araç gereç: {Equipment.objects.count()}")
