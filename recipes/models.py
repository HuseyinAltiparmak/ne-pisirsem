from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class NamedItem(models.Model):
    name = models.CharField("Ad", max_length=90, unique=True)

    class Meta:
        abstract = True
        ordering = ["name"]

    def __str__(self):
        return self.name


class Category(NamedItem):
    class Meta(NamedItem.Meta):
        verbose_name = "Kategori"
        verbose_name_plural = "Kategoriler"


class Ingredient(NamedItem):
    class Meta(NamedItem.Meta):
        verbose_name = "Malzeme"
        verbose_name_plural = "Malzemeler"


class Equipment(NamedItem):
    # Fırın da bu listede. Ocak gözü sayısı ise tarifte sayısal olarak tutulur.
    class Meta(NamedItem.Meta):
        verbose_name = "Araç gereç"
        verbose_name_plural = "Araç gereçler"


class Recipe(models.Model):
    class Difficulty(models.TextChoices):
        EASY = "easy", "Kolay"
        MEDIUM = "medium", "Orta"
        HARD = "hard", "Zor"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="recipes", verbose_name="Yazar",
    )
    title = models.CharField("Tarif adı", max_length=150, db_index=True)
    summary = models.TextField("Kısa açıklama", blank=True)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="recipes", verbose_name="Kategori",
    )
    photo = models.ImageField("Fotoğraf", upload_to="recipes/%Y/%m/", blank=True)
    prep_minutes = models.PositiveSmallIntegerField("Hazırlık (dk)")
    cook_minutes = models.PositiveSmallIntegerField("Pişirme (dk)", default=0)
    servings = models.PositiveSmallIntegerField("Porsiyon", validators=[MinValueValidator(1)])
    difficulty = models.CharField(
        "Zorluk", max_length=10, choices=Difficulty.choices, default=Difficulty.EASY,
    )
    cost_per_serving = models.DecimalField(
        "Tahmini porsiyon maliyeti (TL)", max_digits=8, decimal_places=2,
        validators=[MinValueValidator(0)], null=True, blank=True,
    )
    is_student = models.BooleanField("Öğrenci işi", default=False)
    burners_required = models.PositiveSmallIntegerField("Gereken ocak gözü", default=0)
    equipment = models.ManyToManyField(
        Equipment, blank=True, related_name="recipes", verbose_name="Gerekli araç gereçler",
    )
    ingredients = models.ManyToManyField(
        Ingredient, through="RecipeIngredient", related_name="recipes", verbose_name="Malzemeler",
    )
    created_at = models.DateTimeField("Eklenme", auto_now_add=True)
    updated_at = models.DateTimeField("Güncellenme", auto_now=True)

    @property
    def total_minutes(self):
        return self.prep_minutes + self.cook_minutes

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "Tarif"
        verbose_name_plural = "Tarifler"
        constraints = [
            models.CheckConstraint(condition=models.Q(servings__gte=1), name="recipe_servings_positive"),
            models.CheckConstraint(
                condition=models.Q(prep_minutes__gt=0) | models.Q(cook_minutes__gt=0),
                name="recipe_time_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(cost_per_serving__isnull=True) | models.Q(cost_per_serving__gte=0),
                name="recipe_cost_nonnegative",
            ),
        ]

    def __str__(self):
        return self.title


class RecipeIngredient(models.Model):
    # Aynı malzemenin ölçüsü tarife göre değişir. Örn. "2 adet" veya "bir tutam".
    recipe = models.ForeignKey(
        Recipe, on_delete=models.CASCADE, related_name="ingredient_lines", verbose_name="Tarif",
    )
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, verbose_name="Malzeme")
    amount = models.CharField("Miktar ve ölçü", max_length=80)
    optional = models.BooleanField("İsteğe bağlı", default=False)

    class Meta:
        ordering = ["pk"]
        verbose_name = "Tarif malzemesi"
        verbose_name_plural = "Tarif malzemeleri"
        constraints = [
            models.UniqueConstraint(fields=["recipe", "ingredient"], name="one_ingredient_per_recipe"),
        ]

    def __str__(self):
        return f"{self.amount} {self.ingredient}"


class RecipeStep(models.Model):
    recipe = models.ForeignKey(
        Recipe, on_delete=models.CASCADE, related_name="steps", verbose_name="Tarif",
    )
    number = models.PositiveSmallIntegerField("Sıra", validators=[MinValueValidator(1)])
    description = models.TextField("Yapılışı")

    class Meta:
        ordering = ["number"]
        verbose_name = "Hazırlık adımı"
        verbose_name_plural = "Hazırlık adımları"
        constraints = [
            models.UniqueConstraint(fields=["recipe", "number"], name="unique_step_number"),
            models.CheckConstraint(condition=models.Q(number__gte=1), name="step_number_positive"),
        ]

    def __str__(self):
        return f"{self.recipe} / {self.number}. adım"
