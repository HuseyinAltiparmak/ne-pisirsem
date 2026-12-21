from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from recipes.management.commands.seed_archive import insert, key, read_archive
from recipes.models import Category, Equipment, Ingredient, Recipe, RecipeIngredient, RecipeStep
from recommendations.engine import Kitchen
from recommendations.services import suggestions
from social.models import Favorite, Comment


class ArchiveTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_recipes", stdout=StringIO())
        call_command("seed_archive", stdout=StringIO())

    def test_full_counts_and_unique_names(self):
        self.assertEqual(Recipe.objects.count(), 2681)
        self.assertEqual(Recipe.objects.filter(is_student=True).count(), 760)
        self.assertEqual(Recipe.objects.filter(burners_required=0).count(), 798)
        self.assertEqual(Category.objects.count(), 10)
        self.assertEqual(Equipment.objects.count(), 15)
        self.assertEqual(Ingredient.objects.count(), 312)
        for model, field in ((Recipe, "title"), (Ingredient, "name")):
            names = list(model.objects.values_list(field, flat=True))
            self.assertEqual(len(names), len(set(map(key, names))))

    def test_repeat_does_not_replace_existing_data(self):
        user = get_user_model().objects.create_user("gezgin")
        initial = Recipe.objects.get(title="Menemen")
        Favorite.objects.create(recipe=initial, user=user)
        Comment.objects.create(recipe=initial, user=user, text="Listemde.")
        new = Recipe.objects.get(title="Mantı")
        new.summary = "Kendime not"
        new.save()
        models = (Recipe, RecipeIngredient, RecipeStep, Favorite, Comment, Ingredient)
        before = [m.objects.count() for m in models]
        log = StringIO()
        call_command("seed_archive", stdout=log)
        self.assertIn("Yeni tarif: 0", log.getvalue())
        self.assertEqual(before, [m.objects.count() for m in models])
        new.refresh_from_db()
        self.assertEqual(new.summary, "Kendime not")
        self.assertTrue(Favorite.objects.filter(user=user, recipe=initial).exists())
        self.assertEqual(Comment.objects.get(user=user).text, "Listemde.")

    def test_large_catalog_renders_only_first_cards(self):
        with self.assertNumQueries(3):
            page = self.client.get("/")
        self.assertContains(page, 'data-name="', count=12)
        self.assertContains(page, 'id="catalog-index"', count=1)
        self.assertEqual(len(page.context["catalog_index"]), 2681 - 12)
        self.assertContains(page, "2681 tarif")
        page = self.client.get(reverse("recipes:students"))
        self.assertEqual(page.context["catalog_count"], 760)
        self.assertTrue(all(row[6] == 1 for row in page.context["catalog_index"]))

    def test_zero_burner_recommendation(self):
        ids = frozenset(Ingredient.objects.filter(name__in=["Yoğurt", "Su", "Tuz"]).values_list("pk", flat=True))
        matches = suggestions(Kitchen(ids, frozenset(), 0, 5), "uyum")
        results = {match["recipe"].title: match for match in matches}
        self.assertEqual(results["Ayran"]["gap"], 0)
        self.assertEqual(results["Ayran"]["score"], 100)
        self.assertNotIn("Naneli salatalıklı ayran", results)

    def test_archive_detail_and_portion(self):
        recipe = Recipe.objects.get(title="İzmir köfte")
        detail = self.client.get(reverse("recipes:detail", args=[recipe.pk]))
        self.assertContains(detail, "Temsili fotoğraf")
        self.assertContains(detail, "Pişirmeye başla")
        data = self.client.get(reverse("recipes:portions", args=[recipe.pk]), {"kisi": 8}).json()
        self.assertEqual(data["amounts"][0]["text"], "800 g")
        self.assertEqual(data["total"], "736.00")

    def test_html_in_member_titles_cannot_close_index(self):
        person = get_user_model().objects.create_user("gezgin")
        Recipe.objects.create(title="Yemek </script><b>özel</b>", author=person,
                              category=Category.objects.first(), prep_minutes=5, servings=2)
        page = self.client.get("/")
        self.assertContains(page, "Yemek &lt;/script&gt;")
        self.assertNotContains(page, "Yemek </script>")


class ArchiveMergeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.rows = read_archive()[:3]

    def test_user_title_and_custom_ingredient_are_preserved(self):
        person = get_user_model().objects.create_user("deniz")
        mine = Recipe.objects.create(title="LAHMACUN", author=person,
                                     category=Category.objects.create(name="Pratik"),
                                     prep_minutes=12, servings=2)
        food = Ingredient.objects.create(name="sogan")
        self.assertEqual(insert(self.rows), 2)
        self.assertEqual(Recipe.objects.count(), 3)
        self.assertEqual(Recipe.objects.get(author=person), mine)
        self.assertFalse(Recipe.objects.filter(title="Lahmacun").exists())
        self.assertIn(food, Recipe.objects.get(title="Karnıyarık").ingredients.all())
        self.assertEqual(Ingredient.objects.filter(name="Soğan").count(), 0)

    def test_write_failure_rolls_back_every_table(self):
        with patch.object(RecipeStep.objects, "bulk_create", side_effect=RuntimeError("test")):
            with self.assertRaises(RuntimeError):
                insert(self.rows)
        for model in (get_user_model(), Recipe, Category, Ingredient, Equipment, RecipeIngredient, RecipeStep):
            self.assertEqual(model.objects.count(), 0)
