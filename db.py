import sqlite3

import click
from flask import current_app, g

# users: owned by the Login module.
# products: owned by the Inventory module.
# sales / sale_items: owned by the Billing & Sales module. Older databases that
# only have the minimal tables are upgraded in place by _migrate() below.
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    full_name     TEXT    NOT NULL DEFAULT '',
    role          TEXT    NOT NULL DEFAULT 'staff' CHECK (role IN ('admin', 'staff')),
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login    TEXT
);

-- Owned by Product & Inventory module.
-- bag   : unit='bag', stock/price counted per bag (whole numbers), bag_weight_kg set
-- loose : unit='kg',  stock/price counted per kilogram (decimals), bag_weight_kg NULL
CREATE TABLE IF NOT EXISTS products (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    name                TEXT NOT NULL UNIQUE COLLATE NOCASE,
    category            TEXT,
    product_type        TEXT NOT NULL CHECK (product_type IN ('bag', 'loose')),
    unit                TEXT NOT NULL CHECK (unit IN ('bag', 'kg')),
    bag_weight_kg       REAL CHECK (bag_weight_kg IS NULL OR bag_weight_kg > 0),
    price               REAL NOT NULL CHECK (price >= 0),
    stock_quantity      REAL NOT NULL DEFAULT 0 CHECK (stock_quantity >= 0),
    low_stock_threshold REAL NOT NULL DEFAULT 0 CHECK (low_stock_threshold >= 0),
    is_active           INTEGER NOT NULL DEFAULT 1,
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sales (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    bill_no        TEXT,
    customer_name  TEXT NOT NULL DEFAULT 'Walk-in Customer',
    customer_phone TEXT,
    subtotal       REAL NOT NULL DEFAULT 0,
    discount       REAL NOT NULL DEFAULT 0,
    tax            REAL NOT NULL DEFAULT 0,
    total_amount   REAL NOT NULL DEFAULT 0,   -- grand total of the bill
    payment_method TEXT NOT NULL DEFAULT 'Cash',
    created_by     INTEGER REFERENCES users(id),
    created_at     TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS sale_items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id      INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
    product_id   INTEGER NOT NULL REFERENCES products(id),
    product_name TEXT,                           -- snapshot: old bills never change
    unit         TEXT,                           -- snapshot: 'bag' or 'kg'
    quantity     REAL NOT NULL CHECK (quantity > 0),  -- bags or kg, per unit
    unit_price   REAL NOT NULL,
    subtotal     REAL NOT NULL                   -- line total
);
"""


def get_db():
    """Open a database connection (one per request) and reuse it."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row  # lets us read columns by name
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    """Close the connection when the request ends."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


# Columns added by the Billing & Sales module to databases created before it
# existed. (column, definition) - appended with ALTER TABLE only if missing.
_SALES_COLUMNS = [
    ("bill_no", "TEXT"),
    ("customer_phone", "TEXT"),
    ("subtotal", "REAL NOT NULL DEFAULT 0"),
    ("discount", "REAL NOT NULL DEFAULT 0"),
    ("tax", "REAL NOT NULL DEFAULT 0"),
    ("payment_method", "TEXT NOT NULL DEFAULT 'Cash'"),
]
_SALE_ITEMS_COLUMNS = [
    ("product_name", "TEXT"),
    ("unit", "TEXT"),
]


def _columns(conn, table):
    return {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}


def _migrate(conn):
    """Upgrade an existing database in place. Never drops or rewrites user,
    product or sale data; safe to run on every start."""
    have = _columns(conn, "sales")
    for name, definition in _SALES_COLUMNS:
        if name not in have:
            conn.execute(f"ALTER TABLE sales ADD COLUMN {name} {definition}")
    have = _columns(conn, "sale_items")
    for name, definition in _SALE_ITEMS_COLUMNS:
        if name not in have:
            conn.execute(f"ALTER TABLE sale_items ADD COLUMN {name} {definition}")

    # Give any pre-existing sale a bill number and fill item snapshots.
    conn.execute(
        "UPDATE sales SET bill_no = 'INV-' || strftime('%Y%m%d', created_at) || '-' "
        "|| printf('%05d', id) WHERE bill_no IS NULL")
    conn.execute(
        "UPDATE sale_items SET "
        "product_name = COALESCE(product_name, (SELECT name FROM products "
        "WHERE products.id = sale_items.product_id)), "
        "unit = COALESCE(unit, (SELECT unit FROM products "
        "WHERE products.id = sale_items.product_id)) "
        "WHERE product_name IS NULL OR unit IS NULL")

    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_sales_bill_no ON sales(bill_no)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sales_created ON sales(created_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sale_items_product ON sale_items(product_id)")


def init_db():
    """Create all tables (safe to run repeatedly)."""
    conn = get_db()
    conn.executescript(SCHEMA)
    _migrate(conn)
    conn.commit()


@click.command("init-db")
def init_db_command():
    """Create the database tables (the admin registers in the browser)."""
    init_db()
    click.echo("Database initialised.")


def init_app(app):
    """Close the database after each request, create tables, add CLI command."""
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    with app.app_context():
        init_db()
