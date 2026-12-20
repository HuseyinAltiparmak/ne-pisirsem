"""Metin sınırlarını ilgili modelden al. Yazar ve tarif bilgileri forma ait değildir."""
from django import forms

from .models import Comment, Tip


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("text",)
        error_messages = {"text": {
            "required": "Yorumunu yazdıktan sonra paylaşabilirsin.",
            "max_length": "Yorum en fazla 1000 karakter olabilir.",
        }}


class TipForm(forms.ModelForm):
    class Meta:
        model = Tip
        fields = ("text",)
        error_messages = {"text": {
            "required": "Tüyonu yazdıktan sonra paylaşabilirsin.",
            "max_length": "Tüyo en fazla 500 karakter olabilir.",
        }}
