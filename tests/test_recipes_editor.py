"""Üye ve misafir tarif işlemleri. Gerçek proje verisi ve yüklemeleri kullanılmaz."""
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from PIL import Image

from recipes.models import Category, Equipment, Ingredient, Recipe, RecipeStep
from social.models import Favorite


class RecipeEditorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_user(username="mutfak")
        cls.other = get_user_model().objects.create_user(username="diger")
        cls.category = Category.objects.create(name="Kahvaltılık")
        cls.tool = Equipment.objects.create(name="Tava")
        cls.ingredient = Ingredient.objects.create(name="Yoğurt")
        cls.new = reverse("recipes:create")

    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.enterContext(self.settings(MEDIA_ROOT=self.folder.name))
        self.client.force_login(self.owner)

    def data(self, **changes):
        return {
            "title": "Yoğurtlu yulaf", "summary": "Çok kolay bir kahvaltı.",
            "category": self.category.pk, "prep_minutes": "4", "cook_minutes": "0",
            "servings": "1", "difficulty": "easy", "burners_required": "0",
            "cost_per_serving": "12,50", "is_student": "on", "equipment": [self.tool.pk],
            "foods-TOTAL_FORMS": "2", "foods-INITIAL_FORMS": "0",
            "foods-0-name": "yogurt", "foods-0-amount": "1 kâse",
            "foods-1-name": "Yulaf", "foods-1-amount": "2 kaşık", "foods-1-optional": "on",
            "steps-TOTAL_FORMS": "2", "steps-INITIAL_FORMS": "0",
            "steps-0-description": "Yoğurdu çırp.", "steps-1-description": "Yulafı ekle.",
            **changes,
        }

    def photo(self):
        path = settings.BASE_DIR / "static/images/tarifler/menemen.jpg"
        return SimpleUploadedFile("deneme.jpg", path.read_bytes(), "image/jpeg")

    def publish(self, **changes):
        response = self.client.post(self.new, self.data(**changes))
        self.assertEqual(response.status_code, 302)
        item = Recipe.objects.get(author=self.owner)
        self.assertRedirects(response, reverse("recipes:detail", args=[item.pk]))
        return item

    def test_guest_can_read_but_must_login_to_write(self):
        item = self.publish()
        self.client.logout()
        detail = self.client.get(reverse("recipes:detail", args=[item.pk]))
        self.assertContains(detail, item.title)
        self.assertNotContains(detail, reverse("recipes:edit", args=[item.pk]))
        for url in (self.new, reverse("recipes:edit", args=[item.pk]),
                    reverse("recipes:remove", args=[item.pk])):
            for method in (self.client.get, self.client.post):
                self.assertRedirects(method(url), f"/giris/?next={url}")
        self.assertEqual(Recipe.objects.count(), 1)

    def test_author_comes_from_session_and_rows_keep_order(self):
        item = self.publish(author=self.other.pk, author_id=self.other.pk)
        self.assertEqual(item.author, self.owner)
        self.assertEqual(item.cost_per_serving, Decimal("12.50"))
        self.assertEqual(item.equipment.get(), self.tool)
        self.assertEqual(item.ingredient_lines.first().ingredient, self.ingredient)
        self.assertTrue(item.ingredient_lines.last().optional)
        self.assertEqual(Ingredient.objects.count(), 2)
        self.assertEqual(list(item.steps.values_list("number", "description")),
                         [(1, "Yoğurdu çırp."), (2, "Yulafı ekle.")])

    def test_profile_home_and_student_visibility(self):
        item = self.publish()
        for url in ["/", "/profil/", "/ogrenci-isi/"]:
            self.assertContains(self.client.get(url), item.title)
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get("/profil/"), item.title)
        self.assertContains(self.client.get("/"), item.title)

    def test_only_owner_can_edit_and_delete(self):
        item = self.publish()
        self.client.force_login(self.other)
        for route in ("edit", "remove"):
            url = reverse("recipes:" + route, args=[item.pk])
            self.assertEqual(self.client.get(url).status_code, 404)
            data = self.data(title="Değiştir", confirm="yes")
            self.assertEqual(self.client.post(url, data).status_code, 404)
        self.assertEqual(Recipe.objects.get().title, "Yoğurtlu yulaf")

    def test_update_replaces_lines_without_losing_recipe_or_links(self):
        item = self.publish()
        saved = Favorite.objects.create(recipe=item, user=self.other)
        edit = reverse("recipes:edit", args=[item.pk])
        self.assertContains(self.client.get(edit), "Yoğurdu çırp.")
        data = self.data(title="Kahvaltı", equipment=[], is_student="", cost_per_serving="",
                         **{"foods-TOTAL_FORMS": "1", "steps-TOTAL_FORMS": "1",
                            "steps-0-description": "Karıştır.", "foods-0-amount": "2 kâse"})
        self.assertEqual(self.client.post(edit, data).status_code, 302)
        item.refresh_from_db()
        self.assertEqual(saved.recipe_id, item.pk)
        self.assertTrue(Favorite.objects.filter(pk=saved.pk).exists())
        self.assertEqual(item.title, "Kahvaltı")
        self.assertIsNone(item.cost_per_serving)
        self.assertFalse(item.equipment.exists())
        self.assertEqual(item.ingredient_lines.get().amount, "2 kâse")
        self.assertEqual(item.steps.get().description, "Karıştır.")
        self.assertNotContains(self.client.get("/ogrenci-isi/"), "Kahvaltı</h3>")

    def test_validation_rejects_missing_or_invalid_recipe_data(self):
        for changes in (
            {"title": ""}, {"prep_minutes": 0, "cook_minutes": 0},
            {"servings": 0}, {"cost_per_serving": "-3"}, {"burners_required": -1},
            {"equipment": [999]}, {"category": 999}, {"foods-TOTAL_FORMS": "0"},
            {"steps-TOTAL_FORMS": "0"}, {"steps-TOTAL_FORMS": "61"},
            {"foods-0-optional": "on"}, {"foods-1-name": "YOĞURT"},
            {"foods-1-amount": ""}, {"steps-1-description": "  "},
        ):
            with self.subTest(changes=changes):
                response = self.client.post(self.new, self.data(**changes))
                self.assertContains(response, "Tarif kaydedilmedi.")
                self.assertFalse(Recipe.objects.exists())
                self.assertEqual(Ingredient.objects.count(), 1)

    def test_bad_update_preserves_previous_contents(self):
        item = self.publish()
        response = self.client.post(reverse("recipes:edit", args=[item.pk]),
                                    self.data(title="Hatalı", **{"steps-0-description": ""}))
        self.assertContains(response, "Tarif kaydedilmedi.")
        item.refresh_from_db()
        self.assertEqual(item.title, "Yoğurtlu yulaf")
        self.assertEqual(item.steps.count(), 2)

    def test_photo_kept_replaced_then_cleared(self):
        item = self.publish(upload=self.photo())
        filename = Path(item.photo.path)
        with Image.open(filename) as photo:
            self.assertEqual(photo.format, "JPEG")
            self.assertLessEqual(max(photo.size), 1600)
        self.assertNotEqual(filename.name, "deneme.jpg")
        url = reverse("recipes:edit", args=[item.pk])
        self.client.post(url, self.data())
        item.refresh_from_db()
        self.assertEqual(filename, Path(item.photo.path))
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(url, self.data(upload=self.photo()))
        item.refresh_from_db()
        self.assertFalse(filename.exists())
        new = Path(item.photo.path)
        self.assertTrue(new.exists())
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(url, self.data(clear_photo="on"))
        item.refresh_from_db()
        self.assertFalse(new.exists())
        self.assertFalse(item.photo)

    def test_bad_image_not_stored(self):
        file = SimpleUploadedFile("deneme.jpg", b"invalid", "image/jpeg")
        response = self.client.post(self.new, self.data(upload=file))
        self.assertContains(response, "Dosya okunamadı")
        self.assertFalse(Recipe.objects.exists())

    def test_create_and_delete_have_csrf_protection(self):
        item = self.publish()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        for url in (self.new, reverse("recipes:remove", args=[item.pk])):
            self.assertEqual(client.post(url, self.data(confirm="yes")).status_code, 403)
        self.assertEqual(Recipe.objects.count(), 1)

    def test_delete_requires_confirmation_and_cleans_up_associations(self):
        item = self.publish(upload=self.photo())
        photo = Path(item.photo.path)
        Favorite.objects.create(user=self.other, recipe=item)
        url = reverse("recipes:remove", args=[item.pk])
        self.assertContains(self.client.get(url), "Evet, sil")
        self.client.post(url, {})
        self.assertTrue(Recipe.objects.exists())
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(url, {"confirm": "yes"})
        self.assertRedirects(response, reverse("accounts:profile"))
        self.assertFalse(Recipe.objects.exists())
        self.assertFalse(RecipeStep.objects.exists())
        self.assertFalse(Favorite.objects.exists())
        self.assertFalse(photo.exists())
        self.assertTrue(Ingredient.objects.filter(pk=self.ingredient.pk).exists())

    def test_failure_rolls_back_db_and_new_photo(self):
        with patch("recipes.services.RecipeStep.objects.bulk_create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.client.post(self.new, self.data(upload=self.photo()))
        self.assertFalse(Recipe.objects.exists())
        self.assertEqual(Ingredient.objects.count(), 1)
        self.assertFalse(list(Path(self.folder.name).rglob("*.jpg")))

    def test_same_name_as_sample_does_not_copy_sample_photo(self):
        item = self.publish(title="Menemen")
        page = self.client.get(reverse("recipes:detail", args=[item.pk]))
        self.assertContains(page, "images/kapak.svg")
        self.assertNotContains(page, "tarifler/menemen.jpg")

    def test_escapes_user_text(self):
        item = self.publish(title="<b>Tarif</b>", **{"steps-0-description": "<b>Karıştır</b>"})
        page = self.client.get(reverse("recipes:detail", args=[item.pk]))
        self.assertContains(page, "&lt;b&gt;Tarif&lt;/b&gt;")
        self.assertNotContains(page, "<b>Karıştır</b>")
