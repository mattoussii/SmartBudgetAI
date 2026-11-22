
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from core import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html"
        ),
        name="login",
    ),
    path("logout/", views.logout_view, name="logout"),

    path("transactions/", views.transaction_list, name="transaction-list"),
    path("transactions/add/", views.transaction_create, name="transaction-create"),
    path("transactions/<int:pk>/edit/", views.transaction_edit, name="transaction-edit"),
    path(
        "transactions/<int:pk>/delete/",
        views.transaction_delete,
        name="transaction-delete",
),
    path("transactions/export/csv/", views.export_transactions_csv, name="export-transactions-csv"),
    path("transactions/export/excel/", views.export_transactions_excel, name="export-transactions-excel"),

    path("categories/", views.category_list, name="category-list"),
    path("categories/add/", views.category_create, name="category-create"),

    path("budgets/", views.budget_list, name="budget-list"),
    path("budgets/add/", views.budget_create, name="budget-create"),
    path("budgets/export/csv/", views.export_budgets_csv, name="export-budgets-csv"),

    # AI Forecasting
    path("forecasts/", include("forecasting.urls")),
    path("forecasts/export/csv/", views.export_forecasts_csv, name="export-forecasts-csv"),












]
