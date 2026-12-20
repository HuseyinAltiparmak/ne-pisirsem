"""Tarif, ölçü, ekipman ve yapılış adımlarını tek işlemde yöneten servis katmanı."""
from django.core.exceptions import PermissionDenied
from django.core.files.storage import default_storage
from django.db import transaction

from .ingredients import ingredient_key
from .models import Ingredient, Recipe, RecipeIngredient, RecipeStep


def remove_if_unused(name):
    if name and name.startswith("recipes/") and not Recipe.objects.filter(photo=name).exists():
        default_storage.delete(name)


def replace_lines(recipe, ingredients, steps):
    known = {ingredient_key(item.name): item for item in Ingredient.objects.all()}
    recipe.ingredient_lines.all().delete()
    recipe.steps.all().delete()
    rows = []
    for line in ingredients:
        name = line["name"]
        item = known.get(ingredient_key(name))
        if item is None:
            item, _ = Ingredient.objects.get_or_create(name=name)
        rows.append(RecipeIngredient(
            recipe=recipe, ingredient=item, amount=line["amount"], optional=line["optional"],
        ))
    RecipeIngredient.objects.bulk_create(rows)
    RecipeStep.objects.bulk_create([
        RecipeStep(recipe=recipe, number=n, description=line["description"])
        for n, line in enumerate(steps, start=1)
    ])


def save_recipe(*, user, form, ingredients, steps):
    """Form doğrulaması tamamlandıktan sonra çağrılır."""
    recipe = form.save(commit=False)
    if not user.is_authenticated or (recipe.pk and recipe.author_id != user.pk):
        raise PermissionDenied
    recipe.author = user
    old_name = recipe.photo.name
    upload = form.cleaned_data.get("upload")
    if upload:
        recipe.photo = upload
    elif form.cleaned_data.get("clear_photo"):
        recipe.photo = ""
    try:
        with transaction.atomic():
            recipe.save()
            form.save_m2m()
            replace_lines(recipe, ingredients, steps)
            if old_name and old_name != recipe.photo.name:
                transaction.on_commit(lambda: remove_if_unused(old_name), robust=True)
    except Exception:
        # SQLite geri alınsa da yüklenen dosya diskte kalabilir.
        if upload and recipe.photo.name != old_name:
            remove_if_unused(recipe.photo.name)
        raise
    return recipe


@transaction.atomic
def delete_recipe(*, user, recipe):
    if not user.is_authenticated or recipe.author_id != user.pk:
        raise PermissionDenied
    photo_name = recipe.photo.name
    recipe.delete()
    if photo_name:
        transaction.on_commit(lambda: remove_if_unused(photo_name), robust=True)
