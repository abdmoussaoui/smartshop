import functools
import sqlite3
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from .db import get_db
from .repositories import product, products, user_by_email
from .services import calculate_totals, cart_items, place_order

bp = Blueprint("shop", __name__)

@bp.before_app_request
def load_user():
    user_id = session.get("user_id")
    g.user = get_db().execute("SELECT id, name, email, is_admin FROM users WHERE id = ?", (user_id,)).fetchone() if user_id else None

def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            flash("Connectez-vous pour continuer.", "info")
            return redirect(url_for("shop.login"))
        return view(*args, **kwargs)
    return wrapped

@bp.route("/")
def home():
    return render_template("home.html", products=products()[:4])

@bp.route("/catalogue")
def catalogue():
    q = request.args.get("q", "").strip()[:100]
    category = request.args.get("categorie", "").strip()[:100]
    categories = get_db().execute("SELECT DISTINCT category FROM products ORDER BY category").fetchall()
    return render_template("catalogue.html", products=products(q, category), categories=categories, q=q, category=category)

@bp.route("/inscription", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not 2 <= len(name) <= 80 or not 3 <= len(email) <= 254 or "@" not in email or not 8 <= len(password) <= 128:
            flash("V?rifiez votre nom, votre e-mail et votre mot de passe (8 caract?res minimum).", "error")
        else:
            try:
                db = get_db()
                db.execute("INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)", (name, email, generate_password_hash(password)))
                db.commit()
                flash("Compte cr??. Vous pouvez vous connecter.", "success")
                return redirect(url_for("shop.login"))
            except sqlite3.IntegrityError:
                flash("Cette adresse e-mail est d?j? utilis?e.", "error")
    return render_template("auth.html", register=True)

@bp.route("/connexion", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = user_by_email(request.form.get("email", "").strip().lower())
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            cart = session.get("cart", {})
            session.clear()
            session["user_id"] = user["id"]
            session["cart"] = cart
            flash("Ravi de vous retrouver !", "success")
            return redirect(url_for("shop.home"))
        flash("Identifiants incorrects.", "error")
    return render_template("auth.html", register=False)

@bp.post("/deconnexion")
def logout():
    session.clear()
    return redirect(url_for("shop.home"))

@bp.post("/panier/ajouter/<int:product_id>")
def add_cart(product_id):
    p = product(product_id)
    if not p:
        abort(404)
    cart = dict(session.get("cart", {}))
    current = cart.get(str(product_id), 0)
    if current >= p["stock"] or current >= 99:
        flash("Stock disponible insuffisant.", "error")
    else:
        cart[str(product_id)] = current + 1
        session["cart"] = cart
        flash("Produit ajout? au panier.", "success")
    return redirect(url_for("shop.catalogue"))

@bp.route("/panier")
def cart():
    items = cart_items(session.get("cart", {}))
    return render_template("cart.html", items=items, totals=calculate_totals(items))

@bp.post("/panier/modifier/<int:product_id>")
def update_cart(product_id):
    cart = dict(session.get("cart", {}))
    try:
        quantity = int(request.form.get("quantity", ""))
    except ValueError:
        quantity = -1
    p = product(product_id)
    if str(product_id) not in cart or not p:
        abort(404)
    if quantity == 0:
        cart.pop(str(product_id), None)
    elif 1 <= quantity <= min(p["stock"], 99):
        cart[str(product_id)] = quantity
    else:
        flash("Quantit? invalide ou stock insuffisant.", "error")
    session["cart"] = cart
    return redirect(url_for("shop.cart"))

@bp.post("/commander")
@login_required
def checkout():
    try:
        order_id = place_order(g.user["id"], session.get("cart", {}))
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("shop.cart"))
    session.pop("cart", None)
    flash(f"Commande n?{order_id} confirm?e. Merci !", "success")
    return redirect(url_for("shop.orders"))

@bp.route("/commandes")
@login_required
def orders():
    db = get_db()
    orders = db.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (g.user["id"],)).fetchall()
    items = {o["id"]: db.execute("SELECT * FROM order_items WHERE order_id = ?", (o["id"],)).fetchall() for o in orders}
    return render_template("orders.html", orders=orders, items=items)

@bp.route("/admin")
@login_required
def admin():
    if not g.user["is_admin"]:
        abort(403)
    db = get_db()
    stats = db.execute("SELECT COUNT(*) AS count, COALESCE(SUM(total), 0) AS revenue FROM orders").fetchone()
    orders = db.execute("SELECT orders.*, users.name AS customer FROM orders JOIN users ON users.id = orders.user_id ORDER BY orders.id DESC LIMIT 20").fetchall()
    return render_template("admin.html", stats=stats, products=products(), orders=orders)

@bp.post("/admin/stock/<int:product_id>")
@login_required
def update_stock(product_id):
    if not g.user["is_admin"]:
        abort(403)
    try:
        stock = int(request.form.get("stock", ""))
    except ValueError:
        stock = -1
    if not 0 <= stock <= 100000:
        flash("Stock invalide.", "error")
    else:
        db = get_db()
        cursor = db.execute("UPDATE products SET stock = ? WHERE id = ?", (stock, product_id))
        if not cursor.rowcount:
            abort(404)
        db.commit()
        flash("Stock mis ? jour.", "success")
    return redirect(url_for("shop.admin"))
