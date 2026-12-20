"""Hesap formları. Parola kuralları Django'nun mevcut ayarlarından gelir."""
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError


class LoginForm(AuthenticationForm):
    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Kullanıcı adı veya şifre hatalı. Büyük ve küçük harfleri kontrol et.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Kullanıcı adı"
        self.fields["password"].label = "Şifre"
        self.fields["username"].widget.attrs.update({
            "autocomplete": "username", "autocapitalize": "none", "spellcheck": "false",
        })


class RegisterForm(UserCreationForm):
    error_messages = {
        **UserCreationForm.error_messages,
        "password_mismatch": "Şifreler eşleşmiyor. İki alana da aynı şifreyi yaz.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        name = self.fields["username"]
        name.label = "Kullanıcı adı"
        name.help_text = "Boşluk kullanmadan bir kullanıcı adı seç."
        name.widget.attrs.update({
            "autocomplete": "username", "autocapitalize": "none", "spellcheck": "false",
        })
        name.error_messages["unique"] = "Bu kullanıcı adı alınmış. Başka bir ad seç."
        self.fields["password1"].label = "Şifre"
        self.fields["password1"].help_text = (
            "En az 8 karakter kullan. Sadece rakamlardan oluşan, yaygın veya "
            "kullanıcı adına çok benzeyen şifreler kabul edilmez."
        )
        self.fields["password2"].label = "Şifreyi doğrula"
        self.fields["password2"].help_text = ""

    def clean_username(self):
        name = super().clean_username()
        if name and name.casefold() == "nepisirsem_editor":
            raise ValidationError("Bu kullanıcı adı alınmış. Başka bir ad seç.")
        return name


class ProfileForm(forms.ModelForm):
    class Meta:
        model = get_user_model()
        fields = ("first_name", "last_name", "email")
        labels = {"first_name": "Ad", "last_name": "Soyad", "email": "E-posta adresi"}
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }
