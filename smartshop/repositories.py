from .db import get_db


def products(search="", category=""):
    sql = "SELECT * FROM products WHERE (name LIKE ? OR description LIKE ?)"
    params = [f"%{search}%", f"%{search}%"]
    if category:
        sql += " AND category = ?"
        params.append(category)
    return get_db().execute(sql + " ORDER BY id", params).fetchall()


def product(product_id):
    return get_db().execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()


def user_by_email(email):
    return get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def order_totals(items):
    from .services import calculate_totals
    return calculate_totals(items)
