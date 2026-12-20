"""GET sorgusunu doğrula. Kimlikler her istekte güncel katalogdan gelir."""
from django import forms

from .engine import Kitchen


class KitchenForm(forms.Form):
    malzeme = forms.TypedMultipleChoiceField(
        coerce=int, widget=forms.CheckboxSelectMultiple,
        error_messages={"required": "Önce evindeki malzemelerden en az birini seç.",
                        "invalid_choice": "Listede olmayan bir malzeme var. Seçimini güncelle."},
    )
    arac = forms.TypedMultipleChoiceField(
        coerce=int, required=False, widget=forms.CheckboxSelectMultiple,
        error_messages={"invalid_choice": "Listede olmayan bir araç var. Seçimini güncelle."},
    )
    ocak = forms.TypedChoiceField(
        label="Ocak", coerce=int, required=False, empty_value=None, initial=1,
        choices=(("", "Sınır yok"), (0, "Ocak yok"), (1, "1 göz"), (2, "2 göz"),
                 (3, "3 göz"), (4, "4 göz")),
        error_messages={"invalid_choice": "Listedeki ocak seçeneklerinden birini seç."},
    )
    sure = forms.IntegerField(
        label="Süre sınırı", required=False, min_value=1, max_value=65534,
        widget=forms.NumberInput(attrs={"placeholder": "Sınırsız", "inputmode": "numeric"}),
    )
    sirala = forms.ChoiceField(
        label="Grup içi sıralama", required=False, initial="uyum",
        choices=(("uyum", "En yüksek uyum"), ("sure", "En kısa süre"), ("maliyet", "En düşük maliyet")),
    )

    def __init__(self, *args, foods, tools, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["malzeme"].choices = [(x.pk, x.name) for x in foods]
        self.fields["arac"].choices = [(x.pk, x.name) for x in tools]

    def kitchen(self):
        values = self.cleaned_data
        return Kitchen(
            foods=frozenset(values["malzeme"]), tools=frozenset(values["arac"]),
            burners=values["ocak"], minutes=values["sure"],
        )
