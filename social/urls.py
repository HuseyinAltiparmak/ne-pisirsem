from django.urls import path

from . import views

app_name = "social"
urlpatterns = [
    path("favori/", views.favorite, name="favorite"),
    path("yorum/", views.new_comment, name="comment"),
    path("tuyo/", views.new_tip, name="tip"),
    path("yorum/<int:entry_pk>/sil/", views.delete_comment, name="delete_comment"),
    path("tuyo/<int:entry_pk>/sil/", views.delete_tip, name="delete_tip"),
    path("tuyo/<int:entry_pk>/faydali/", views.vote, name="vote"),
]
