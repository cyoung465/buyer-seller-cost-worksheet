from __future__ import annotations

import unittest
from datetime import date
from decimal import Decimal

from buyer_seller_cost_worksheet.calculations import (
    _buyer_pmi,
    _escrow_months,
    _seller_tax_proration,
    calculate_buyer,
    calculate_cash_buyer,
    calculate_estimate,
    calculate_seller,
    title_insurance_premium,
)


class TitleInsuranceTests(unittest.TestCase):
    def test_workbook_rate_breakpoints(self) -> None:
        cases = {
            "10000": "175",
            "50000": "345",
            "100000": "532.5",
            "1000000": "3007.5",
            "5000000": "12007.5",
            "5001000": "12009.75",
            "5002000": "12011",
            "5003000": "12012.75",
            "5167750": "12301.5",
        }
        for price, expected in cases.items():
            with self.subTest(price=price):
                self.assertEqual(title_insurance_premium(price), Decimal(expected))

    def test_prices_round_to_nearest_thousand(self) -> None:
        self.assertEqual(title_insurance_premium("5167499"), Decimal("12299.75"))
        self.assertEqual(title_insurance_premium("5167500"), Decimal("12301.5"))


class BuyerEstimateTests(unittest.TestCase):
    def __init__(self, methodName: str = "runTest") -> None:
        super().__init__(methodName)
        self.data: dict[str, str] = {}

    def setUp(self) -> None:
        self.data = {
            "scenario": "buyer",
            "customer_name": "Taylor Buyer",
            "property_address": "123 Main Street",
            "closing_date": "2025-04-15",
            "status": "Accepted",
            "county": "all_others",
            "purchase_price": "300000",
            "down_payment_percent": "5",
            "loan_type": "conventional",
            "interest_rate_percent": "6.5",
            "loan_term": "30",
            "escrow": "yes",
            "annual_taxes": "3600",
            "annual_insurance": "1800",
            "annual_association_dues": "600",
            "earnest_deposit": "5000",
            "lender_paid_costs": "1000",
            "seller_paid_costs": "2000",
            "home_warranty": "500",
            "home_inspection": "400",
            "radon_inspection": "150",
            "commission_percent": "7",
        }

    def test_buyer_estimate_contains_workbook_title_and_monthly_payment(self) -> None:
        estimate = calculate_buyer(self.data)
        self.assertEqual(estimate["scenario"], "buyer")
        self.assertEqual(estimate["summary"][2]["amount"], 285000.0)
        closing_rows = estimate["groups"][0]["rows"]
        title_row = next(row for row in closing_rows if row["label"].startswith("Expanded title"))
        self.assertEqual(title_row["amount"], 541.25)
        self.assertGreater(estimate["secondary"]["amount"], 0)
        self.assertEqual(estimate["groups"][3]["rows"][0]["amount"], 1801.39)
        self.assertEqual(estimate["groups"][3]["total_amount"], estimate["secondary"]["amount"])

    def test_monthly_payment_is_omitted_until_rate_is_entered(self) -> None:
        estimate = calculate_buyer({key: value for key, value in self.data.items() if key != "interest_rate_percent"})
        self.assertIsNone(estimate["secondary"])
        self.assertEqual(len(estimate["groups"]), 3)
        self.assertIn("no interest rate was entered", estimate["assumption"])

    def test_large_purchase_appraisal_uses_visible_net_sheet_fee(self) -> None:
        data = {**self.data, "purchase_price": "600000"}
        estimate = calculate_buyer(data)
        appraisal = next(
            row["amount"] for row in estimate["groups"][0]["rows"] if row["label"] == "Appraisal fee"
        )
        self.assertEqual(appraisal, 450.0)

    def test_tax_escrow_tables_match_county_and_escrow_choices(self) -> None:
        self.assertEqual(_escrow_months("douglas_sarpy", "yes", 8), 8)
        self.assertEqual(_escrow_months("douglas_sarpy", "no", 8), 5)
        self.assertEqual(_escrow_months("all_others", "yes", 8), 3)
        self.assertEqual(_escrow_months("all_others", "no", 8), 0)

    def test_invalid_price_and_term_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            calculate_buyer({**self.data, "purchase_price": "0"})
        with self.assertRaisesRegex(ValueError, "10, 15, 20, or 30"):
            calculate_buyer({**self.data, "loan_term": "30.5"})

    def test_conventional_pmi_factors_use_workbook_rate_brackets(self) -> None:
        amount = Decimal("285000")
        self.assertEqual(_buyer_pmi("conventional", Decimal("5"), 30, amount), Decimal("159.60000"))
        self.assertEqual(_buyer_pmi("conventional", Decimal("10"), 15, amount), Decimal("79.80000"))
        self.assertEqual(_buyer_pmi("conventional", Decimal("20"), 30, amount), Decimal("0"))


class SellerEstimateTests(unittest.TestCase):
    def test_douglas_sarpy_tax_credit_reproduces_workbook_example(self) -> None:
        debit, credit = _seller_tax_proration(
            Decimal("14256.17"), date(2024, 10, 26), "douglas_sarpy"
        )
        self.assertEqual(debit, Decimal("0"))
        self.assertEqual(credit, Decimal("2499.712"))

    def test_other_county_tax_debit_uses_hidden_month_table(self) -> None:
        debit, credit = _seller_tax_proration(
            Decimal("1200"), date(2025, 10, 15), "all_others"
        )
        self.assertEqual(debit, Decimal("1000"))
        self.assertEqual(credit, Decimal("0"))

    def test_seller_estimate_has_transfer_tax_and_net_proceeds(self) -> None:
        estimate = calculate_seller(
            {
                "scenario": "seller",
                "customer_name": "Taylor Seller",
                "closing_date": "2024-10-26",
                "county": "douglas_sarpy",
                "selling_price": "5167750",
                "annual_taxes": "14256.17",
                "commission_percent": "4",
            }
        )
        debits = estimate["groups"][1]
        transfer_tax = next(row["amount"] for row in debits["rows"] if "documentary stamp" in row["label"])
        self.assertEqual(transfer_tax, 11627.44)
        title = next(row["amount"] for row in debits["rows"] if row["label"].startswith("Title insurance"))
        self.assertEqual(title, 6150.75)
        self.assertEqual(estimate["primary"]["label"], "Net estimated proceeds of sale")


class CashBuyerTests(unittest.TestCase):
    def test_cash_estimate_uses_full_price_and_month_proration(self) -> None:
        estimate = calculate_cash_buyer(
            {
                "scenario": "cash",
                "closing_date": "2025-10-15",
                "purchase_price": "300000",
                "annual_taxes": "1200",
                "earnest_deposit": "5000",
                "seller_paid_costs": "1000",
            }
        )
        self.assertEqual(estimate["summary"][1]["amount"], 300000.0)
        self.assertEqual(estimate["groups"][1]["total_amount"], 300.0)
        self.assertGreater(estimate["primary"]["amount"], 295000)

    def test_dispatch_rejects_unknown_scenario(self) -> None:
        with self.assertRaisesRegex(ValueError, "Choose buyer, seller, or cash-buyer"):
            calculate_estimate({"scenario": "unknown"})


if __name__ == "__main__":
    unittest.main()
