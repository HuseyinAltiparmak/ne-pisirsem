from collections import Counter

from django.shortcuts import render
from django.views.decorators.http import require_safe

from .forms import KitchenForm
from .services import choices, examples, suggestions


@require_safe
def kitchen(request):
    foods, tools = choices()
    query = request.GET
    submitted = any(name in query for name in KitchenForm.base_fields)
    form = KitchenForm(query if submitted else None, foods=foods, tools=tools)
    context = {"page": "kitchen", "form": form, "food_count": len(foods)}
    if submitted and form.is_valid():
        kitchen_data = form.kitchen()
        matches = suggestions(kitchen_data, form.cleaned_data["sirala"])
        counts = Counter(row["gap"] for row in matches)
        context.update({
            "searched": True, "matches": matches,
            "tabs": [("all", "Tümü", len(matches)), ("0", "Tam uyan", counts[0]),
                     ("1", "1 eksik", counts[1]), ("2", "2 eksik", counts[2])],
            "selected": [x.name for x in foods if x.pk in kitchen_data.foods],
            "appliances": [x.name for x in tools if x.pk in kitchen_data.tools],
            "kitchen": kitchen_data,
        })
    else:
        context["examples"] = examples(foods, tools)
    return render(request, "recommendations/kitchen.html", context)
