"""Öneri kuralları ve tarif kataloğuyla bütünleşme."""
from dataclasses import replace
from decimal import Decimal
from io import StringIO
from urllib.parse import parse_qs

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from recipes.models import Category, Equipment, Ingredient, Recipe, RecipeIngredient
from recommendations.engine import Candidate, Kitchen, by_cost, by_time, compare, recommend
from recommendations.services import suggestions


class EngineTests(SimpleTestCase):
    def setUp(self):
        self.item = Candidate(1, frozenset([1, 2, 3, 4]), frozenset([1]), 1, 17, Decimal("29"))
        self.kitchen = Kitchen(self.item.required, self.item.tools, 1, 17)

    def test_exact_with_extra_foods_and_inclusive_limits(self):
        match = compare(self.item, replace(self.kitchen, foods=frozenset([1, 2, 3, 4, 9])))
        self.assertEqual(match.percent, 100)
        self.assertEqual(match.present, 4)
        self.assertEqual(match.missing, frozenset())

    def test_one_and_two_missing(self):
        for foods, missing, percent in [([1, 2, 3], {4}, 75), ([1, 2], {3, 4}, 50)]:
            match = compare(self.item, replace(self.kitchen, foods=frozenset(foods)))
            self.assertEqual(match.missing, missing)
            self.assertEqual(match.percent, percent)

    def test_no_match_without_overlap_or_three_missing(self):
        pair = replace(self.item, required=frozenset([6, 7]))
        self.assertIsNone(compare(pair, self.kitchen))
        self.assertIsNone(compare(self.item, replace(self.kitchen, foods=frozenset([3]))))
        self.assertIsNone(compare(replace(self.item, required=frozenset()), self.kitchen))

    def test_time_and_burner_and_tool_are_hard_limits(self):
        for change in ({"minutes": 16}, {"burners": 0}, {"tools": frozenset([2, 3])}):
            self.assertIsNone(compare(self.item, replace(self.kitchen, **change)))
        self.assertIsNone(compare(replace(self.item, burners=2), self.kitchen))
        self.assertIsNone(compare(replace(self.item, tools=frozenset([1, 2])), self.kitchen))
        self.assertIsNotNone(compare(self.item, replace(self.kitchen, minutes=None, burners=None)))

    def test_all_strategies_keep_exact_then_one_then_two(self):
        one = replace(self.item, pk=2, required=frozenset([1, 8]), minutes=6, cost=Decimal(1))
        two = replace(self.item, pk=3, required=frozenset([1, 8, 9]), minutes=4, cost=Decimal(0))
        for strategy in [by_cost, by_time]:
            matches = recommend([two, one, self.item], self.kitchen, strategy)
            self.assertEqual([x.recipe.pk for x in matches], [1, 2, 3])

    def test_strategy_changes_order_within_same_group(self):
        best = replace(self.item, pk=1, required=frozenset([1, 2, 3, 5]), cost=None)
        fast = replace(self.item, pk=2, required=frozenset([1, 5]), minutes=5)
        cheap = replace(self.item, pk=3, required=frozenset([1, 2, 5]), cost=Decimal("0"))
        entries = [fast, cheap, best]
        self.assertEqual([m.recipe.pk for m in recommend(entries, self.kitchen)], [1, 3, 2])
        self.assertEqual([m.recipe.pk for m in recommend(entries, self.kitchen, by_time)], [2, 1, 3])
        self.assertEqual([m.recipe.pk for m in recommend(entries, self.kitchen, by_cost)], [3, 2, 1])


class RecommendationPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_recipes", stdout=StringIO())
        cls.url = reverse("recipes:recommendations:kitchen")
        cls.foods = dict(Ingredient.objects.values_list("name", "pk"))
        cls.tools = dict(Equipment.objects.values_list("name", "pk"))

    def query(self, foods, tools=(), eyes=1, minutes=20, order="uyum"):
        return {
            "malzeme": [self.foods[name] for name in foods],
            "arac": [self.tools[name] for name in tools],
            "ocak": eyes, "sure": minutes, "sirala": order,
        }

    def lookup(self, *args, **kwargs):
        page = self.client.get(self.url, self.query(*args, **kwargs))
        self.assertEqual(page.status_code, 200)
        self.assertTrue(page.context.get("searched"))
        return {item["recipe"].title: item for item in page.context["matches"]}

    def test_guests_see_choices_and_examples_without_writing_data(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Elimdekilerle")
        self.assertContains(response, 'name="malzeme"', count=68)
        self.assertContains(response, 'name="arac"', count=11)
        self.assertEqual(len(response.context["examples"]), 3)
        self.assertContains(self.client.get("/"), 'href="/ne-piser/"')
        self.assertFalse(Recipe.objects.exclude(author__username="nepisirsem_editor").exists())

    def test_every_example_has_an_exact_match(self):
        examples = self.client.get(self.url).context["examples"]
        for example in examples:
            with self.subTest(group=example["title"]):
                page = self.client.get(self.url, parse_qs(example["query"]))
                self.assertEqual(page.context["matches"][0]["score"], 100)

    def test_breakfast_example_shows_amount_and_scores(self):
        data = self.query(["Yumurta", "Domates", "Zeytinyağı"], ["Tava"])
        response = self.client.get(self.url, data)
        matches = response.context["matches"]
        self.assertEqual([m["gap"] for m in matches], [0, 1, 1, 2, 2, 2])
        self.assertEqual(matches[0]["recipe"].title, "Tavada domatesli yumurta")
        self.assertEqual(matches[1]["recipe"].title, "Menemen")
        self.assertEqual(matches[1]["score"], 75)
        self.assertEqual(matches[1]["missing"][0].ingredient.name, "Yeşil biber")
        self.assertContains(response, "<strong>Yeşil biber</strong> · 2 adet")
        self.assertContains(response, "%75 uyum")
        self.assertContains(response, "2 eksik")

    def test_optional_salt_and_duplicate_inputs_do_not_distort_score(self):
        foods = ["Yumurta", "Domates", "Yeşil biber", "Zeytinyağı", "Yumurta"]
        result = self.lookup(foods, ["Tava", "Tava"])["Menemen"]
        self.assertEqual((result["score"], result["present"], result["total"]), (100, 4, 4))
        self.assertEqual(result["missing"], [])
        self.assertNotIn("Menemen", self.lookup(["Tuz", "Domates"], ["Tava"]))

    def test_no_appliances_and_no_stove(self):
        rows = self.lookup(["Yoğurt", "Yulaf ezmesi", "Muz", "Yumurta", "Domates"], eyes=0, minutes=8)
        self.assertEqual(rows["Muzlu yulaf kasesi"]["score"], 100)
        for item in rows.values():
            self.assertEqual(item["tools"], [])
            self.assertEqual(item["recipe"].burners_required, 0)
            self.assertLessEqual(item["recipe"].total_minutes, 8)

    def test_no_stove_still_permits_toast_machine(self):
        foods = ["Ekmek", "Kaşar peyniri", "Yumurta", "Domates"]
        rows = self.lookup(foods, ["Tost makinesi", "Tava"], eyes=0)
        self.assertIn("Kaşarlı tost", rows)
        self.assertNotIn("Tavada domatesli yumurta", rows)
        self.assertNotIn("Kaşarlı tost", self.lookup(foods, ["Tava"], eyes=0))

    def test_one_burner_excludes_two_burner_recipe(self):
        foods = ["Spagetti", "Domates", "Sarımsak", "Zeytinyağı", "Su"]
        tools = ["Tencere", "Tava", "Süzgeç"]
        title = "Domates soslu spagetti"
        self.assertNotIn(title, self.lookup(foods, tools, eyes=1))
        self.assertIn(title, self.lookup(foods, tools, eyes=2))
        self.assertNotIn(title, self.lookup(foods, tools, eyes=2, minutes=19))

    def test_oven_is_required_even_if_baking_dish_is_available(self):
        foods = ["Muz", "Tahin", "Ceviz"]
        self.assertNotIn("Fırında tahinli muz", self.lookup(foods, ["Fırın kabı"], eyes=0))
        self.assertIn("Fırında tahinli muz", self.lookup(foods, ["Fırın", "Fırın kabı"], eyes=0))

    def test_bad_requests_show_errors(self):
        for data in ({"ocak": 1}, {"malzeme": 99999}, {"malzeme": 1, "sure": -2},
                     {"malzeme": 1, "arac": "yanlış"}, {"malzeme": 1, "sirala": "xxx"},
                     {"malzeme": 1, "ocak": 12}, {"malzeme": 1, "sure": "abc"}):
            with self.subTest(data=data):
                response = self.client.get(self.url, data)
                self.assertTrue(response.context["form"].errors)
                self.assertNotContains(response, 'class="card match-card"')
        self.assertEqual(self.client.post(self.url, {}).status_code, 405)

    def test_empty_results_offer_a_way_to_change_selection(self):
        response = self.client.get(self.url, self.query(["Tuz"], eyes=0, minutes=1))
        self.assertContains(response, "Bu seçimlerle eşleşen tarif yok.")
        self.assertContains(response, 'href="#mutfak"')

    def test_member_recipe_and_new_ingredient_are_visible_immediately(self):
        author = get_user_model().objects.create_user(username="ogrenci")
        food = Ingredient.objects.create(name="Kuru üzüm")
        recipe = Recipe.objects.create(
            author=author, category=Category.objects.first(), title="Yeni <tarif>",
            prep_minutes=2, cook_minutes=0, servings=1,
        )
        RecipeIngredient.objects.create(recipe=recipe, ingredient=food, amount="1 avuç")
        for logged_in in (False, True):
            if logged_in:
                self.client.force_login(author)
            response = self.client.get(self.url, {"malzeme": food.pk, "ocak": 0, "sirala": "maliyet"})
            result = response.context["matches"][0]
            self.assertEqual(result["recipe"], recipe)
            self.assertEqual(result["score"], 100)
            self.assertContains(response, "Kuru üzüm")
            self.assertContains(response, "Yeni &lt;tarif&gt;")
            self.assertNotContains(response, "Yeni <tarif>")
        recipe.delete()
        self.assertNotContains(self.client.get(self.url), "Kuru üzüm")

    def test_suggestion_query_count_is_constant_for_full_catalog(self):
        kitchen = Kitchen(frozenset(self.foods.values()), frozenset(self.tools.values()))
        with self.assertNumQueries(4):
            results = suggestions(kitchen, "uyum")
        self.assertEqual(len(results), 56)
        self.assertTrue(all(r["score"] == 100 for r in results))
