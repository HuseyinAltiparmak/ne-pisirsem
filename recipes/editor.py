"""Üyenin kendi tariflerini oluşturma, düzenleme ve silme ekranları."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .forms import IngredientFormSet, RecipeForm, StepFormSet
from .models import Ingredient, Recipe
from .presentation import decorate
from .services import delete_recipe, save_recipe


@never_cache
@login_required(login_url="accounts:login")
@require_http_methods(["GET", "POST"])
def write(request, pk=None):
    editing = pk is not None
    recipe = get_object_or_404(Recipe, pk=pk, author=request.user) if editing else Recipe()
    previous = []
    instructions = []
    if editing and request.method == "GET":
        previous = [
            {"name": line.ingredient.name, "amount": line.amount, "optional": line.optional}
            for line in recipe.ingredient_lines.select_related("ingredient")
        ]
        instructions = list(recipe.steps.values("description"))

    data = request.POST if request.method == "POST" else None
    form = RecipeForm(data=data, files=request.FILES or None, instance=recipe)
    ingredients = IngredientFormSet(data, initial=previous, prefix="foods")
    steps = StepFormSet(data, initial=instructions, prefix="steps")
    if data is not None:
        if all([form.is_valid(), ingredients.is_valid(), steps.is_valid()]):
            result = save_recipe(
                user=request.user, form=form,
                ingredients=ingredients.cleaned_data, steps=steps.cleaned_data,
            )
            messages.success(request, "Tarifin güncellendi." if editing else "Tarifin paylaşıldı.")
            return redirect("recipes:detail", pk=result.pk)
    return render(request, "recipes/editor.html", {
        "page": "edit-recipe" if editing else "new-recipe",
        "editing": editing, "item": recipe, "form": form,
        "ingredients": ingredients, "steps": steps,
        "food_names": Ingredient.objects.values_list("name", flat=True),
        "failed": data is not None, "had_upload": bool(request.FILES),
    })


@never_cache
@login_required(login_url="accounts:login")
@require_http_methods(["GET", "POST"])
def remove(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk, author=request.user)
    if request.method == "POST" and request.POST.get("confirm") == "yes":
        delete_recipe(user=request.user, recipe=recipe)
        messages.success(request, "Tarifin silindi.")
        return redirect("accounts:profile")
    decorate(recipe)
    return render(request, "recipes/remove.html", {"page": "remove-recipe", "recipe": recipe})
