from datetime import date

from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.expenses.models import Expense, Revenue
from core.testing import client_for, make_farm, make_farmer


class ExpenseApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.farmer, self.profile = make_farmer(username="moneyfarmer")
        self.other_user, self.other_profile = make_farmer(username="moneyother")
        self.farm = make_farm(self.profile, name="Money Farm")
        self.client = client_for(self.farmer)

    def _expense(self, amount="1500.00", category="SEED"):
        return self.client.post(
            "/api/expenses/",
            {
                "farm": self.farm.id,
                "category": category,
                "season": "Kharif",
                "expense_date": date(2024, 6, 10).isoformat(),
                "amount": amount,
                "description": "Test expense",
            },
            format="json",
        )

    def test_create_expense_records_owner(self):
        response = self._expense()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        expense = Expense.objects.get(id=response.data["id"])
        self.assertEqual(expense.user, self.farmer)
        self.assertEqual(str(expense.amount), "1500.00")

    def test_revenue_amount_is_computed_from_quantity_and_price(self):
        response = self.client.post(
            "/api/revenues/",
            {
                "farm": self.farm.id,
                "season": "Kharif",
                "revenue_date": date(2024, 7, 1).isoformat(),
                "quantity": 100,
                "unit_price": "22.50",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(str(response.data["amount"]), "2250.00")

    def test_summary_computes_profit_and_loss(self):
        self._expense(amount="1000.00", category="SEED")
        self._expense(amount="500.00", category="LABOR")
        self.client.post(
            "/api/revenues/",
            {
                "farm": self.farm.id,
                "season": "Kharif",
                "revenue_date": date(2024, 7, 1).isoformat(),
                "quantity": 200,
                "unit_price": "10.00",
            },
            format="json",
        )
        response = self.client.get("/api/expenses/summary/?season=Kharif")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(float(response.data["expense_total"]), 1500.0)
        self.assertEqual(float(response.data["revenue_total"]), 2000.0)
        self.assertEqual(float(response.data["profit"]), 500.0)
        self.assertEqual(len(response.data["monthly"]), 2)

    def test_cannot_record_expense_for_foreign_farm(self):
        foreign = make_farm(self.other_profile, name="Foreign Money Farm")
        response = self.client.post(
            "/api/expenses/",
            {
                "farm": foreign.id,
                "category": "SEED",
                "season": "Kharif",
                "expense_date": date(2024, 6, 10).isoformat(),
                "amount": "100.00",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("farm", response.data)

    def test_history_is_scoped_to_user(self):
        self._expense()
        Expense.objects.create(
            user=self.other_user,
            farm=None,
            category="OTHER",
            season="Kharif",
            expense_date=date(2024, 6, 1),
            amount="50.00",
        )
        response = self.client.get("/api/expenses/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_requires_authentication(self):
        response = self.client_class().get("/api/expenses/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
