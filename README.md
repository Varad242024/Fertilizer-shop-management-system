# Fertilizer Shop Management System

Flask + SQLite + HTML/CSS/JavaScript + ReportLab. Green-and-white UI.
Modules: first-run admin registration and login, inventory (bag and loose
products), billing with PDF invoices, sales history, dashboard.

## Setup and run (Windows, PowerShell or Command Prompt)

Requires Python 3.10 or newer (tick "Add Python to PATH" when installing).

1. Open a terminal in the project folder (the one containing `app.py`).
2. Create and activate a virtual environment:

       python -m venv venv
       venv\Scripts\activate

   (PowerShell: if activation is blocked, run
   `Set-ExecutionPolicy -Scope Process Bypass` first.)
3. Install dependencies:

       pip install -r requirements.txt

4. Start the app:

       python app.py

5. Open http://127.0.0.1:5000 in your browser.

The database file `shop.db` is created automatically on first start.

## First use

1. On first launch you are sent to **Create admin account**. Choose a
   username (3-30 letters/digits/`_.-`) and a password (min 8 characters).
2. After registering you are redirected to **Login**. Log in to reach the dashboard.
3. Once the first admin exists, `/auth/register` is closed for everyone.
   There is no default password. All pages except login require authentication.

## Using the app

- **Inventory**: add/edit/delete products. *Bag* products are counted in whole
  bags (bag weight in kg is stored); *loose* products are counted in kg
  (up to 3 decimals). Use the stock form to add, remove or set stock.
  Low-stock alerts use each product's alert level. A product that appears in
  past sales is deactivated instead of deleted, so old bills stay intact.
- **Billing**: pick a product, enter quantity, add to bill, set discount and
  payment method, then Generate Bill. Prices come from the database; stock is
  deducted in the same transaction; insufficient stock blocks the sale.
  Bill numbers look like `INV-YYYYMMDD-00001` and are unique.
- **Sales History**: search by bill number, customer name or phone; open a bill
  or view/download its PDF.

## Configuration (optional environment variables)

`SECRET_KEY`, `SHOP_NAME`, `SHOP_ADDRESS`, `SHOP_PHONE`, `SHOP_GSTIN`,
`SALES_TAX_PERCENT` (e.g. `5` for 5% tax; default `0`).
Set a real `SECRET_KEY` before real use, e.g. in Command Prompt:
`set SECRET_KEY=some-long-random-text` before `python app.py`.

## Tests

    python -m unittest discover -s tests -v

Tests use a temporary database; your `shop.db` is never touched.

## Resetting

Stop the app and delete `shop.db` to start over (the registration page returns).
