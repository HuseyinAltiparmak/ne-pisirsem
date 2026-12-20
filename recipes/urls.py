from django.urls import include, path

from . import editor, views

app_name = "recipes"
urlpatterns = [
    path("", views.home, name="home"),
    path("tarif/yeni/", editor.write, name="create"),
    path("tarif/<int:pk>/duzenle/", editor.write, name="edit"),
    path("tarif/<int:pk>/sil/", editor.remove, name="remove"),
    path("tarif/<int:pk>/", views.detail, name="detail"),
    path("tarif/<int:pk>/olcu/", views.portions, name="portions"),
    path("tarif/<int:pk>/", include("social.urls")),
    path("ne-piser/", include("recommendations.urls")),
    path("ogrenci-isi/", views.students, name="students"),
    path("menuler/", views.menus, name="menus"),
    path("surpriz/", views.surprise, name="surprise"),
]
