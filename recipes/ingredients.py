"""Tariflerdeki malzemeler için ortak ad eşleştirme kuralı."""
from unicodedata import combining, normalize


def ingredient_key(name):
    """Aynı malzemenin 'Yoğurt', 'YOĞURT' ve 'yogurt' yazımlarını eşleştir."""
    simplified = normalize("NFD", name.casefold().replace("ı", "i"))
    return "".join(char for char in simplified if not combining(char))
