from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from recipes.models import Recipe
from recipes.presentation import decorate


class GuestPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_recipes", stdout=StringIO())

    def test_home_catalog(self):
        response = self.client.get("/")
        self.assertContains(response, "Bugün ne")
        self.assertContains(response, 'data-name="', count=56)
        self.assertContains(response, "Fotoğraf kaynakları")

    def test_sample_photos_are_local_and_distinct(self):
        seen = set()
        for recipe in Recipe.objects.all():
            decorate(recipe)
            self.assertTrue(recipe.cover.startswith("/static/images/tarifler/"))
            photo = Path(settings.BASE_DIR) / recipe.cover.lstrip("/")
            self.assertTrue(photo.is_file())
            self.assertGreater(photo.stat().st_size, 2000)
            seen.add(photo.name)
        self.assertEqual(len(seen), 56)

    def test_detail(self):
        recipe = Recipe.objects.get(title="Menemen")
        response = self.client.get(reverse("recipes:detail", args=[recipe.pk]))
        for value in ("Menemen", "Yumurta", "3 adet", "Tava", "1 göz ocak", "17 dk", "İsteğe bağlı"):
            self.assertContains(response, value)
        self.assertContains(response, recipe.steps.first().description)

    def test_student_cards(self):
        page = self.client.get("/ogrenci-isi/")
        self.assertContains(page, 'data-name="', count=31)
        self.assertNotContains(page, 'data-student="0"')

    def test_meal_pairs(self):
        response = self.client.get("/menuler/")
        self.assertContains(response, 'class="plan"', count=6)
        self.assertContains(response, "Ocaksız nohut menüsü")

    def test_surprise_never_returns_current_recipe(self):
        current = Recipe.objects.first()
        response = self.client.get("/surpriz/", {"haric": current.pk})
        self.assertEqual(response.status_code, 302)
        self.assertNotEqual(response.url, reverse("recipes:detail", args=[current.pk]))
        self.assertEqual(self.client.get(response.url).status_code, 200)

    def test_missing_recipe(self):
        self.assertEqual(self.client.get("/tarif/999999/").status_code, 404)
