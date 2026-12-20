"""Üyelik ve yalnızca oturum sahibine açık profil işlemleri."""
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from recipes.models import Recipe
from recipes.presentation import decorate
from social.selectors import saved_recipes
from .forms import LoginForm, ProfileForm, RegisterForm


def local_destination(request):
    """Sadece aynı uygulamada açılabilen dönüş adreslerini kabul et."""
    path = request.POST.get("next", request.GET.get("next", "")).strip()
    if not path.startswith("/") or path.startswith("//"):
        return ""
    if not url_has_allowed_host_and_scheme(path, allowed_hosts={request.get_host()},
                                          require_https=request.is_secure()):
        return ""
    destination = path.split("?")[0].split("#")[0]
    blocked = ("accounts:login", "accounts:register", "accounts:logout")
    if destination in {reverse(name) for name in blocked}:
        return ""
    return path


def featured_recipe(title):
    recipe = Recipe.objects.filter(title=title, author__username="nepisirsem_editor").first()
    if recipe:
        decorate(recipe)
    return recipe


class MemberLoginView(LoginView):
    authentication_form = LoginForm
    template_name = "accounts/auth.html"
    redirect_authenticated_user = True
    next_page = "accounts:profile"

    def get_redirect_url(self):
        return local_destination(self.request)

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            page="login", feature=featured_recipe("Muzlu yulaf kasesi"), **kwargs,
        )


@sensitive_post_parameters("password1", "password2")
@never_cache
@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")
    destination = local_destination(request)
    form = RegisterForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Hesabın oluşturuldu. Hoş geldin!")
        return redirect(destination or "accounts:profile")
    return render(request, "accounts/auth.html", {
        "form": form, "page": "register", "next": destination,
        "feature": featured_recipe("Domates soslu spagetti"),
    })


@never_cache
@login_required(login_url="accounts:login")
@require_safe
def profile(request):
    own = request.user.recipes.select_related("category", "author").order_by("-created_at", "-pk")
    saved = saved_recipes(request.user)
    showing_saved = request.GET.get("bolum") == "favoriler"
    if showing_saved:
        recipes = [row.recipe for row in saved]
    else:
        recipes = list(own)
    for recipe in recipes:
        decorate(recipe)
    return render(request, "accounts/profile.html", {
        "page": "profile", "recipes": recipes, "showing_saved": showing_saved,
        "own_count": own.count(), "saved_count": saved.count(),
    })


@never_cache
@login_required(login_url="accounts:login")
@require_http_methods(["GET", "POST"])
def edit_profile(request):
    # Sahip bilgisi oturumdan gelir. Formda kullanıcı kimliği alanı yoktur.
    form = ProfileForm(request.POST if request.method == "POST" else None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profilin güncellendi.")
        return redirect("accounts:profile")
    return render(request, "accounts/edit.html", {"form": form, "page": "edit"})


@require_POST
def sign_out(request):
    logout(request)
    return redirect("recipes:home")
