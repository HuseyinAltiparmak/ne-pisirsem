"""Yazar, oy ve favori kuralları için yazma işlemleri."""
from django.core.exceptions import PermissionDenied

from .models import Favorite, TipVote


def publish(*, form, user, recipe):
    post = form.save(commit=False)
    post.user = user
    post.recipe = recipe
    post.save()
    return post


def set_favorite(*, user, recipe, active):
    # Aynı istek tekrar gelirse hedef durum değişmez.
    if active:
        Favorite.objects.get_or_create(user=user, recipe=recipe)
    else:
        Favorite.objects.filter(user=user, recipe=recipe).delete()


def set_helpful(*, user, tip, active):
    if tip.user_id == user.pk:
        raise PermissionDenied("Kendi tüyona oy veremezsin.")
    if active:
        TipVote.objects.get_or_create(user=user, tip=tip)
    else:
        TipVote.objects.filter(user=user, tip=tip).delete()


def remove_own(*, user, post):
    if post.user_id != user.pk:
        raise PermissionDenied
    post.delete()
