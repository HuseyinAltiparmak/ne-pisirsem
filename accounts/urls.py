from django.urls import path
from . import views

app_name = "accounts"
urlpatterns = [
    path("giris/", views.MemberLoginView.as_view(), name="login"),
    path("kayit/", views.register, name="register"),
    path("cikis/", views.sign_out, name="logout"),
    path("profil/", views.profile, name="profile"),
    path("profil/duzenle/", views.edit_profile, name="edit"),
]
