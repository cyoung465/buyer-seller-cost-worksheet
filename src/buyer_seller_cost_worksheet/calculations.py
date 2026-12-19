"""Estimate calculations translated from the April 10, 2025 workbook.

The figures are planning estimates, not closing disclosures. Keep workbook-derived
rates and fee assumptions centralized here so they can be reviewed and updated.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any


ZERO = Decimal("0")
CENT = Decimal("0.01")
THOUSAND = Decimal("1000")
WORKBOOK_REVISION = "April 10, 2025"

COUNTY_OPTIONS = {"douglas_sarpy", "all_others"}
STATUS_OPTIONS = {"Initial", "Counter", "Accepted"}
LOAN_OPTIONS = {"conventional", "fha", "va"}
TERM_OPTIONS = {10, 15, 20, 30}

# Workbook title-insurance lookup table, in $1,000 purchase-price increments.
# The $5,002,000 step is retained from the source table.
def title_insurance_premium(purchase_price: Decimal | int | float | str) -> Decimal:
    """Return the full title premium for the workbook's rounded-price schedule."""
    price = Decimal(str(purchase_price))
    thousands = int((price / THOUSAND).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    thousands = min(max(thousands, 10), 10_000)

    if thousands <= 50:
        return Decimal("175") + Decimal(thousands - 10) * Decimal("4.25")
    if thousands <= 100:
        return Decimal("345") + Decimal(thousands - 50) * Decimal("3.75")
    if thousands <= 1_000:
        return Decimal("532.5") + Decimal(thousands - 100) * Decimal("2.75")
    if thousands <= 5_000:
        return Decimal("3007.5") + Decimal(thousands - 1_000) * Decimal("2.25")
    if thousands == 5_001:
        return Decimal("12009.75")
    if thousands == 5_002:
        return Decimal("12011")
    return Decimal("12011") + Decimal(thousands - 5_002) * Decimal("1.75")


def _number(
    data: dict[str, Any],
    key: str,
    label: str,
    default: Decimal = ZERO,
    maximum: Decimal | None = None,
) -> Decimal:
    raw = data.get(key, default)
    if raw is None or raw == "":
        raw = default
    if isinstance(raw, bool):
        raise ValueError(f"{label} must be a number.")
    try:
        value = Decimal(str(raw))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{label} must be a number.") from None
    if not value.is_finite():
        raise ValueError(f"{label} must be a finite number.")
    if value < ZERO:
        raise ValueError(f"{label} cannot be negative.")
    if maximum is not None and value > maximum:
        raise ValueError(f"{label} cannot be greater than {maximum}.")
    return value


def _text(data: dict[str, Any], key: str, default: str = "") -> str:
    value = data.get(key, default)
    if value is None:
        return default
    value = str(value).strip()
    if len(value) > 200:
        raise ValueError(f"{key.replace('_', ' ').capitalize()} must be 200 characters or fewer.")
    return value


def _choice(data: dict[str, Any], key: str, choices: set[str], default: str) -> str:
    value = str(data.get(key, default)).strip().lower()
    if value not in choices:
        raise ValueError(f"Invalid {key.replace('_', ' ')} selection.")
    return value


def _date(data: dict[str, Any]) -> date:
    value = _text(data, "closing_date")
    if not value:
        raise ValueError("Enter an estimated closing date.")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("Enter a valid estimated closing date.") from None


def _money(value: Decimal) -> float:
    return float(value.quantize(CENT, rounding=ROUND_HALF_UP))


def _group(title: str, rows: list[tuple[str, Decimal]], total_label: str | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "title": title,
        "rows": [{"label": label, "amount": _money(amount)} for label, amount in rows],
    }
    if total_label is not None:
        result["total_label"] = total_label
        result["total_amount"] = _money(sum((amount for _, amount in rows), ZERO))
    return result


def _header(data: dict[str, Any], scenario: str, customer_label: str) -> dict[str, str]:
    return {
        "customer_label": customer_label,
        "customer_name": _text(data, "customer_name") or customer_label,
        "property_address": _text(data, "property_address") or "Property address not provided",
        "closing_date": _date(data).strftime("%B %d, %Y").replace(" 0", " "),
        "status": str(data.get("status", "Initial")).strip() or "Initial",
        "agent_name": _text(data, "agent_name"),
        "agent_phone": _text(data, "agent_phone"),
        "prepared_on": date.today().strftime("%B %d, %Y").replace(" 0", " "),
        "scenario": scenario,
    }


def _validate_status(data: dict[str, Any]) -> str:
    status = str(data.get("status", "Initial")).strip() or "Initial"
    if status not in STATUS_OPTIONS:
        raise ValueError("Choose Initial, Counter, or Accepted for offer status.")
    return status


def _county(data: dict[str, Any]) -> str:
    county = _choice(data, "county", COUNTY_OPTIONS, "all_others")
    return county


def _title_half(price: Decimal) -> Decimal:
    return title_insurance_premium(price) / Decimal("2")


def _month_schedule(month: int, values: tuple[int, ...]) -> int:
    return values[month - 1]


def _escrow_months(county: str, escrow: str, month: int) -> int:
    if county == "douglas_sarpy":
        if escrow == "yes":
            return 8
        return _month_schedule(month, (6, 5, 4, 3, 2, 1, 6, 5, 4, 3, 2, 1))
    if escrow == "yes":
        return _month_schedule(month, (7, 8, 4, 5, 7, 8, 2, 3, 4, 5, 6, 7))
    return 0


def _buyer_tax_credit_months(month: int) -> int:
    # Other-counties seller-paid tax proration from the hidden workbook table.
    return _month_schedule(month, (13, 14, 15, 10, 11, 12, 13, 8, 9, 10, 11, 12))


def _cash_tax_proration_months(month: int) -> int:
    # Cash worksheet uses the hidden Jan-Dec helper table (6 through 1, repeated).
    return _month_schedule(month, (6, 5, 4, 3, 2, 1, 6, 5, 4, 3, 2, 1))


def _buyer_pmi(
    loan_type: str,
    down_percent: Decimal,
    term: int,
    loan_amount: Decimal,
) -> Decimal:
    if loan_amount <= ZERO:
        return ZERO

    if loan_type == "conventional":
        factors = {
            30: ((Decimal("5"), Decimal("0.00056")), (Decimal("10"), Decimal("0.00041")), (Decimal("15"), Decimal("0.00027"))),
            15: ((Decimal("5"), Decimal("0.00048")), (Decimal("10"), Decimal("0.00028")), (Decimal("15"), Decimal("0.00021"))),
        }
        factor_term = 15 if term == 15 else 30
        factor = ZERO
        for threshold, monthly_factor in factors[factor_term]:
            if threshold <= down_percent < threshold + Decimal("5"):
                factor = monthly_factor
                break
        return loan_amount * factor

    if loan_type == "fha":
        if term == 15:
            annual_factor = Decimal("0.005") if down_percent <= Decimal("5") else (
                Decimal("0.0025") if down_percent <= Decimal("15") else ZERO
            )
        else:
            annual_factor = Decimal("0.0135") if down_percent <= Decimal("3.5") else Decimal("0.013")
        return loan_amount * annual_factor / Decimal("12")

    return ZERO


def _buyer_upfront_finance_fee(loan_type: str, down_percent: Decimal, loan_amount: Decimal) -> Decimal:
    if loan_type == "fha":
        return loan_amount * Decimal("0.0175")
    if loan_type == "va":
        if down_percent == ZERO:
            rate = Decimal("0.0215")
        elif down_percent < Decimal("5"):
            rate = Decimal("0.0215")
        elif down_percent < Decimal("10"):
            rate = Decimal("0.015")
        else:
            rate = Decimal("0.0125")
        return loan_amount * rate
    return ZERO


def _monthly_payment(principal: Decimal, annual_rate_percent: Decimal, term_years: int) -> Decimal:
    if principal <= ZERO:
        return ZERO
    months = term_years * 12
    monthly_rate = annual_rate_percent / Decimal("100") / Decimal("12")
    if monthly_rate == ZERO:
        return principal / Decimal(months)
    factor = (Decimal("1") + monthly_rate) ** months
    return principal * monthly_rate * factor / (factor - Decimal("1"))


def calculate_buyer(data: dict[str, Any]) -> dict[str, Any]:
    closing_date = _date(data)
    _validate_status(data)
    county = _county(data)
    loan_type = _choice(data, "loan_type", LOAN_OPTIONS, "conventional")
    term_value = _number(data, "loan_term", "Loan term", Decimal("30"))
    if term_value != term_value.to_integral_value():
        raise ValueError("Choose a 10, 15, 20, or 30 year loan term.")
    term = int(term_value)
    if term not in TERM_OPTIONS:
        raise ValueError("Choose a 10, 15, 20, or 30 year loan term.")

    price = _number(data, "purchase_price", "Purchase price")
    if price <= ZERO:
        raise ValueError("Enter a purchase price greater than zero.")
    down_percent = _number(data, "down_payment_percent", "Down payment", Decimal("5"), Decimal("100"))
    down_rate = down_percent / Decimal("100")
    down_payment = price * down_rate
    loan_amount = price - down_payment
    rate_was_entered = data.get("interest_rate_percent") not in (None, "")
    interest_percent = _number(data, "interest_rate_percent", "Interest rate", ZERO, Decimal("100"))
    annual_taxes = _number(data, "annual_taxes", "Annual property taxes")
    annual_insurance = _number(data, "annual_insurance", "Annual homeowner's and flood insurance")
    association_dues = _number(data, "annual_association_dues", "Annual association dues")
    escrow = _choice(data, "escrow", {"yes", "no"}, "yes")

    appraisal_fee = {
        "conventional": Decimal("450"),
        "fha": Decimal("500"),
        "va": Decimal("425"),
    }[loan_type]
    lender_bac_fee = ZERO if loan_type == "va" else Decimal("425")
    termite_fee = ZERO if loan_type == "va" else Decimal("85")
    title_fee = _title_half(price)
    home_warranty = _number(data, "home_warranty", "Buyer-paid home warranty")
    inspection = _number(data, "home_inspection", "Home inspection")
    radon = _number(data, "radon_inspection", "Radon inspection")
    commission_percent = _number(data, "commission_percent", "Fee for professional services", Decimal("7"), Decimal("100"))
    commission = price * commission_percent / Decimal("100")

    closing_cost_rows = [
        ("Loan origination fee", Decimal("625")),
        ("Credit report", Decimal("31")),
        ("Appraisal fee", appraisal_fee),
        ("BC fee", lender_bac_fee),
        ("Settlement and escrow closing fee", Decimal("325")),
        ("Flood and tax certificate", Decimal("67")),
        ("Endorsements", Decimal("75")),
        ("Expanded title insurance (buyer half)", title_fee),
        ("Recording fee", Decimal("130")),
        ("Plot plan", Decimal("85")),
        ("Home inspection", inspection),
        ("Radon inspection", radon),
        ("Termite inspection", termite_fee),
        ("Home warranty (buyer paid)", home_warranty),
        ("Fee for professional services", commission),
    ]
    closing_costs = sum((amount for _, amount in closing_cost_rows), ZERO)

    day_proration = max(0, 30 - closing_date.day)
    interest_per_diem = loan_amount * interest_percent / Decimal("100") / Decimal("365")
    interest_proration = interest_per_diem * Decimal(day_proration)
    insurance_escrow_months = 2 if escrow == "yes" else 0
    insurance_escrow = annual_insurance / Decimal("12") * insurance_escrow_months
    tax_escrow_months = _escrow_months(county, escrow, closing_date.month)
    tax_escrow = annual_taxes / Decimal("12") * tax_escrow_months
    prepaid_rows = [
        ("Homeowner's insurance and flood (first year)", annual_insurance),
        ("Interest per diem proration", interest_proration),
        ("Homeowner's insurance escrow", insurance_escrow),
        ("Property tax escrow", tax_escrow),
    ]
    prepaids = sum((amount for _, amount in prepaid_rows), ZERO)

    appraisal_deposit = Decimal("500")
    earnest_deposit = _number(data, "earnest_deposit", "Earnest deposit")
    lender_paid_costs = _number(data, "lender_paid_costs", "Estimated lender-paid costs")
    seller_paid_costs = _number(data, "seller_paid_costs", "Proposed seller-paid costs")
    tax_credit = ZERO
    if county == "all_others":
        tax_credit = annual_taxes / Decimal("12") * _buyer_tax_credit_months(closing_date.month)
    credit_rows = [
        ("Appraisal deposit", appraisal_deposit),
        ("Earnest money deposit", earnest_deposit),
        ("Estimated lender-paid costs", lender_paid_costs),
        ("Seller-paid costs", seller_paid_costs),
        ("Prorated taxes due from seller", tax_credit),
    ]
    credits = sum((amount for _, amount in credit_rows), ZERO)
    cash_needed = down_payment + closing_costs + prepaids - credits

    groups = [
        _group("Estimated closing costs", closing_cost_rows, "Total estimated closing costs"),
        _group("Prepaids, prorations and escrows", prepaid_rows, "Total estimated prepaids"),
        _group("Credits", credit_rows, "Total estimated credits"),
    ]
    monthly_total: Decimal | None = None
    if rate_was_entered:
        upfront_fee = _buyer_upfront_finance_fee(loan_type, down_percent, loan_amount)
        monthly_pi = _monthly_payment(loan_amount + upfront_fee, interest_percent, term)
        monthly_pmi = _buyer_pmi(loan_type, down_percent, term, loan_amount)
        monthly_tax = annual_taxes / Decimal("12") if escrow == "yes" else ZERO
        monthly_insurance = annual_insurance / Decimal("12") if escrow == "yes" else ZERO
        monthly_association = association_dues / Decimal("12")
        monthly_rows = [
            ("Principal and interest", monthly_pi),
            ("Property tax escrow", monthly_tax),
            ("Homeowner's insurance escrow", monthly_insurance),
            ("Estimated mortgage insurance", monthly_pmi),
            ("Association fees", monthly_association),
        ]
        monthly_total = sum((amount for _, amount in monthly_rows), ZERO)
        groups.append(_group("Estimated monthly payment", monthly_rows, "Total estimated monthly payment"))
    header = _header(data, "buyer", "Purchaser(s)")
    header["tax_schedule"] = "Douglas or Sarpy" if county == "douglas_sarpy" else "All other counties"
    return {
        "scenario": "buyer",
        "header": header,
        "summary": [
            {"label": "Purchase price", "amount": _money(price)},
            {"label": "Down payment", "amount": _money(down_payment)},
            {"label": "Estimated loan amount", "amount": _money(loan_amount)},
        ],
        "groups": groups,
        "primary": {"label": "Estimated cash needed to close", "amount": _money(cash_needed)},
        "secondary": (
            {"label": "Estimated monthly payment", "amount": _money(monthly_total)}
            if monthly_total is not None
            else None
        ),
        "assumption": (
            f"Title insurance and fee assumptions are from the {WORKBOOK_REVISION} workbook."
            if monthly_total is not None
            else f"Title insurance and fee assumptions are from the {WORKBOOK_REVISION} workbook. Monthly payment is not shown because no interest rate was entered."
        ),
    }


def _seller_tax_proration(annual_taxes: Decimal, closing_date: date, county: str) -> tuple[Decimal, Decimal]:
    """Return (seller debit, seller credit) using the source workbook's tax rules."""
    month = closing_date.month
    if county == "all_others":
        months = _buyer_tax_credit_months(month)
        return annual_taxes / Decimal("12") * months, ZERO

    elapsed_days = Decimal((month - 1) * 30 + closing_date.day)
    if month <= 3:
        proration = annual_taxes / Decimal("365") * elapsed_days
    elif month <= 6:
        proration = annual_taxes / Decimal("365") * (elapsed_days - Decimal("180"))
    else:
        proration = annual_taxes / Decimal("365") * (elapsed_days - Decimal("360"))
    return max(proration, ZERO), max(-proration, ZERO)


def calculate_seller(data: dict[str, Any]) -> dict[str, Any]:
    closing_date = _date(data)
    _validate_status(data)
    county = _county(data)
    price = _number(data, "selling_price", "Selling price")
    if price <= ZERO:
        raise ValueError("Enter a selling price greater than zero.")
    annual_taxes = _number(data, "annual_taxes", "Annual property taxes")
    commission_percent = _number(data, "commission_percent", "Commission", Decimal("4"), Decimal("100"))
    commission = price * commission_percent / Decimal("100")
    first_payoff = _number(data, "first_mortgage_payoff", "First mortgage payoff")
    second_payoff = _number(data, "second_mortgage_payoff", "Second mortgage payoff")
    third_payoff = _number(data, "third_mortgage_payoff", "Third mortgage payoff")
    seller_paid_costs = _number(data, "seller_paid_costs", "Seller-paid costs for buyer")
    home_warranty = _number(data, "home_warranty", "Seller-paid home warranty")
    miscellaneous = _number(data, "miscellaneous", "Other miscellaneous costs")
    tax_debit, tax_credit = _seller_tax_proration(annual_taxes, closing_date, county)

    credit_rows = [
        ("Selling price", price),
        ("Tax proration credit to seller", tax_credit),
    ]
    debit_rows = [
        ("Tax proration due", tax_debit),
        ("1st mortgage payoff balance", first_payoff),
        ("2nd mortgage payoff balance", second_payoff),
        ("3rd mortgage payoff balance", third_payoff),
        ("Title document preparation", Decimal("50")),
        ("Escrow closing fee", Decimal("325")),
        ("Mortgage release tracking fee", Decimal("15")),
        ("Title insurance (seller half)", _title_half(price)),
        ("State documentary stamp tax", price / THOUSAND * Decimal("2.25")),
        ("Fee for professional services", commission),
        ("Home warranty (seller paid)", home_warranty),
        ("Seller-paid closing costs for buyer", seller_paid_costs),
        ("Other miscellaneous", miscellaneous),
    ]
    total_credits = sum((amount for _, amount in credit_rows), ZERO)
    total_debits = sum((amount for _, amount in debit_rows), ZERO)
    net_proceeds = total_credits - total_debits
    header = _header(data, "seller", "Seller(s)")
    header["tax_schedule"] = "Douglas or Sarpy" if county == "douglas_sarpy" else "All other counties"
    return {
        "scenario": "seller",
        "header": header,
        "summary": [{"label": "Selling price", "amount": _money(price)}],
        "groups": [
            _group("Estimated credits", credit_rows, "Total estimated credits"),
            _group("Estimated debits", debit_rows, "Total estimated debits"),
        ],
        "primary": {"label": "Net estimated proceeds of sale", "amount": _money(net_proceeds)},
        "secondary": None,
        "assumption": f"Title, documentary tax and fee assumptions are from the {WORKBOOK_REVISION} workbook.",
    }


def calculate_cash_buyer(data: dict[str, Any]) -> dict[str, Any]:
    closing_date = _date(data)
    _validate_status(data)
    price = _number(data, "purchase_price", "Purchase price")
    if price <= ZERO:
        raise ValueError("Enter a purchase price greater than zero.")
    annual_taxes = _number(data, "annual_taxes", "Annual property taxes")
    broker_fee = _number(data, "broker_admin_fee", "Broker administration fee", Decimal("425"))
    earnest_deposit = _number(data, "earnest_deposit", "Earnest deposit")
    seller_paid_costs = _number(data, "seller_paid_costs", "Seller-paid costs")
    home_warranty = _number(data, "home_warranty", "Buyer-paid home warranty")
    inspection = _number(data, "home_inspection", "Home inspection")
    radon = _number(data, "radon_inspection", "Radon inspection")
    title_fee = _title_half(price)

    closing_cost_rows = [
        ("Real estate broker administration fee", broker_fee),
        ("Title and escrow closing fee", Decimal("325")),
        ("Endorsements", Decimal("75")),
        ("Expanded title insurance (buyer half)", title_fee),
        ("Incoming wire fee", Decimal("4.5")),
        ("Recording fee", Decimal("16")),
        ("Plot plan", Decimal("85")),
        ("Home inspection", inspection),
        ("Radon inspection", radon),
        ("Termite inspection", Decimal("85")),
        ("Home warranty (buyer paid)", home_warranty),
    ]
    closing_costs = sum((amount for _, amount in closing_cost_rows), ZERO)
    tax_proration = annual_taxes / Decimal("12") * _cash_tax_proration_months(closing_date.month)
    tax_rows = [("Estimated tax proration to seller", tax_proration)]
    credits_rows = [
        ("Earnest money deposit", earnest_deposit),
        ("Seller-paid costs", seller_paid_costs),
    ]
    total_credits = sum((amount for _, amount in credits_rows), ZERO)
    cash_needed = price + closing_costs + tax_proration - total_credits

    return {
        "scenario": "cash",
        "header": _header(data, "cash", "Purchaser(s)"),
        "summary": [
            {"label": "Purchase price", "amount": _money(price)},
            {"label": "Cash down payment", "amount": _money(price)},
        ],
        "groups": [
            _group("Estimated closing costs", closing_cost_rows, "Total estimated closing costs"),
            _group("Tax prorations", tax_rows, "Total estimated tax prorations"),
            _group("Credits", credits_rows, "Total estimated credits"),
        ],
        "primary": {"label": "Estimated cash needed to close", "amount": _money(cash_needed)},
        "secondary": None,
        "assumption": f"Title and fee assumptions are from the {WORKBOOK_REVISION} workbook.",
    }


def calculate_estimate(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("The estimate request must be a JSON object.")
    scenario = str(data.get("scenario", "buyer")).strip().lower()
    if scenario == "buyer":
        return calculate_buyer(data)
    if scenario == "seller":
        return calculate_seller(data)
    if scenario == "cash":
        return calculate_cash_buyer(data)
    raise ValueError("Choose buyer, seller, or cash-buyer estimate.")
