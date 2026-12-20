from django.conf import settings
from django.db import models


class RecipeAction(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Üye")
    recipe = models.ForeignKey("recipes.Recipe", on_delete=models.CASCADE, verbose_name="Tarif")
    created_at = models.DateTimeField("Tarih", auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return f"{self.user} / {self.recipe}"


class Favorite(RecipeAction):
    class Meta(RecipeAction.Meta):
        verbose_name = "Favori"
        verbose_name_plural = "Favoriler"
        constraints = [
            models.UniqueConstraint(fields=["user", "recipe"], name="one_favorite_per_user_recipe"),
        ]


class Comment(RecipeAction):
    text = models.TextField("Yorum", max_length=1000)

    class Meta(RecipeAction.Meta):
        verbose_name = "Yorum"
        verbose_name_plural = "Yorumlar"


class Tip(RecipeAction):
    text = models.TextField("Tüyo", max_length=500)

    class Meta(RecipeAction.Meta):
        verbose_name = "Tüyo"
        verbose_name_plural = "Tüyolar"

    def __str__(self):
        return self.text[:70]


class TipVote(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Üye")
    tip = models.ForeignKey(Tip, on_delete=models.CASCADE, related_name="votes", verbose_name="Tüyo")

    class Meta:
        verbose_name = "Faydalı oyu"
        verbose_name_plural = "Faydalı oyları"
        constraints = [
            models.UniqueConstraint(fields=["user", "tip"], name="one_vote_per_user_tip"),
        ]

    def __str__(self):
        return f"{self.user} / {self.tip}"
