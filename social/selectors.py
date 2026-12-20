"""Okuma sorguları. Tarife ve oturuma göre gerekli sosyal bilgileri getirir."""
from django.db.models import BooleanField, Count, Exists, OuterRef, Value

from .models import Comment, Favorite, Tip, TipVote


def is_saved(recipe, user):
    return user.is_authenticated and Favorite.objects.filter(user=user, recipe=recipe).exists()


def saved_recipes(user):
    return Favorite.objects.filter(user=user).select_related(
        "recipe__author", "recipe__category",
    ).order_by("-created_at", "-pk")


def recipe_comments(recipe):
    return Comment.objects.filter(recipe=recipe).select_related("user").order_by("-created_at", "-pk")


def recipe_tips(recipe, user):
    voted = Value(False, output_field=BooleanField())
    if user.is_authenticated:
        voted = Exists(TipVote.objects.filter(tip_id=OuterRef("pk"), user=user))
    return Tip.objects.filter(recipe=recipe).select_related("user").annotate(
        helpful_count=Count("votes"), voted=voted,
    ).order_by("-helpful_count", "-created_at", "-pk")
