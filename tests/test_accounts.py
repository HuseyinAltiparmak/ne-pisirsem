"""Hesap testlerinin verileri yalnızca Django'nun geçici test veritabanında yaşar."""
from django.contrib.auth import SESSION_KEY, get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from recipes.models import Category, Recipe


class AccountTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = "Taze-Limonlu!93"
        cls.ada = get_user_model().objects.create_user("ada", password=cls.password)
        cls.can = get_user_model().objects.create_user("can", password=cls.password)
        cat = Category.objects.create(name="Deneme")
        for user, name in ((cls.ada, "Adanın tarifi"), (cls.can, "Canın tarifi")):
            Recipe.objects.create(title=name, author=user, category=cat, prep_minutes=5, servings=1)

    def register(self, username="yeni", **params):
        data = {"username": username, "password1": self.password, "password2": self.password}
        return self.client.post(reverse("accounts:register"), {**data, **params})

    def test_guest_can_browse(self):
        for url in ("/", "/menuler/", "/ogrenci-isi/", f"/tarif/{self.ada.recipes.get().pk}/"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_guest_needs_login_for_profile(self):
        for url in ("/profil/", "/profil/duzenle/"):
            self.assertRedirects(self.client.get(url), "/giris/?next=" + url)

    def test_registration_logs_in_without_privileges(self):
        response = self.register(is_staff="1", is_superuser="1")
        self.assertRedirects(response, "/profil/")
        user = get_user_model().objects.get(username="yeni")
        self.assertEqual(self.client.session[SESSION_KEY], str(user.pk))
        self.assertTrue(user.check_password(self.password))
        self.assertFalse(user.is_superuser or user.is_staff)
        self.assertContains(self.client.get("/profil/"), "0 tarif")

    def test_duplicate_username_is_rejected(self):
        response = self.register("Ada")
        self.assertIn("username", response.context["form"].errors)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_mismatched_or_short_password_is_rejected(self):
        for first, second in [(self.password, "farklı"), ("kısa", "kısa")]:
            response = self.register(password1=first, password2=second)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["form"].errors)
            self.assertFalse(get_user_model().objects.filter(username="yeni").exists())

    def test_bad_login_stays_anonymous(self):
        response = self.client.post("/giris/", {"username": "ada", "password": "yanlış"})
        self.assertContains(response, "Kullanıcı adı veya şifre hatalı")
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_login_and_return(self):
        response = self.client.post("/giris/", {
            "username": "ada", "password": self.password, "next": "/profil/duzenle/",
        })
        self.assertRedirects(response, "/profil/duzenle/")

    def test_no_external_redirect_on_registration_or_login(self):
        self.assertRedirects(self.register(next="https://example.org/"), "/profil/")
        self.client.logout()
        response = self.client.post("/giris/", {
            "username": "ada", "password": self.password, "next": "//example.org/",
        })
        self.assertRedirects(response, "/profil/")

    def test_profile_lists_own_recipes_only(self):
        self.client.force_login(self.ada)
        response = self.client.get("/profil/", {"user_id": self.can.pk})
        self.assertContains(response, "Adanın tarifi")
        self.assertNotContains(response, "Canın tarifi")
        self.assertContains(response, "1 tarif")
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_edit_only_signed_in_user(self):
        self.client.force_login(self.ada)
        response = self.client.post("/profil/duzenle/", {
            "id": self.can.pk, "username": "başkası", "is_staff": "1",
            "first_name": "Çağla", "last_name": "Yıldız", "email": "cagla@example.com",
        })
        self.assertRedirects(response, "/profil/")
        self.ada.refresh_from_db()
        self.can.refresh_from_db()
        self.assertEqual(self.ada.get_full_name(), "Çağla Yıldız")
        self.assertEqual(self.ada.email, "cagla@example.com")
        self.assertEqual(self.ada.username, "ada")
        self.assertFalse(self.ada.is_staff)
        self.assertEqual(self.can.first_name, "")

    def test_malformed_email_is_not_saved(self):
        self.client.force_login(self.ada)
        response = self.client.post("/profil/duzenle/", {"first_name": "A", "email": "geçersiz"})
        self.assertIn("email", response.context["form"].errors)
        self.ada.refresh_from_db()
        self.assertEqual(self.ada.first_name, "")

    def test_logout_requires_post_and_ends_session(self):
        self.client.force_login(self.ada)
        self.assertEqual(self.client.get("/cikis/").status_code, 405)
        self.assertIn(SESSION_KEY, self.client.session)
        self.assertRedirects(self.client.post("/cikis/"), "/")
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(self.client.get("/profil/").status_code, 302)

    def test_csrf_checks_on_forms(self):
        checked = Client(enforce_csrf_checks=True)
        for url in ("/giris/", "/kayit/"):
            self.assertEqual(checked.post(url).status_code, 403)
        checked.force_login(self.ada)
        for url in ("/profil/duzenle/", "/cikis/"):
            self.assertEqual(checked.post(url).status_code, 403)
