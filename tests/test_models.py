from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from recipes.models import Category, Equipment, Ingredient, Recipe, RecipeIngredient, RecipeStep
from social.models import Comment, Favorite, Tip, TipVote
from student.models import MealPlan, MealPlanItem


class ModelTests(TestCase):
    """Her test geçici bir veritabanında çalışır."""

    @classmethod
    def setUpTestData(cls):
        cls.author = get_user_model().objects.create_user(username="yazar")
        cls.reader = get_user_model().objects.create_user(username="okur")
        cls.recipe = Recipe.objects.create(
            title="Test tarifi", author=cls.author, category=Category.objects.create(name="Kahvaltı"),
            prep_minutes=5, cook_minutes=10, servings=2, cost_per_serving=Decimal("18.25"),
            burners_required=1, is_student=True,
        )

    def test_author_and_total_duration(self):
        self.assertEqual(self.author.recipes.get(), self.recipe)
        self.assertEqual(self.recipe.total_minutes, 15)

    def test_ingredient_measurement_and_equipment(self):
        ingredient = Ingredient.objects.create(name="Yumurta")
        line = RecipeIngredient.objects.create(recipe=self.recipe, ingredient=ingredient, amount="2 adet")
        self.recipe.equipment.add(Equipment.objects.create(name="Tava"))
        self.assertEqual(self.recipe.ingredient_lines.get().amount, "2 adet")
        self.assertFalse(line.optional)
        self.assertEqual(self.recipe.ingredients.get(), ingredient)
        self.assertEqual(self.recipe.equipment.get().name, "Tava")
        self.assertEqual(self.recipe.burners_required, 1)

    def test_steps_are_ordered(self):
        for number in [2, 1]:
            RecipeStep.objects.create(recipe=self.recipe, number=number, description=f"Adım {number}")
        self.assertEqual(list(self.recipe.steps.values_list("number", flat=True)), [1, 2])

    def test_zero_servings_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Recipe.objects.filter(pk=self.recipe.pk).update(servings=0)

    def test_zero_total_time_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Recipe.objects.filter(pk=self.recipe.pk).update(prep_minutes=0, cook_minutes=0)

    def test_negative_cost_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Recipe.objects.filter(pk=self.recipe.pk).update(cost_per_serving=Decimal("-1.00"))

    def test_favorite_is_unique_per_user(self):
        Favorite.objects.create(user=self.reader, recipe=self.recipe)
        Favorite.objects.create(user=self.author, recipe=self.recipe)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Favorite.objects.create(user=self.reader, recipe=self.recipe)

    def test_vote_is_unique_per_user(self):
        tip = Tip.objects.create(user=self.author, recipe=self.recipe, text="Test tüyosu")
        TipVote.objects.create(user=self.reader, tip=tip)
        self.assertEqual(tip.votes.count(), 1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            TipVote.objects.create(user=self.reader, tip=tip)

    def test_meal_plan_records_meal(self):
        plan = MealPlan.objects.create(title="Test menüsü")
        MealPlanItem.objects.create(plan=plan, recipe=self.recipe, meal=MealPlanItem.Meal.BREAKFAST)
        self.assertEqual(plan.items.get().get_meal_display(), "Kahvaltı")
        self.assertEqual(plan.recipes.get(), self.recipe)

    def test_recipe_deletion_keeps_user_and_removes_comment(self):
        Comment.objects.create(recipe=self.recipe, user=self.reader, text="Test yorumu")
        self.recipe.delete()
        self.assertFalse(Comment.objects.exists())
        self.assertTrue(get_user_model().objects.filter(pk=self.reader.pk).exists())
