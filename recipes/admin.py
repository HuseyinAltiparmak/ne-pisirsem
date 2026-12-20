from django.contrib import admin

from .models import Category, Equipment, Ingredient, Recipe, RecipeIngredient, RecipeStep


@admin.register(Category, Ingredient, Equipment)
class NamedItemAdmin(admin.ModelAdmin):
    search_fields = ["name"]


class IngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1
    autocomplete_fields = ["ingredient"]


class StepInline(admin.TabularInline):
    model = RecipeStep
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "author", "duration", "difficulty", "is_student"]
    list_filter = ["is_student", "difficulty", "category"]
    search_fields = ["title", "author__username"]
    list_select_related = ["author", "category"]
    filter_horizontal = ["equipment"]
    inlines = [IngredientInline, StepInline]

    @admin.display(description="Süre (dk)")
    def duration(self, recipe):
        return recipe.total_minutes
