
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Transaction, Category, Budget


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ["type", "category", "amount", "date", "description"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "amount": forms.NumberInput(attrs={
                "step": "0.001",
                "min": "0.001",
                "placeholder": "0.000",
            }),
            "description": forms.TextInput(attrs={
                "placeholder": "e.g. Monthly salary",
            }),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user")
        super().__init__(*args, **kwargs)

        self.fields["category"].queryset = Category.objects.filter(
            user=self.user
        ).order_by("name")

        self.fields["category"].widget.attrs["data-category-types"] = ",".join(
            f"{category.pk}:{category.type}"
            for category in self.fields["category"].queryset
        )

    def clean(self):
        cleaned_data = super().clean()
        transaction_type = cleaned_data.get("type")
        category = cleaned_data.get("category")

        if transaction_type and category and category.type != transaction_type:
            self.add_error(
                "category",
                "Choose a category matching the transaction type."
            )

        return cleaned_data


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "type"]
        widgets = {
            "name": forms.TextInput(attrs={
                "placeholder": "e.g. Salary, Food, Transport",
                "autocomplete": "off",
            }),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user")
        super().__init__(*args, **kwargs)

        self.fields["name"].help_text = (
            "Use a short, recognizable name such as Food or Salary."
        )

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("name")
        category_type = cleaned_data.get("type")

        if name and category_type:
            duplicates = Category.objects.filter(
                user=self.user,
                name__iexact=name,
                type=category_type,
            )

            # When editing, exclude the category being edited.
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)

            if duplicates.exists():
                self.add_error(
                    "name",
                    "You already have a category with this name and type.",
                )

        return cleaned_data

    def save(self, commit=True):
        category = super().save(commit=False)
        category.user = self.user

        if commit:
            category.save()

        return category



class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ["category", "month", "limit_amount"]
        widgets = {
            "month": forms.DateInput(
                format="%Y-%m",
                attrs={
                    "type": "month",
                },
            ),
            "limit_amount": forms.NumberInput(
                attrs={
                    "step": "0.001",
                    "min": "0.001",
                    "placeholder": "e.g. 300.000",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user")
        super().__init__(*args, **kwargs)

        self.fields["category"].queryset = Category.objects.filter(
            user=self.user,
            type="EXPENSE",
        ).order_by("name")

        self.fields["month"].input_formats = ["%Y-%m-%d", "%Y-%m"]

    def clean_limit_amount(self):
        amount = self.cleaned_data["limit_amount"]

        if amount <= 0:
            raise forms.ValidationError(
                "The budget limit must be greater than zero."
            )

        return amount

    def clean_month(self):
        month = self.cleaned_data["month"]
        return month.replace(day=1)

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get("category")
        month = cleaned_data.get("month")

        if category and month:
            duplicates = Budget.objects.filter(
                account__user=self.user,
                category=category,
                month=month,
            )

            # Do not treat the current record as a duplicate when editing.
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)

            if duplicates.exists():
                self.add_error(
                    "category",
                    "A budget for this category and month already exists. "
                    "Choose another category or month.",
                )

        return cleaned_data

    def save(self, commit=True):
        budget = super().save(commit=False)

        if commit:
            budget.save()

        return budget
