from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from recipes.management.commands import seed_recipes
from recipes.models import Category, Equipment, Ingredient, Recipe, RecipeIngredient, RecipeStep
from student.models import MealPlan, MealPlanItem


def seed():
    call_command("seed_recipes", stdout=StringIO())


class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        seed()

    def test_catalog_counts(self):
        self.assertEqual(Recipe.objects.count(), 56)
        self.assertEqual(Category.objects.count(), 8)
        self.assertEqual(Ingredient.objects.count(), 68)
        self.assertEqual(Equipment.objects.count(), 11)
        self.assertEqual(Recipe.objects.filter(is_student=True).count(), 31)
        self.assertEqual(Recipe.objects.filter(burners_required=0).count(), 21)
        editor = get_user_model().objects.get(username=seed_recipes.EDITOR)
        self.assertFalse(editor.is_active)
        self.assertFalse(editor.has_usable_password())

    def test_measurements_steps_and_burners(self):
        for recipe in Recipe.objects.prefetch_related("steps", "ingredient_lines", "equipment"):
            with self.subTest(recipe=recipe.title):
                lines = list(recipe.ingredient_lines.all())
                self.assertTrue(any(not line.optional for line in lines))
                self.assertTrue(all(line.amount.strip() for line in lines))
                steps = list(recipe.steps.all())
                self.assertGreaterEqual(len(steps), 3)
                self.assertTrue(all(s.description.strip() for s in steps))
                self.assertEqual([s.number for s in steps], list(range(1, len(steps) + 1)))
                tools = {item.name for item in recipe.equipment.all()}
                self.assertEqual(bool(tools & {"Tava", "Tencere"}), recipe.burners_required > 0)
                if recipe.burners_required == 2:
                    self.assertTrue({"Tava", "Tencere"} <= tools)
                self.assertGreater(recipe.cost_per_serving, 0)

    def test_menu_shares_ingredients(self):
        self.assertEqual(MealPlan.objects.count(), 6)
        self.assertEqual(MealPlanItem.objects.count(), 12)
        for plan in MealPlan.objects.all():
            items = list(plan.items.select_related("recipe"))
            self.assertGreaterEqual(len({item.meal for item in items}), 2)
            self.assertTrue(all(item.recipe.is_student for item in items))
            foods = [
                set(item.recipe.ingredient_lines.filter(optional=False).values_list("ingredient__name", flat=True))
                for item in items
            ]
            self.assertTrue(set.intersection(*foods) - {"Su", "Tuz"})

    def test_repeat_preserves_data(self):
        recipe = Recipe.objects.get(title="Menemen")
        recipe.summary = "Kullanıcı tarafından düzenlenmiş açıklama"
        recipe.save()
        models = (Recipe, RecipeIngredient, RecipeStep, MealPlan, MealPlanItem)
        before = [model.objects.count() for model in models]
        seed()
        self.assertEqual(before, [model.objects.count() for model in models])
        self.assertEqual(Recipe.objects.get(pk=recipe.pk).summary, recipe.summary)


class ImportProtectionTests(TestCase):
    def test_existing_user_is_not_reused(self):
        user = get_user_model().objects.create_user(username=seed_recipes.EDITOR)
        with self.assertRaises(CommandError):
            seed()
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertFalse(Recipe.objects.exists())

    def test_bad_menu_rolls_back_recipes(self):
        row = seed_recipes.read_data("tarifler.json")[0]
        invalid = {"title": "Test", "description": "", "items": [{"meal": "lunch", "recipe": "Yok"}]}
        with patch.object(seed_recipes, "read_data", side_effect=[[row], [invalid]]):
            with self.assertRaises(CommandError):
                seed()
        self.assertFalse(Recipe.objects.exists())
        self.assertFalse(MealPlan.objects.exists())
        self.assertFalse(get_user_model().objects.filter(username=seed_recipes.EDITOR).exists())
