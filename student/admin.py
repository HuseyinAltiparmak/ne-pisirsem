from django.contrib import admin

from .models import MealPlan, MealPlanItem


class MealInline(admin.TabularInline):
    model = MealPlanItem
    extra = 2
    autocomplete_fields = ["recipe"]


@admin.register(MealPlan)
class MealPlanAdmin(admin.ModelAdmin):
    inlines = [MealInline]
    search_fields = ["title"]
