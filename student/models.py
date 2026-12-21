from django.db import models


class MealPlan(models.Model):
    title = models.CharField("Menü adı", max_length=150, unique=True)
    description = models.TextField("Ortak alışveriş önerisi", blank=True)
    recipes = models.ManyToManyField(
        "recipes.Recipe", through="MealPlanItem", related_name="meal_plans", verbose_name="Tarifler",
    )

    class Meta:
        verbose_name = "Ekonomik menü"
        verbose_name_plural = "Ekonomik menüler"

    def __str__(self):
        return self.title


class MealPlanItem(models.Model):
    class Meal(models.TextChoices):
        BREAKFAST = "breakfast", "Kahvaltı"
        LUNCH = "lunch", "Öğle yemeği"
        DINNER = "dinner", "Akşam yemeği"
        SNACK = "snack", "Atıştırmalık"

    plan = models.ForeignKey(MealPlan, on_delete=models.CASCADE, related_name="items", verbose_name="Menü")
    recipe = models.ForeignKey("recipes.Recipe", on_delete=models.CASCADE, verbose_name="Tarif")
    meal = models.CharField("Öğün", max_length=16, choices=Meal.choices)

    class Meta:
        ordering = ["pk"]
        verbose_name = "Menü öğünü"
        verbose_name_plural = "Menü öğünleri"
        constraints = [
            models.UniqueConstraint(fields=["plan", "meal", "recipe"], name="unique_recipe_per_meal"),
        ]

    def __str__(self):
        return f"{self.get_meal_display()} / {self.recipe}"
