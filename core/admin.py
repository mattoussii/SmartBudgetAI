from django.contrib import admin

# Register your models here.

from django.contrib import admin
from .models import Account, Category, Transaction, Budget, Forecast


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "name", "opening_balance", "currency")
    search_fields = ("user__username", "name")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "name", "type")
    list_filter = ("type",)
    search_fields = ("user__username", "name")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "account", "category", "type", "amount", "date")
    list_filter = ("type", "date")
    search_fields = ("description",)


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ("id", "account", "category", "month", "limit_amount")
    list_filter = ("month",)


@admin.register(Forecast)
class ForecastAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "account",
        "target_type",
        "period_start",
        "period_end",
        "predicted_amount",
        "status",
    )
    list_filter = ("target_type", "status")
