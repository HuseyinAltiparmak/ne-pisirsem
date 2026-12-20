"""Tariflerin herkese açık sayfaları."""
from collections import defaultdict

from django.db.models import Prefetch, prefetch_related_objects
from django.urls import reverse
from django.http import JsonResponse
from django.views.decorators.http import require_safe
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache

from social import selectors as social
from student.models import MealPlan, MealPlanItem
from student.services import summarize_plan
from .models import Recipe, RecipeIngredient
from .quantities import portion_summary
from .presentation import arrange, decorate, navigation


def catalog(request, *, student_only):
    queryset = Recipe.objects.select_related("category", "author").only(
        "title", "category__name", "author__username", "photo", "servings", "difficulty",
        "cost_per_serving", "is_student", "prep_minutes", "cook_minutes", "burners_required",
    )
    if student_only:
        queryset = queryset.filter(is_student=True)
    recipes = arrange(queryset)
    for recipe in recipes:
        decorate(recipe)
    # Büyük katalogda tüm kartlar yerine önce 12 kart ve arama verisini gönder.
    shown = recipes if len(recipes) <= 96 else recipes[:12]
    prefetch_related_objects(shown, "ingredients")
    extra = recipes[len(shown):]
    index = []
    if extra:
        lines = RecipeIngredient.objects.order_by()
        if student_only:
            lines = lines.filter(recipe__is_student=True)
        names = defaultdict(list)
        for pk, name in lines.values_list("recipe_id", "ingredient__name"):
            names[pk].append(name)
        for recipe in extra:
            index.append([
                recipe.title, recipe.category.name, recipe.total_minutes, recipe.cost_per_serving,
                recipe.burners_required, recipe.difficulty, int(recipe.is_student),
                "|".join(names[recipe.pk]), recipe.servings, recipe.get_difficulty_display(),
                recipe.cover, reverse("recipes:detail", args=[recipe.pk]),
            ])
    context = {
        "page": "students" if student_only else "home",
        "recipes": shown, "catalog_count": len(recipes), "catalog_index": index,
        "categories": navigation(recipes),
        "featured": next((r for r in recipes if r.title == "Menemen" and r.author.username == "nepisirsem_editor"), None),
    }
    return render(request, "recipes/catalog.html", context)


def home(request):
    return catalog(request, student_only=False)


def students(request):
    return catalog(request, student_only=True)


def requested_portions(request, recipe):
    raw = request.GET.get("kisi", str(recipe.servings))
    if raw.isascii() and raw.isdecimal() and len(raw) <= 5 and 1 <= int(raw) <= 32767:
        return int(raw)
    return None


@never_cache
@require_safe
def portions(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    count = requested_portions(request, recipe)
    if count is None:
        return JsonResponse({"error": "1 ile 32767 arasında tam sayı gir."}, status=400)
    return JsonResponse(portion_summary(recipe, recipe.ingredient_lines.all(), count))


@never_cache
def detail(request, pk):
    recipe = get_object_or_404(
        Recipe.objects.select_related("author", "category").prefetch_related(
            "ingredient_lines__ingredient", "steps", "equipment",
        ), pk=pk,
    )
    decorate(recipe)
    requested = requested_portions(request, recipe)
    lines = list(recipe.ingredient_lines.all())
    summary = portion_summary(recipe, lines, requested or recipe.servings)
    for line, result in zip(lines, summary["amounts"]):
        line.display_amount = result["text"]
        line.unchanged = result["unchanged"]
    related = Recipe.objects.filter(category_id=recipe.category_id).exclude(pk=pk)
    others = list(related.select_related("author", "category")[:4])
    for other in others:
        decorate(other)
    return render(request, "recipes/detail.html", {
        "recipe": recipe, "related": others, "page": "detail",
        "portion": summary, "invalid_count": requested is None, "lines": lines,
        "is_favorite": social.is_saved(recipe, request.user),
        "tips": social.recipe_tips(recipe, request.user),
        "comments": social.recipe_comments(recipe),
    })


def menus(request):
    items = MealPlanItem.objects.select_related("recipe__author", "recipe__category").prefetch_related(
        "recipe__ingredient_lines__ingredient",
    )
    plans = MealPlan.objects.order_by("pk").prefetch_related(Prefetch("items", queryset=items))
    for plan in plans:
        plan.entries = list(plan.items.all())
        plan.summary = summarize_plan(plan.entries)
        for item in plan.entries:
            decorate(item.recipe)
    return render(request, "recipes/menus.html", {"plans": plans, "page": "menus"})


@never_cache
def surprise(request):
    recipes = Recipe.objects.all()
    current = request.GET.get("haric", "")
    if current.isascii() and current.isdecimal() and len(current) <= 18:
        recipes = recipes.exclude(pk=int(current))
    pk = recipes.order_by("?").values_list("pk", flat=True).first()
    return redirect("recipes:detail", pk=pk) if pk else redirect("recipes:home")
