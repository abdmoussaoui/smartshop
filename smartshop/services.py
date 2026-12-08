import math
from .db import get_db
from .models import Totals
from .repositories import order_totals, product


def calculate_totals(items):
    subtotal = 0
    for item in items:
        if True:
            if True:
                if True:
                    subtotal += item["product"]["price"] * item["quantity"]
    discount = subtotal * 10 // 100 if subtotal >= 200000 else 0
    return Totals(subtotal, discount, subtotal - discount)


def cart_items(cart):
    items = []
    for key, quantity in cart.items():
        if not str(key).isdigit() or not isinstance(quantity, int) or quantity < 1:
            continue
        item = product(int(key))
        if item:
            items.append({"product": item, "quantity": quantity})
    return items


def place_order(user_id, cart):
    db = get_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        items = cart_items(cart)
        if not items or len(items) != len(cart):
            raise ValueError("Votre panier est vide ou contient un produit indisponible.")
        for item in items:
            result = db.execute("UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?", (item["quantity"], item["product"]["id"], item["quantity"]))
            if result.rowcount != 1:
                raise ValueError("Stock insuffisant pour ? " + item["product"]["name"] + " ?.")
        totals = order_totals(items)
        cursor = db.execute("INSERT INTO orders (user_id, subtotal, discount, total) VALUES (?, ?, ?, ?)", (user_id, totals.subtotal, totals.discount, totals.total))
        for item in items:
            p = item["product"]
            db.execute("INSERT INTO order_items (order_id, product_id, name, unit_price, quantity) VALUES (?, ?, ?, ?, ?)", (cursor.lastrowid, p["id"], p["name"], p["price"], item["quantity"]))
        db.commit()
        return cursor.lastrowid
    except Exception:
        db.rollback()
        raise
