from datetime import datetime

from flask import Flask, render_template
from config import Config
import db
from blueprints.auth.routes import auth_bp, init_auth, login_required
from blueprints.inventory.routes import inventory_bp, fmt_qty
from blueprints.sales.routes import sales_bp


def create_app():
    app = Flask(__name__, static_folder="static/static")
    app.config.from_object(Config)

    db.init_app(app)

    # Authentication: loads the logged-in user on every request and
    # protects every route except the login page and static files.
    init_auth(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(sales_bp)

    @app.route("/")
    @login_required
    def dashboard():
        # Everything below comes from the shared database. Customers are not
        # stored as separate records, so instead of a made-up customer count
        # the dashboard shows the real number of bills recorded.
        conn = db.get_db()
        product_counts = conn.execute(
            """SELECT COUNT(*) AS total,
                      COALESCE(SUM(stock_quantity <= low_stock_threshold), 0) AS low
                 FROM products WHERE is_active = 1"""
        ).fetchone()
        today = conn.execute(
            """SELECT COUNT(*) AS bills, COALESCE(SUM(total_amount), 0) AS amount
                 FROM sales WHERE date(created_at) = date('now', 'localtime')"""
        ).fetchone()
        overall = conn.execute(
            "SELECT COUNT(*) AS bills, COALESCE(SUM(total_amount), 0) AS amount FROM sales"
        ).fetchone()
        stats = {
            "total_products": product_counts["total"],
            "low_stock": product_counts["low"],
            "todays_sales": f"{today['amount']:,.2f}",
            "todays_bills": today["bills"],
            "total_bills": overall["bills"],
            "total_revenue": f"{overall['amount']:,.2f}",
        }

        recent_sales = []
        for r in conn.execute(
                """SELECT bill_no, customer_name, total_amount, created_at
                     FROM sales ORDER BY id DESC LIMIT 5"""):
            try:
                when = datetime.strptime(r["created_at"], "%Y-%m-%d %H:%M:%S")
                date_text = when.strftime("%d %b %Y")
            except (TypeError, ValueError):
                date_text = r["created_at"] or ""
            recent_sales.append({
                "bill_no": r["bill_no"], "customer": r["customer_name"],
                "amount": f"{r['total_amount']:,.2f}", "date": date_text,
            })
        low_stock_items = [
            {"name": r["name"], "stock": fmt_qty(r["stock_quantity"], r["unit"]), "unit": ""}
            for r in conn.execute(
                """SELECT name, unit, stock_quantity FROM products
                    WHERE is_active = 1 AND stock_quantity <= low_stock_threshold
                    ORDER BY stock_quantity LIMIT 10""")
        ]

        return render_template(
            "dashboard.html",
            stats=stats,
            recent_sales=recent_sales,
            low_stock_items=low_stock_items,
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True, ssl_context="adhoc")