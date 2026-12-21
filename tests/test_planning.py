from decimal import Decimal
from fractions import Fraction
from io import StringIO

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from recipes.models import Recipe, RecipeIngredient
from recipes.quantities import aggregate_amounts, parse_amount, scaled_amount
from student.models import MealPlan
from student.services import summarize_plan


class MeasureTests(SimpleTestCase):
    def test_fractions_and_turkish_spelling(self):
        for text in ("1/2 su bardağı", "½ su bardağı", "0,5 SU BARDAĞI", "yarım su bardağı"):
            with self.subTest(text=text):
                self.assertEqual(scaled_amount(text, Fraction(3)), ("1,5 su bardağı", False))
        self.assertEqual(scaled_amount("1 1/2 adet", Fraction(2)), ("3 adet", False))
        self.assertEqual(scaled_amount("1½ adet", Fraction(2)), ("3 adet", False))

    def test_exact_thirds(self):
        self.assertEqual(scaled_amount("2 adet", Fraction(2, 3)), ("1 1/3 adet", False))
        self.assertEqual(aggregate_amounts(["1/3 su bardağı", "2/3 su bardağı"]), "1 su bardağı")

    def test_preserves_ambiguous_text(self):
        for value in ("1/0", "biraz", "2-3 adet", "1 büyük (rendelenmiş)", "0 g", "damak tadına göre"):
            with self.subTest(value=value):
                self.assertEqual(scaled_amount(value, Fraction(2)), (value, True))
                self.assertEqual(scaled_amount(value, Fraction(1)), (value, False))

    def test_compatible_units(self):
        self.assertEqual(aggregate_amounts(["0,5 kg", "50 gr", "150g"]), "700 g")
        self.assertEqual(aggregate_amounts(["¼ litre", "50 ml"]), "300 ml")

    def test_different_units_stay_separate(self):
        self.assertEqual(aggregate_amounts(["2 dilim", "30 g", "bir tutam"]), "2 dilim + 30 g + bir tutam")


class PlanningTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_recipes", stdout=StringIO())
        cls.recipe = Recipe.objects.get(title="Menemen")
        cls.url = reverse("recipes:portions", args=[cls.recipe.pk])
        cls.detail = reverse("recipes:detail", args=[cls.recipe.pk])
        cls.menus = reverse("recipes:menus")

    def test_sample_measurements(self):
        for amount in RecipeIngredient.objects.values_list("amount", flat=True).order_by().distinct():
            with self.subTest(amount=amount):
                self.assertIsNotNone(parse_amount(amount))

    def test_guest_changes_count_without_changing_recipe(self):
        data = self.client.get(self.url, {"kisi": 4}).json()
        self.assertEqual(data["count"], 4)
        self.assertEqual(data["total"], "116.00")
        self.assertEqual(data["amounts"][0]["text"], "6 adet")
        self.assertEqual(data["amounts"][1]["text"], "4 adet")
        self.assertFalse(data["has_unscaled"])
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.servings, 2)
        self.assertEqual(self.recipe.ingredient_lines.first().amount, "3 adet")
        self.assertEqual(self.client.get(self.url).json()["total"], "58.00")

    def test_invalid_count(self):
        for value in ("", "-1", "0", "3.5", "32768", "9"*60, "a"):
            with self.subTest(value=value):
                self.assertEqual(self.client.get(self.url, {"kisi": value}).status_code, 400)
        self.assertEqual(self.client.get(self.url, {"kisi": 32767}).status_code, 200)

    def test_read_only_and_unknown_recipe(self):
        self.assertEqual(self.client.post(self.url, {"kisi": 3}).status_code, 405)
        self.assertEqual(self.client.get(reverse("recipes:portions", args=[999999])).status_code, 404)

    def test_unknown_free_and_fractional_price(self):
        for cost, expected in ((None, None), (Decimal("0"), "0.00"), (Decimal("9.99"), "29.97")):
            Recipe.objects.filter(pk=self.recipe.pk).update(cost_per_serving=cost)
            self.assertEqual(self.client.get(self.url, {"kisi": 3}).json()["total"], expected)

    def test_free_text_is_marked_and_escaped(self):
        line = self.recipe.ingredient_lines.first()
        line.amount = "biraz <tuz>"
        line.save()
        data = self.client.get(self.url, {"kisi": 5}).json()
        self.assertTrue(data["has_unscaled"])
        self.assertTrue(data["amounts"][0]["unchanged"])
        page = self.client.get(self.detail, {"kisi": 5})
        self.assertContains(page, "biraz &lt;tuz&gt;")
        self.assertNotContains(page, "biraz <tuz>")

    def test_detail_server_rendering_and_timer(self):
        page = self.client.get(self.detail, {"kisi": 4})
        self.assertContains(page, "116 ₺")
        self.assertContains(page, "6 adet")
        for element in ("cook-open", "cooking", "timer-toggle", "timer-mini", "portion-form"):
            self.assertContains(page, f'id="{element}"', count=1)
        fallback = self.client.get(self.detail, {"kisi": "geçersiz"})
        self.assertTrue(fallback.context["invalid_count"])
        self.assertEqual(fallback.context["portion"]["count"], self.recipe.servings)

    def test_menu_totals_and_query_count(self):
        with self.assertNumQueries(4):
            response = self.client.get(self.menus)
        plans = list(response.context["plans"])
        self.assertEqual([p.summary["total"] for p in plans], [53, 56, 51, 83, 70, 41])
        self.assertEqual(plans[0].summary["portions"], 2)
        self.assertEqual(plans[0].summary["minutes"], 13)
        self.assertContains(response, "Kalanları kopyala", count=6)

    def test_shared_ingredients_and_optional_extras(self):
        rows = self.client.get(self.menus).context["plans"][0].summary["rows"]
        essential = {r["name"]: r["amount"] for r in rows if not r["optional"]}
        self.assertEqual(essential, {
            "Haşlanmış nohut": "1,5 su bardağı", "Yoğurt": "6 yemek kaşığı",
            "Salatalık": "1,5 adet", "Lavaş": "1 adet",
        })
        self.assertEqual(sum(r["optional"] for r in rows), 3)

    def test_incomplete_cost_is_not_a_false_total(self):
        recipe = MealPlan.objects.first().items.first().recipe
        Recipe.objects.filter(pk=recipe.pk).update(cost_per_serving=None)
        summary = self.client.get(self.menus).context["plans"][0].summary
        self.assertIsNone(summary["total"])
        self.assertTrue(summary["rows"])
        self.assertIsNone(summarize_plan([])["total"])

    def test_budget_available_to_guests(self):
        for name in ("home", "students"):
            page = self.client.get(reverse("recipes:" + name))
            self.assertContains(page, 'id="budget"', count=1)
            self.assertContains(page, 'data-budget="20"')
            self.assertContains(page, "Porsiyon başına en fazla")
