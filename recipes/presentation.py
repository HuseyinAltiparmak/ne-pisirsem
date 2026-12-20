"""Sunum katmanında kullanılan görseller ve varsayılan vitrin sırası."""
from pathlib import Path
from functools import lru_cache
import json
from django.conf import settings
from django.templatetags.static import static
from django.utils.text import slugify


CATEGORY_ICONS = {
    "Kahvaltılık": "egg", "Çorba": "soup", "Ana Yemek": "cloche",
    "Makarna": "pasta", "Salata": "salad", "Pratik": "bolt",
    "Tatlı": "cake", "Atıştırmalık": "cookie",
    "Hamur İşi": "bread", "İçecek": "glass",
}
FEATURED = (
    "Domates soslu spagetti", "Kırmızı mercimek çorbası", "Kabak mücveri",
    "Muzlu yulaf kasesi", "Menemen", "Yoğurtlu nohut salatası",
    "Lahmacun", "Sütlaç", "Tantuni", "Karnıyarık", "Pankek", "Mantı",
    "Künefe", "Mercimek köftesi", "Ayran", "Simit", "Pirinç pilavı", "İzmir köfte",
    "Mikrodalgada kakaolu kup kek", "Limonata", "Domates çorbası", "Nohutlu Akdeniz salatası",
    "Biber dolması", "Kakaolu puding", "Kaşarlı tost", "Nohutlu dürüm",
    "Patatesli yumurta", "Mantarlı kremalı makarna",
)


def arrange(queryset):
    rank = {title: index for index, title in enumerate(FEATURED)}
    # Katalog paylaşımlarının önünde son eklenen üye tarifleri yer alır.
    return sorted(queryset, key=lambda r: (
        rank.get(r.title, len(rank)) if r.author.username == "nepisirsem_editor" else -1
    ))


@lru_cache(maxsize=1)
def archive_covers():
    path = Path(__file__).parent / "data" / "arsiv_gorselleri.json"
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=500)
def archive_url(tag):
    return static(f"images/arsiv/{tag}.jpg")


def decorate(recipe):
    if recipe.photo:
        recipe.cover = recipe.photo.url
        return
    if recipe.author.username != "nepisirsem_editor":
        recipe.cover = static("images/kapak.svg")
        return
    recipe.archive_tag = archive_covers().get(recipe.title)
    if recipe.archive_tag:
        recipe.cover = archive_url(recipe.archive_tag)
        return
    name = slugify(recipe.title.replace("ı", "i"))
    path = f"images/tarifler/{name}.jpg"
    exists = (settings.BASE_DIR / "static" / path).is_file()
    recipe.cover = static(path if exists else "images/kapak.svg")


def navigation(recipes):
    available = {recipe.category.name for recipe in recipes}
    names = list(CATEGORY_ICONS) + sorted(available.difference(CATEGORY_ICONS))
    return [(name, CATEGORY_ICONS.get(name, "cloche")) for name in names if name in available]
