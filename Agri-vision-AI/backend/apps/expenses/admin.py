from django.contrib import admin

from apps.expenses.models import Expense, Revenue


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("category", "farm", "amount", "expense_date", "season")
    list_filter = ("category", "season", "expense_date")
    search_fields = ("description", "vendor", "farm__name")


@admin.register(Revenue)
class RevenueAdmin(admin.ModelAdmin):
    list_display = ("farm", "crop", "amount", "revenue_date", "season")
    list_filter = ("season", "revenue_date")
    search_fields = ("buyer", "farm__name", "crop__name")
