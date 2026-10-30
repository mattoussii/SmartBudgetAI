from django.db import models

# Create your models here.

from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator
from django.db.models import Q


class Account(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="account",
    )
    name = models.CharField(max_length=100, default="My Account")
    opening_balance = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=0,
    )
    opening_date = models.DateField()
    currency = models.CharField(max_length=3, default="TND")

    def __str__(self):
        return f"{self.name} - {self.user.username}"


class Category(models.Model):
    class Type(models.TextChoices):
        INCOME = "INCOME", "Income"
        EXPENSE = "EXPENSE", "Expense"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=Type.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name", "type"],
                name="unique_category_per_user_and_type",
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.type})"


class Transaction(models.Model):
    class Type(models.TextChoices):
        INCOME = "INCOME", "Income"
        EXPENSE = "EXPENSE", "Expense"

    account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="transactions",
    )
    type = models.CharField(max_length=10, choices=Type.choices)
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        validators=[MinValueValidator(0.001)],
    )
    date = models.DateField()
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="transaction_amount_positive",
            )
        ]

    def __str__(self):
        return f"{self.type} {self.amount} {self.account.currency}"


class Budget(models.Model):
    account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="budgets",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="budgets",
    )
    month = models.DateField(help_text="Use the first day of the month.")
    limit_amount = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        validators=[MinValueValidator(0.001)],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["account", "category", "month"],
                name="unique_budget_per_account_category_month",
            ),
            models.CheckConstraint(
                condition=Q(limit_amount__gt=0),
                name="budget_limit_positive",
            ),
        ]

    def __str__(self):
        return f"{self.category.name} - {self.month:%Y-%m}"


class Forecast(models.Model):
    class TargetType(models.TextChoices):
        INCOME = "INCOME", "Income"
        EXPENSE = "EXPENSE", "Expense"

    class Status(models.TextChoices):
        GENERATED = "GENERATED", "Generated"
        EVALUATED = "EVALUATED", "Evaluated"
        INSUFFICIENT_DATA = "INSUFFICIENT_DATA", "Insufficient data"
        FAILED = "FAILED", "Failed"

    account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="forecasts",
    )
    target_type = models.CharField(
        max_length=10,
        choices=TargetType.choices,
    )
    period_start = models.DateField()
    period_end = models.DateField()
    predicted_amount = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        null=True,
        blank=True,
    )
    actual_amount = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        null=True,
        blank=True,
    )
    model_name = models.CharField(max_length=100)
    model_version = models.CharField(max_length=50, blank=True)
    generated_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.GENERATED,
    )

    class Meta:
        ordering = ["-generated_at"]

    def __str__(self):
        return f"{self.target_type} forecast: {self.period_start} to {self.period_end}"
