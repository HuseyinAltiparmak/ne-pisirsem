"""Sosyal işlemler, görünürlük ve yetki sınırları."""
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from recipes.models import Category, Recipe
from social.models import Comment, Favorite, Tip, TipVote
from social.selectors import recipe_comments, recipe_tips, saved_recipes


class SocialTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.ada = users.create_user("ada")
        cls.can = users.create_user("can")
        cls.ece = users.create_user("ece")
        category = Category.objects.create(name="Kahvaltılık")
        cls.recipe = Recipe.objects.create(title="Omlet", author=cls.ada, category=category,
                                           prep_minutes=3, cook_minutes=4, servings=1)
        cls.other = Recipe.objects.create(title="Diğer tarif", author=cls.can, category=category,
                                         prep_minutes=1, servings=2)
        cls.comment = Comment.objects.create(user=cls.can, recipe=cls.recipe, text="Pratik oldu.")
        cls.tip = Tip.objects.create(user=cls.can, recipe=cls.recipe, text="Biber ekle.")
        cls.page = reverse("recipes:detail", args=[cls.recipe.pk])
        cls.saved = reverse("accounts:profile") + "?bolum=favoriler"

    def setUp(self):
        self.client.force_login(self.ada)

    def url(self, operation, entry=None, recipe=None):
        args = [(recipe or self.recipe).pk]
        if entry is not None:
            args.append(entry.pk)
        return reverse("recipes:social:" + operation, args=args)

    def ajax(self, url, **data):
        return self.client.post(url, data, HTTP_ACCEPT="application/json")

    def endpoints(self):
        return [
            (self.url("comment"), "yorumlar"), (self.url("tip"), "tuyolar"),
            (self.url("vote", self.tip), "tuyolar"), (self.url("favorite"), "favori"),
            (self.url("delete_comment", self.comment), "yorumlar"),
            (self.url("delete_tip", self.tip), "tuyolar"),
        ]

    def test_guest_can_read_and_has_login_links_to_same_recipe(self):
        self.client.logout()
        response = self.client.get(self.page)
        self.assertContains(response, "Biber ekle.")
        self.assertContains(response, "Pratik oldu.")
        self.assertContains(response, "/giris/?next=" + self.page + "%23tuyolar")
        self.assertContains(response, "/giris/?next=" + self.page + "%23yorumlar")
        self.assertContains(response, "/giris/?next=" + self.page + "%23favori")
        self.assertNotContains(response, 'class="composer"')
        self.assertNotContains(response, 'class="remove-post"')

    def test_anonymous_writes_return_to_recipe_after_login(self):
        self.client.logout()
        for url, anchor in self.endpoints():
            response = self.client.post(url, {"text": "Misafir", "state": "add", "confirm": "yes"})
            self.assertEqual(response.status_code, 302)
            destination = urlsplit(response.url)
            self.assertEqual(destination.path, "/giris/")
            self.assertEqual(parse_qs(destination.query)["next"], [self.page + "#" + anchor])
        self.assertEqual((Comment.objects.count(), Tip.objects.count()), (1, 1))
        self.assertFalse(Favorite.objects.exists())
        self.assertFalse(TipVote.objects.exists())

    def test_expired_session_gives_login_target_for_ajax(self):
        self.client.logout()
        response = self.ajax(self.url("tip"), text="Süresi doldu")
        self.assertEqual(response.status_code, 401)
        self.assertIn("%23tuyolar", response.json()["login"])
        self.assertEqual(Tip.objects.count(), 1)

    def test_every_write_requires_post_and_csrf(self):
        checked = Client(enforce_csrf_checks=True)
        checked.force_login(self.ada)
        for url, _ in self.endpoints():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
                self.assertEqual(checked.post(url, {"state": "add", "text": "Test"}).status_code, 403)

    def test_session_and_path_determine_writer_and_recipe(self):
        for action, model, fragment in (("comment", Comment, "yorumlar"), ("tip", Tip, "tuyolar")):
            result = self.client.post(self.url(action), {
                "text": "  Deneme  ", "user": self.can.pk, "recipe": self.other.pk,
            })
            self.assertEqual(result.url, self.page + "#" + fragment)
            self.assertEqual(model.objects.get(text="Deneme").user, self.ada)
            self.assertEqual(model.objects.get(text="Deneme").recipe, self.recipe)
        self.assertContains(self.client.get(self.page), "Tarif sahibi")

    def test_empty_and_too_long_text_rejected_at_server(self):
        for action, model, limit in (("comment", Comment, 1000), ("tip", Tip, 500)):
            for bad in ("", "  \t\n ", "a" * (limit + 1)):
                response = self.ajax(self.url(action), text=bad)
                self.assertEqual(response.status_code, 400)
                self.assertTrue(response.json()["error"])
            self.assertEqual(model.objects.count(), 1)
            self.assertEqual(self.ajax(self.url(action), text="a" * limit).status_code, 200)

    def test_html_in_text_is_escaped_in_fragment_and_page(self):
        for action in ("comment", "tip"):
            response = self.ajax(self.url(action), text="<b>Yazı</b>")
            self.assertEqual(response.json()["count"], 2)
            self.assertIn("&lt;b&gt;Yazı&lt;/b&gt;", response.json()["html"])
            self.assertNotIn("<b>Yazı</b>", response.json()["html"])
        self.assertContains(self.client.get(self.page), "&lt;b&gt;Yazı&lt;/b&gt;", count=2)

    def test_no_cross_recipe_content_or_actions(self):
        other = self.client.get(reverse("recipes:detail", args=[self.other.pk]))
        self.assertNotContains(other, self.comment.text)
        self.assertNotContains(other, self.tip.text)
        self.assertEqual(self.ajax(self.url("vote", self.tip, self.other), state="add").status_code, 404)
        self.client.force_login(self.can)
        for action, entry in (("delete_comment", self.comment), ("delete_tip", self.tip)):
            self.assertEqual(self.ajax(self.url(action, entry, self.other), confirm="yes").status_code, 404)
        self.assertTrue(Tip.objects.exists())
        self.assertTrue(Comment.objects.exists())

    def test_same_vote_retried_is_one_and_removal_is_idempotent(self):
        url = self.url("vote", self.tip)
        for _ in range(2):
            response = self.ajax(url, state="add")
            self.assertIn('aria-pressed="true"', response.json()["html"])
            self.assertEqual(TipVote.objects.count(), 1)
        for _ in range(2):
            response = self.ajax(url, state="remove")
            self.assertIn('aria-pressed="false"', response.json()["html"])
            self.assertEqual(TipVote.objects.count(), 0)

    def test_voter_only_removes_own_vote(self):
        url = self.url("vote", self.tip)
        for user in (self.ada, self.ece):
            self.client.force_login(user)
            self.ajax(url, state="add")
        self.assertEqual(TipVote.objects.count(), 2)
        self.ajax(url, state="remove", user=self.ada.pk)
        self.assertEqual(TipVote.objects.get().user_id, self.ada.pk)

    def test_vote_moves_tip_to_top_and_removal_restores_order(self):
        newer = Tip.objects.create(user=self.ece, recipe=self.recipe, text="Peynir de ekle.")
        url = self.url("vote", self.tip)
        before = self.client.get(self.page)
        self.assertEqual(before.context["tips"][0].pk, newer.pk)
        self.assertNotContains(before, "Öne çıkan tüyo")
        self.ajax(url, state="add")
        voted = self.client.get(self.page)
        self.assertEqual(voted.context["tips"][0].pk, self.tip.pk)
        self.assertEqual(voted.context["tips"][0].helpful_count, 1)
        self.assertContains(voted, "Öne çıkan tüyo", count=1)
        self.ajax(url, state="remove")
        self.assertEqual(self.client.get(self.page).context["tips"][0].pk, newer.pk)

    def test_author_cannot_vote_for_own_tip(self):
        self.client.force_login(self.can)
        self.assertNotContains(self.client.get(self.page), self.url("vote", self.tip))
        self.assertEqual(self.ajax(self.url("vote", self.tip), state="add").status_code, 403)
        self.assertFalse(TipVote.objects.exists())

    def test_recipe_owner_cannot_delete_another_members_posts(self):
        for action, entry in (("delete_comment", self.comment), ("delete_tip", self.tip)):
            url = self.url(action, entry)
            self.assertNotContains(self.client.get(self.page), url)
            self.assertEqual(self.ajax(url, confirm="yes", user=self.can.pk).status_code, 404)
        self.assertTrue(Tip.objects.exists())
        self.assertTrue(Comment.objects.exists())

    def test_deletion_requires_confirmation_and_removes_votes(self):
        self.ajax(self.url("vote", self.tip), state="add")
        self.client.force_login(self.can)
        for action, entry in (("delete_comment", self.comment), ("delete_tip", self.tip)):
            url = self.url(action, entry)
            self.assertEqual(self.ajax(url).status_code, 400)
            self.assertTrue(type(entry).objects.filter(pk=entry.pk).exists())
            result = self.ajax(url, confirm="yes")
            self.assertEqual(result.json()["count"], 0)
        self.assertFalse(TipVote.objects.exists())
        self.assertFalse(Comment.objects.exists())
        self.assertFalse(Tip.objects.exists())

    def test_favorites_are_private_and_independent_of_own_recipes(self):
        url = self.url("favorite", recipe=self.other)
        for _ in range(2):
            response = self.ajax(url, state="add", user=self.can.pk)
            self.assertIn("Favorilerimde", response.json()["html"])
        self.assertEqual(Favorite.objects.count(), 1)
        self.assertEqual(Favorite.objects.get().user, self.ada)
        self.assertContains(self.client.get(self.saved), "Diğer tarif")
        self.assertNotContains(self.client.get("/profil/"), "Diğer tarif")
        self.client.force_login(self.can)
        response = self.client.get(self.saved + "&user=" + str(self.ada.pk))
        self.assertContains(response, "Henüz favori tarifin yok.")
        self.ajax(url, state="remove")
        self.assertEqual(Favorite.objects.get().user, self.ada)

    def test_profile_removal_returns_to_favorites(self):
        url = self.url("favorite")
        self.client.post(url, {"state": "add"})
        response = self.client.post(url, {"state": "remove", "source": "profile"})
        self.assertRedirects(response, self.saved)
        self.assertFalse(Favorite.objects.exists())
        self.assertTrue(Recipe.objects.filter(pk=self.recipe.pk).exists())

    def test_invalid_state_cannot_create_or_remove_rows(self):
        for url in (self.url("favorite"), self.url("vote", self.tip)):
            self.assertEqual(self.ajax(url, state="bad").status_code, 400)
        self.assertFalse(TipVote.objects.exists())
        self.assertFalse(Favorite.objects.exists())

    def test_deleting_recipe_removes_associated_social_data(self):
        self.ajax(self.url("favorite"), state="add")
        self.ajax(self.url("vote", self.tip), state="add")
        self.client.post(reverse("recipes:remove", args=[self.recipe.pk]), {"confirm": "yes"})
        for model in (Comment, Tip, TipVote, Favorite):
            self.assertFalse(model.objects.exists())
        self.assertTrue(Recipe.objects.filter(pk=self.other.pk).exists())

    def test_queries_do_not_grow_per_post(self):
        for n in range(6):
            Tip.objects.create(recipe=self.recipe, user=self.ece, text=str(n))
            Comment.objects.create(recipe=self.recipe, user=self.ece, text=str(n))
        for item in (self.recipe, self.other):
            Favorite.objects.create(user=self.ada, recipe=item)
        with self.assertNumQueries(3):
            items = [(t.user.username, t.voted, t.helpful_count) for t in recipe_tips(self.recipe, self.ada)]
            writers = [c.user.username for c in recipe_comments(self.recipe)]
            saved = [(x.recipe.author.username, x.recipe.category.name) for x in saved_recipes(self.ada)]
        self.assertEqual((len(items), len(writers), len(saved)), (7, 7, 2))
