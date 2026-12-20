"""Tarifin ana alanları, malzemeleri ve sıralı yapılış adımları."""
from io import BytesIO
from uuid import uuid4

from django import forms
from django.core.files.base import ContentFile
from django.forms import BaseFormSet, formset_factory
from PIL import Image, ImageOps

from .ingredients import ingredient_key
from .models import Recipe


class RecipeForm(forms.ModelForm):
    upload = forms.ImageField(
        label="Tarif fotoğrafı", required=False,
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        error_messages={"invalid_image": "Dosya okunamadı. Geçerli bir yemek fotoğrafı seç."},
    )
    clear_photo = forms.BooleanField(label="Mevcut fotoğrafı kaldır", required=False)
    cost_per_serving = forms.DecimalField(
        label="Porsiyon maliyeti (₺)", required=False, min_value=0,
        max_digits=8, decimal_places=2, localize=True,
        widget=forms.TextInput(attrs={"inputmode": "decimal", "placeholder": "Örn. 25,50"}),
    )

    class Meta:
        model = Recipe
        fields = (
            "title", "category", "summary", "prep_minutes", "cook_minutes", "servings",
            "difficulty", "cost_per_serving", "is_student", "burners_required", "equipment",
        )
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Örn. Peynirli biberli omlet"}),
            "summary": forms.Textarea(attrs={
                "rows": 3, "placeholder": "Bu yemeği nasıl tarif edersin?",
            }),
            "equipment": forms.CheckboxSelectMultiple(),
            "servings": forms.NumberInput(attrs={"min": 1}),
            "prep_minutes": forms.NumberInput(attrs={"min": 0, "placeholder": "Örn. 10"}),
            "cook_minutes": forms.NumberInput(attrs={"min": 0}),
            "burners_required": forms.NumberInput(attrs={"min": 0}),
        }
        labels = {"burners_required": "Gereken ocak gözü sayısı"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].empty_label = "Kategori seç"
        if not self.instance.pk:
            self.fields["servings"].initial = 2

    def clean_upload(self):
        photo = self.cleaned_data.get("upload")
        if not photo:
            return None
        if photo.size > 10 * 1024 * 1024:
            raise forms.ValidationError("En fazla 10 MB boyutunda fotoğraf seç.")
        try:
            photo.seek(0)
            with Image.open(photo) as image:
                if image.format not in {"JPEG", "PNG", "WEBP"}:
                    raise forms.ValidationError("JPG, PNG veya WebP biçiminde bir fotoğraf seç.")
                if image.width * image.height > 36_000_000:
                    raise forms.ValidationError("Daha küçük bir görsel seç. Üst sınır 36 megapiksel.")
                image.thumbnail((1600, 1600))
                oriented = ImageOps.exif_transpose(image).convert("RGBA")
                canvas = Image.new("RGB", oriented.size, "white")
                canvas.paste(oriented, mask=oriented.getchannel("A"))
                data = BytesIO()
                canvas.save(data, format="JPEG", quality=89)
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            raise forms.ValidationError("Bu fotoğraf işlenemedi. Başka bir dosya seç.") from exc
        return ContentFile(data.getvalue(), name=f"{uuid4().hex}.jpg")

    def clean(self):
        data = super().clean()
        if data.get("prep_minutes") == 0 and data.get("cook_minutes") == 0:
            self.add_error("prep_minutes", "Toplam süre en az 1 dakika olmalı.")
        if data.get("upload") and data.get("clear_photo"):
            self.add_error("upload", "Yeni fotoğraf seçtiysen kaldırma işaretini kapat.")
        return data


class IngredientLine(forms.Form):
    name = forms.CharField(label="Malzeme", max_length=90, widget=forms.TextInput(attrs={
        "list": "food-list", "autocomplete": "off", "placeholder": "Örn. Yumurta",
    }))
    amount = forms.CharField(label="Miktar ve ölçü", max_length=80, widget=forms.TextInput(attrs={
        "placeholder": "Örn. 2 adet",
    }))
    optional = forms.BooleanField(label="İsteğe bağlı", required=False)

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        if not any(char.isalpha() for char in name):
            raise forms.ValidationError("Malzemenin adını harflerle yaz.")
        return name


class StepLine(forms.Form):
    description = forms.CharField(label="Yapılışı", widget=forms.Textarea(attrs={
        "rows": 2, "placeholder": "Bu adımda ne yapılacağını yaz.",
    }))


class CompleteRows(BaseFormSet):
    def add_fields(self, form, index):
        super().add_fields(form, index)
        form.empty_permitted = False


class IngredientRows(CompleteRows):
    def clean(self):
        if any(self.errors):
            return
        used = set()
        for row in self.forms:
            key = ingredient_key(row.cleaned_data["name"])
            if key in used:
                row.add_error("name", "Bu malzeme zaten var. Miktarları tek satırda birleştir.")
            used.add(key)
        if self.forms and all(row.cleaned_data["optional"] for row in self.forms):
            raise forms.ValidationError("En az bir malzeme zorunlu olmalı.")


IngredientFormSet = formset_factory(
    IngredientLine, formset=IngredientRows, min_num=1, validate_min=True, extra=0,
    max_num=60, validate_max=True, absolute_max=60,
)
StepFormSet = formset_factory(
    StepLine, formset=CompleteRows, min_num=1, validate_min=True, extra=0,
    max_num=60, validate_max=True, absolute_max=60,
)
