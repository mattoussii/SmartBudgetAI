from decimal import Decimal
import json

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone
from django.utils.dateparse import parse_date

from .forms import (
    SignUpForm,
    TransactionForm,
    CategoryForm,
    BudgetForm,
)
from .models import Account, Transaction, Category, Budget

# Import export views
from .views_export import (
    export_transactions_csv,
    export_transactions_excel,
    export_budgets_csv,
    export_forecasts_csv,
)


ZERO = Decimal("0.000")


def home(request):
    """Public landing page and authenticated financial dashboard."""
    context = {}

    if request.user.is_authenticated:
        today = timezone.localdate()
        month_start = today.replace(day=1)

        if month_start.month == 12:
            next_month = month_start.replace(
                year=month_start.year + 1,
                month=1,
            )
        else:
            next_month = month_start.replace(month=month_start.month + 1)

        account = Account.objects.filter(user=request.user).first()

        # Keep the public landing page usable if an account has not yet
        # been created for this user.
        if account:
            transactions = Transaction.objects.filter(account=account)

            monthly_transactions = transactions.filter(
                date__gte=month_start,
                date__lt=next_month,
            )

            monthly_totals = monthly_transactions.aggregate(
                income=Sum("amount", filter=Q(type=Transaction.Type.INCOME)),
                expenses=Sum("amount", filter=Q(type=Transaction.Type.EXPENSE)),
            )

            monthly_income = monthly_totals["income"] or ZERO
            monthly_expenses = monthly_totals["expenses"] or ZERO
            monthly_net = monthly_income - monthly_expenses

            lifetime_totals = transactions.filter(
                date__gte=account.opening_date
            ).aggregate(
                income=Sum("amount", filter=Q(type=Transaction.Type.INCOME)),
                expenses=Sum("amount", filter=Q(type=Transaction.Type.EXPENSE)),
            )

            total_income = lifetime_totals["income"] or ZERO
            total_expenses = lifetime_totals["expenses"] or ZERO
            current_balance = (
                account.opening_balance + total_income - total_expenses
            )

            total_transactions = transactions.count()

            budgets = Budget.objects.filter(
                account=account,
                month=month_start,
            ).select_related("category")

            budget_items = []
            total_budget_limit = ZERO
            total_budget_spent = ZERO

            for budget in budgets:
                spent = monthly_transactions.filter(
                    category=budget.category,
                    type=Transaction.Type.EXPENSE,
                ).aggregate(total=Sum("amount"))["total"] or ZERO

                remaining = budget.limit_amount - spent
                usage = (
                    (spent / budget.limit_amount) * Decimal("100")
                    if budget.limit_amount > 0
                    else ZERO
                )

                if usage >= 100:
                    status = "exceeded"
                    status_label = "Limit exceeded"
                elif usage >= 80:
                    status = "warning"
                    status_label = "Near limit"
                else:
                    status = "ok"
                    status_label = "On track"

                budget_items.append({
                    "category": budget.category.name,
                    "limit": budget.limit_amount,
                    "spent": spent,
                    "remaining": remaining,
                    "progress": min(float(usage), 100.0),
                    "usage": usage,
                    "status": status,
                    "status_label": status_label,
                })

                total_budget_limit += budget.limit_amount
                total_budget_spent += spent

            if total_budget_limit > 0:
                budget_usage = min(
                    float(total_budget_spent / total_budget_limit * 100),
                    100.0,
                )
            else:
                budget_usage = 0.0

            savings_rate = (
                (monthly_net / monthly_income) * Decimal("100")
                if monthly_income > 0
                else None
            )

            recent_transactions = transactions.select_related(
                "category"
            ).order_by("-date", "-created_at")[:5]

            has_budget_alerts = any(
                item["status"] in ("warning", "exceeded")
                for item in budget_items
            )
            monthly_deficit = abs(monthly_net) if monthly_net < ZERO else ZERO

            # Build a six-month history, including months with zero activity.
            month_starts = []
            cursor = month_start
            for _ in range(6):
                month_starts.append(cursor)
                if cursor.month == 1:
                    cursor = cursor.replace(year=cursor.year - 1, month=12)
                else:
                    cursor = cursor.replace(month=cursor.month - 1)
            month_starts.reverse()

            monthly_chart_labels = []
            monthly_income_values = []
            monthly_expense_values = []
            monthly_net_values = []

            for chart_month in month_starts:
                if chart_month.month == 12:
                    chart_next_month = chart_month.replace(
                        year=chart_month.year + 1,
                        month=1,
                    )
                else:
                    chart_next_month = chart_month.replace(
                        month=chart_month.month + 1,
                    )

                chart_totals = transactions.filter(
                    date__gte=chart_month,
                    date__lt=chart_next_month,
                ).aggregate(
                    income=Sum("amount", filter=Q(type=Transaction.Type.INCOME)),
                    expenses=Sum("amount", filter=Q(type=Transaction.Type.EXPENSE)),
                )

                chart_income = chart_totals["income"] or ZERO
                chart_expenses = chart_totals["expenses"] or ZERO

                monthly_chart_labels.append(chart_month.strftime("%b %Y"))
                monthly_income_values.append(float(chart_income))
                monthly_expense_values.append(float(chart_expenses))
                monthly_net_values.append(float(chart_income - chart_expenses))

            category_totals = monthly_transactions.filter(
                type=Transaction.Type.EXPENSE
            ).values(
                "category__name"
            ).annotate(
                total=Sum("amount")
            ).order_by("-total")[:6]

            expense_category_labels = [item["category__name"] for item in category_totals]
            expense_category_values = [float(item["total"] or ZERO) for item in category_totals]

            # Latest AI forecast snapshot for the dashboard strip (next month outlook).
            from core.models import Forecast

            latest_income_forecast = Forecast.objects.filter(
                account=account,
                target_type=Forecast.TargetType.INCOME,
                status=Forecast.Status.GENERATED,
            ).order_by("-generated_at").first()

            latest_expense_forecast = Forecast.objects.filter(
                account=account,
                target_type=Forecast.TargetType.EXPENSE,
                status=Forecast.Status.GENERATED,
            ).order_by("-generated_at").first()

            forecast_income = None
            forecast_expenses = None
            forecast_net = None
            forecast_period_label = None

            if latest_income_forecast and latest_expense_forecast:
                forecast_income = latest_income_forecast.predicted_amount or ZERO
                forecast_expenses = latest_expense_forecast.predicted_amount or ZERO
                forecast_net = forecast_income - forecast_expenses
                forecast_period_label = latest_income_forecast.period_start.strftime("%B %Y")

            context.update({
                "account": account,
                "today": today,
                "month_label": today.strftime("%B %Y"),
                "current_balance": current_balance,
                "monthly_income": monthly_income,
                "monthly_expenses": monthly_expenses,
                "monthly_net": monthly_net,
                "total_transactions": total_transactions,
                "monthly_transaction_count": monthly_transactions.count(),
                "savings_rate": savings_rate,
                "monthly_deficit": monthly_deficit,
                "has_budget_alerts": has_budget_alerts,
                "budget_items": budget_items,
                "total_budget_limit": total_budget_limit,
                "total_budget_spent": total_budget_spent,
                "budget_usage": budget_usage,
                "recent_transactions": recent_transactions,
                "has_transactions": total_transactions > 0,
                "has_budgets": bool(budget_items),
                "income_bar": (
                    min(float(monthly_income / max(monthly_income, monthly_expenses, Decimal("1")) * 100), 100.0)
                ),
                "expense_bar": (
                    min(float(monthly_expenses / max(monthly_income, monthly_expenses, Decimal("1")) * 100), 100.0)
                ),
                "monthly_chart_labels_json": json.dumps(monthly_chart_labels),
                "monthly_income_values_json": json.dumps(monthly_income_values),
                "monthly_expense_values_json": json.dumps(monthly_expense_values),
                "monthly_net_values_json": json.dumps(monthly_net_values),
                "top_expense_category": (
                    {
                        "name": category_totals[0]["category__name"],
                        "amount": category_totals[0]["total"],
                    }
                    if category_totals
                    else None
                ),
                "expense_category_labels_json": json.dumps(expense_category_labels),
                "expense_category_values_json": json.dumps(expense_category_values),
                "has_category_expenses": bool(expense_category_labels),
            })
        else:
            context.update({
                "account_missing": True,
                "today": today,
                "month_label": today.strftime("%B %Y"),
            })

    return render(request, "home.html", context)


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")
    else:
        form = SignUpForm()

    return render(request, "registration/signup.html", {"form": form})


def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("home")

    return redirect("home")


@login_required
def transaction_list(request):
    """List the signed-in user's transactions with search, filters and pagination."""
    account = get_object_or_404(Account, user=request.user)

    transactions = Transaction.objects.filter(
        account=account
    ).select_related("category")

    # Search by description or category name.
    search_query = request.GET.get("q", "").strip()
    if search_query:
        transactions = transactions.filter(
            Q(description__icontains=search_query)
            | Q(category__name__icontains=search_query)
        )

    # Apply transaction type filter.
    selected_type = request.GET.get("type", "").strip().upper()
    if selected_type in (Transaction.Type.INCOME, Transaction.Type.EXPENSE):
        transactions = transactions.filter(type=selected_type)
    else:
        selected_type = ""

    # Only categories owned by the current user can be used as filters.
    categories = Category.objects.filter(user=request.user).order_by("name")
    selected_category = request.GET.get("category", "").strip()
    if selected_category.isdigit() and categories.filter(pk=selected_category).exists():
        transactions = transactions.filter(category_id=selected_category)
    else:
        selected_category = ""

    # Ignore malformed dates rather than causing a server error.
    date_from_raw = request.GET.get("date_from", "").strip()
    date_to_raw = request.GET.get("date_to", "").strip()
    date_from = parse_date(date_from_raw) if date_from_raw else None
    date_to = parse_date(date_to_raw) if date_to_raw else None

    if date_from:
        transactions = transactions.filter(date__gte=date_from)
    else:
        date_from_raw = ""

    if date_to:
        transactions = transactions.filter(date__lte=date_to)
    else:
        date_to_raw = ""

    # Prevent an inverted date range from silently producing confusing results.
    date_range_error = ""
    if date_from and date_to and date_from > date_to:
        transactions = transactions.none()
        date_range_error = "The start date must be on or before the end date."

    transactions = transactions.order_by("-date", "-created_at")

    # Summary values describe the currently filtered result set.
    summary = transactions.aggregate(
        income=Sum("amount", filter=Q(type=Transaction.Type.INCOME)),
        expenses=Sum("amount", filter=Q(type=Transaction.Type.EXPENSE)),
    )
    total_income = summary["income"] or ZERO
    total_expenses = summary["expenses"] or ZERO
    net_total = total_income - total_expenses
    filtered_count = transactions.count()

    paginator = Paginator(transactions, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    # Keep the active filters when the user changes pages.
    query_params = request.GET.copy()
    query_params.pop("page", None)

    context = {
        "transactions": page_obj.object_list,
        "page_obj": page_obj,
        "paginator": paginator,
        "categories": categories,
        "search_query": search_query,
        "selected_type": selected_type,
        "selected_category": selected_category,
        "date_from": date_from_raw,
        "date_to": date_to_raw,
        "date_range_error": date_range_error,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_total": net_total,
        "filtered_count": filtered_count,
        "query_params": query_params.urlencode(),
        "has_filters": bool(
            search_query or selected_type or selected_category
            or date_from_raw or date_to_raw
        ),
    }

    return render(
        request,
        "transactions/transaction_list.html",
        context,
    )

@login_required
def transaction_create(request):
    account = get_object_or_404(Account, user=request.user)

    if request.method == "POST":
        form = TransactionForm(request.POST, user=request.user)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.account = account
            transaction.save()
            messages.success(request, "Transaction added successfully.")
            return redirect("transaction-list")
    else:
        form = TransactionForm(user=request.user)

    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form},
    )


@login_required
def transaction_edit(request, pk):
    """Edit an existing transaction."""
    account = get_object_or_404(Account, user=request.user)
    transaction = get_object_or_404(
        Transaction,
        pk=pk,
        account=account,
    )

    if request.method == "POST":
        form = TransactionForm(request.POST, instance=transaction, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Transaction updated successfully.")
            return redirect("transaction-list")
    else:
        form = TransactionForm(instance=transaction, user=request.user)

    return render(
        request,
        "transactions/transaction_form.html",
        {
            "form": form,
            "transaction": transaction,
            "is_edit": True,
        },
    )


@login_required
def transaction_delete(request, pk):
    account = get_object_or_404(Account, user=request.user)
    transaction = get_object_or_404(
        Transaction,
        pk=pk,
        account=account,
    )

    if request.method == "POST":
        transaction.delete()
        messages.success(request, "Transaction deleted successfully.")
        return redirect("transaction-list")

    return render(
        request,
        "transactions/transaction_confirm_delete.html",
        {"transaction": transaction},
    )


@login_required
def category_list(request):
    categories = Category.objects.filter(
        user=request.user
    ).order_by("type", "name")

    return render(
        request,
        "categories/category_list.html",
        {"categories": categories},
    )


@login_required
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Category created successfully.")
            return redirect("category-list")
    else:
        form = CategoryForm(user=request.user)

    return render(
        request,
        "categories/category_form.html",
        {"form": form},
    )


@login_required
def budget_list(request):
    account = get_object_or_404(Account, user=request.user)

    budgets = Budget.objects.filter(
        account=account
    ).select_related(
        "category"
    ).order_by("-month", "category__name")

    for budget in budgets:
        month_start = budget.month
        if month_start.month == 12:
            next_month = month_start.replace(
                year=month_start.year + 1,
                month=1,
            )
        else:
            next_month = month_start.replace(
                month=month_start.month + 1,
            )

        spent = Transaction.objects.filter(
            account=account,
            category=budget.category,
            type=Transaction.Type.EXPENSE,
            date__gte=month_start,
            date__lt=next_month,
        ).aggregate(total=Sum("amount"))["total"] or ZERO

        budget.spent = spent
        budget.remaining = budget.limit_amount - spent

        usage = (
            spent / budget.limit_amount * Decimal("100")
            if budget.limit_amount > 0
            else ZERO
        )
        budget.progress = min(float(usage), 100.0)

        if usage >= 100:
            budget.alert_status = "exceeded"
            budget.alert_message = "Budget exceeded!"
        elif usage >= 80:
            budget.alert_status = "warning"
            budget.alert_message = "Approaching budget limit"
        else:
            budget.alert_status = "ok"
            budget.alert_message = "Within budget"

        budget.exceeded = usage >= 100

    return render(
        request,
        "budgets/budget_list.html",
        {"budgets": budgets},
    )


@login_required
def budget_create(request):
    account = get_object_or_404(Account, user=request.user)

    if request.method == "POST":
        form = BudgetForm(request.POST, user=request.user)
        if form.is_valid():
            budget = form.save(commit=False)
            budget.account = account

            try:
                # The database constraint remains the final safeguard
                # against simultaneous duplicate submissions.
                with transaction.atomic():
                    budget.save()
            except IntegrityError:
                form.add_error(
                    "category",
                    "A budget for this category and month already exists. "
                    "Choose another category or month.",
                )
            else:
                messages.success(request, "Budget created successfully.")
                return redirect("budget-list")
    else:
        form = BudgetForm(user=request.user)

    return render(
        request,
        "budgets/budget_form.html",
        {"form": form},
    )
