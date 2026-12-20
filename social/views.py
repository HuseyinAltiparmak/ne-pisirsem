"""Form gönderimlerini işler. JavaScript açıkken yalnızca değişen bölümü döndürür."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from recipes.models import Recipe
from . import selectors, services
from .forms import CommentForm, TipForm
from .models import Comment, Tip


def json_requested(request):
    return request.headers.get("Accept") == "application/json"


def detail_url(pk, section):
    return reverse("recipes:detail", args=[pk]) + "#" + section


def member_action(section):
    """Yazma işlemleri POST gerektirir. Oturum yoksa kullanıcı tarif sayfasına dönebilmelidir."""
    def decorate(view):
        @never_cache
        @require_POST
        @wraps(view)
        def handle(request, pk, **kwargs):
            if not request.user.is_authenticated:
                login = redirect_to_login(detail_url(pk, section), login_url="accounts:login")
                if json_requested(request):
                    return JsonResponse({"login": login.url}, status=401)
                return login
            recipe = get_object_or_404(Recipe, pk=pk)
            return view(request, recipe, **kwargs)
        return handle
    return decorate


def invalid(request, recipe, section, message):
    if json_requested(request):
        return JsonResponse({"error": message}, status=400)
    messages.error(request, message)
    return redirect(detail_url(recipe.pk, section))


def respond(request, recipe, section, message):
    if not json_requested(request):
        messages.success(request, message)
        return redirect(detail_url(recipe.pk, section))

    context = {"recipe": recipe}
    if section == "favori":
        context["is_favorite"] = selectors.is_saved(recipe, request.user)
        template = "social/favorite.html"
    elif section == "tuyolar":
        context["entries"] = selectors.recipe_tips(recipe, request.user)
        template = "social/tip_list.html"
    else:
        context["entries"] = selectors.recipe_comments(recipe)
        template = "social/comment_list.html"
    html = render_to_string(template, context, request=request)
    return JsonResponse({"html": html, "message": message, "count": len(context.get("entries", ()))})


@member_action("favori")
def favorite(request, recipe):
    operation = request.POST.get("state")
    if operation not in ("add", "remove"):
        return invalid(request, recipe, "favori", "Favori işlemi geçersiz.")
    active = operation == "add"
    services.set_favorite(user=request.user, recipe=recipe, active=active)
    message = "Tarif favorilerine eklendi." if active else "Tarif favorilerinden çıkarıldı."
    if request.POST.get("source") == "profile":
        messages.success(request, message)
        return redirect(reverse("accounts:profile") + "?bolum=favoriler")
    return respond(request, recipe, "favori", message)


def submit_post(request, recipe, form_type, section, message):
    form = form_type(request.POST)
    if not form.is_valid():
        return invalid(request, recipe, section, form.errors["text"][0])
    services.publish(form=form, user=request.user, recipe=recipe)
    return respond(request, recipe, section, message)


@member_action("yorumlar")
def new_comment(request, recipe):
    return submit_post(request, recipe, CommentForm, "yorumlar", "Yorumun paylaşıldı.")


@member_action("tuyolar")
def new_tip(request, recipe):
    return submit_post(request, recipe, TipForm, "tuyolar", "Tüyon paylaşıldı.")


@member_action("tuyolar")
def vote(request, recipe, entry_pk):
    tip = get_object_or_404(Tip, pk=entry_pk, recipe=recipe)
    operation = request.POST.get("state")
    if operation not in ("add", "remove"):
        return invalid(request, recipe, "tuyolar", "Oy işlemi geçersiz.")
    active = operation == "add"
    services.set_helpful(user=request.user, tip=tip, active=active)
    return respond(request, recipe, "tuyolar", "Oyun kaydedildi." if active else "Oyun geri alındı.")


def delete_post(request, recipe, entry_pk, model, section, message):
    post = get_object_or_404(model, pk=entry_pk, recipe=recipe, user=request.user)
    if request.POST.get("confirm") != "yes":
        return invalid(request, recipe, section, "Silme işlemi onaylanmadı.")
    services.remove_own(user=request.user, post=post)
    return respond(request, recipe, section, message)


@member_action("yorumlar")
def delete_comment(request, recipe, entry_pk):
    return delete_post(request, recipe, entry_pk, Comment, "yorumlar", "Yorumun silindi.")


@member_action("tuyolar")
def delete_tip(request, recipe, entry_pk):
    return delete_post(request, recipe, entry_pk, Tip, "tuyolar", "Tüyon silindi.")
