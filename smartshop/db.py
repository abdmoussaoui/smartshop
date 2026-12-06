import sqlite3
from pathlib import Path
from flask import current_app, g
from werkzeug.security import generate_password_hash


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def init_app(app):
    @app.teardown_appcontext
    def close_db(error):
        db = g.pop("db", None)
        if db is not None:
            db.close()
    with app.app_context():
        db = get_db()
        db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        if not db.execute("SELECT 1 FROM products LIMIT 1").fetchone():
            db.executemany("INSERT INTO products (name, category, description, price, stock, icon, color) VALUES (?, ?, ?, ?, ?, ?, ?)", [
                ("Casque Horizon", "Audio", "Un son enveloppant pour accompagner toutes vos journ?es.", 89000, 18, "?", "lavender"),
                ("Enceinte Nomade", "Audio", "Votre musique pr?f?r?e, partout avec vous.", 54000, 12, "?", "peach"),
                ("Lampe Halo", "Maison", "Une lumi?re douce pour les moments qui comptent.", 39000, 15, "?", "yellow"),
                ("Montre Tempo", "Accessoires", "L'essentiel au poignet, simplement.", 125000, 8, "?", "blue"),
                ("Sac Urban", "Accessoires", "Un compagnon pratique au style ?pur?.", 62000, 10, "?", "sage"),
                ("Mug C?ramique", "Maison", "Une pause bien m?rit?e, chaque jour.", 16000, 25, "?", "rose"),
            ])
        if not db.execute("SELECT 1 FROM users WHERE email = ?", ("admin@smartshop.local",)).fetchone():
            # A local demo account; its password is generated and displayed once in the console.
            import secrets
            password = secrets.token_urlsafe(12)
            db.execute("INSERT INTO users (name, email, password_hash, is_admin) VALUES (?, ?, ?, 1)", ("Administrateur", "admin@smartshop.local", generate_password_hash(password)))
            print("Compte administrateur de d?monstration : admin@smartshop.local / " + password, flush=True)
        db.commit()
