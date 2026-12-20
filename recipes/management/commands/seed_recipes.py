"""Katalog verisini Django modellerine yükler. Mevcut nesneleri güncellemez."""
import json
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from recipes.models import Category, Equipment, Ingredient, Recipe, RecipeIngredient, RecipeStep
from student.models import MealPlan, MealPlanItem

DATA = Path(__file__).resolve().parents[2] / "data"
EDITOR = "nepisirsem_editor"


def read_data(filename):
    return json.loads((DATA / filename).read_text(encoding="utf-8"))


def get_editor():
    users = get_user_model().objects
    editor = users.filter(username=EDITOR).first()
    if editor is None:
        # Oturum açamayan bir katalog yazarı oluşturur.
        return users.create_user(
            username=EDITOR, first_name="Ne Pişirsem?", last_name="Mutfağı",
            password=None, is_active=False,
        )
    if (editor.is_active or editor.has_usable_password() or editor.is_staff
            or editor.is_superuser or editor.first_name != "Ne Pişirsem?"):
        raise CommandError(f"{EDITOR} kullanıcı adı başka bir hesapta kullanılıyor.")
    return editor


def add_recipe(editor, row):
    title = row["title"]
    current = Recipe.objects.filter(author=editor, title=title).first()
    if current:
        return current, False

    category, _ = Category.objects.get_or_create(name=row["category"])
    recipe = Recipe(
        title=title, author=editor, category=category, summary=row["summary"],
        prep_minutes=row["prep_minutes"], cook_minutes=row["cook_minutes"],
        difficulty=row["difficulty"], servings=row["servings"],
        cost_per_serving=row["cost_per_serving"], is_student=row["is_student"],
        burners_required=row["burners_required"],
    )
    recipe.full_clean()
    recipe.save()

    tools = [Equipment.objects.get_or_create(name=name)[0] for name in row["equipment"]]
    recipe.equipment.set(tools)
    if not row["steps"] or not any(not line["optional"] for line in row["ingredients"]):
        raise CommandError(f"{title} için adım veya zorunlu malzeme eksik.")
    for line in row["ingredients"]:
        ingredient, _ = Ingredient.objects.get_or_create(name=line["name"])
        RecipeIngredient.objects.create(
            recipe=recipe, ingredient=ingredient, amount=line["amount"], optional=line["optional"],
        )
    RecipeStep.objects.bulk_create([
        RecipeStep(recipe=recipe, number=number, description=step)
        for number, step in enumerate(row["steps"], 1)
    ])
    return recipe, True


def add_menu(row, recipes):
    menu, created = MealPlan.objects.get_or_create(
        title=row["title"], defaults={"description": row["description"]},
    )
    if not created:
        return False
    for item in row["items"]:
        if item["meal"] not in MealPlanItem.Meal.values or item["recipe"] not in recipes:
            raise CommandError(f"Geçersiz öğün veya tarif içeren menü: {menu.title}")
        MealPlanItem.objects.create(plan=menu, recipe=recipes[item["recipe"]], meal=item["meal"])
    return True


class Command(BaseCommand):
    help = "Örnek tarifleri ve ekonomik menüleri ekler. Aynı kaydı tekrar oluşturmaz."

    @transaction.atomic
    def handle(self, *args, **options):
        rows = read_data("tarifler.json")
        plans = read_data("menuler.json")
        editor = get_editor()
        recipes = {}
        created_count = 0
        for row in rows:
            if row["title"] in recipes:
                raise CommandError(f"Tekrarlanan tarif adı: {row['title']}")
            recipe, created = add_recipe(editor, row)
            recipes[recipe.title] = recipe
            created_count += int(created)
        new_plans = sum(add_menu(row, recipes) for row in plans)
        catalog = Recipe.objects.filter(pk__in=[r.pk for r in recipes.values()])
        self.stdout.write(f"Yeni tarif: {created_count} | Yeni menü: {new_plans}")
        self.stdout.write(f"Katalog: {catalog.count()} tarif | {catalog.filter(is_student=True).count()} öğrenci işi | "
                          f"{catalog.filter(burners_required=0).count()} ocaksız")
        self.stdout.write(f"Kategori: {catalog.values('category').order_by().distinct().count()} | "
                          f"Malzeme: {Ingredient.objects.filter(recipes__in=catalog).distinct().count()} | "
                          f"Araç gereç: {Equipment.objects.filter(recipes__in=catalog).distinct().count()}")
        self.stdout.write(f"Ekonomik menü: {MealPlan.objects.filter(title__in=[p['title'] for p in plans]).count()}")
        for name in ["Menemen", "Kaşarlı tost", "Yoğurtlu nohut salatası"]:
            if name in recipes:
                r = recipes[name]
                self.stdout.write(f"  - {name} / {r.total_minutes} dk / {r.servings} porsiyon")
