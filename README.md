# Buyer & Seller Cost Estimate

A local-first browser app for preparing printable buyer, cash-buyer, and seller cost estimates. The calculations are translated from `Buyers-Sellers Cost Worksheet - Outside Counties - updated 4.10.25.xlsm`.

## Run it

With Python 3.12 or newer:

```sh
PYTHONPATH=src python -m buyer_seller_cost_worksheet
```

Or install the project and use its command:

```sh
uv sync
uv run buyer-seller-cost-worksheet
```

The app opens at `http://127.0.0.1:8765`. Keep the terminal open while using it; press `Ctrl+C` there to stop the app. If the default port is in use, choose another one with `--port`, for example:

```sh
uv run buyer-seller-cost-worksheet --port 8766
```

To start without opening a browser automatically, add `--no-browser`.

## Privacy and deployment

The server binds only to `127.0.0.1`, so it is available only on the computer running it. Estimate inputs are sent to that local process for calculation, are not logged or saved by the app, and are not sent to a third-party service. The form also does not persist drafts in browser storage. Printing uses the browser's normal print dialog.

This first version is intentionally local and dependency-free. It can later be hosted for shared agent access or packaged as a desktop app, but either choice needs a separate decision about access control, updates, and whether estimate data should ever be saved.

## Estimate types

- **Financed buyer:** closing costs, prepaids, deposits/credits, cash needed to close, and an estimated monthly payment.
- **Cash buyer:** closing costs, tax proration, credits, and cash needed to close.
- **Seller:** estimated credits, taxes, sale costs, mortgage payoffs, and net proceeds.

The county selector uses the source workbook's two groups: **Douglas or Sarpy** and **All other counties**. Annual property taxes are entered by the agent; the app does not look up current tax bills.

## Important assumptions to review before customer use

This is an estimate tool, not a lender quote, title commitment, closing disclosure, or guarantee. The source workbook's static fee and title-insurance tables are dated April 10, 2025. Confirm that they are still approved and current before using the app with customers. Defaults are kept in `src/buyer_seller_cost_worksheet/calculations.py` for review and updates.

A few source-workbook inconsistencies are handled deliberately:

- The cash-buyer sheet contains a broken `#REF!` loan-proceeds formula. The app treats this scenario as all-cash and omits that invalid loan credit.
- The buyer print sheet links the appraisal line to the loan-type fee ($450 conventional, $500 FHA, $425 VA), even though a separate hidden input helper contains a $760 jumbo value. This version follows the visible print-sheet formula; confirm which appraisal treatment is intended.
- PMI is calculated from the rate brackets shown in the hidden workbook schedule, rather than its exact-match helper cells. The listed bracket rates are applied once, avoiding gaps/double-counting when a down payment falls on a range boundary.
- The county tax escrow and proration month tables are preserved from the workbook. They are unusual and should be reviewed by the brokerage/title provider before these calculations are treated as authoritative.

The app intentionally shows an estimate disclaimer on both screen and print output. Final amounts are determined by the lender, title provider, and closing documents.

## Tests

Run the calculation and local-server tests with:

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```
