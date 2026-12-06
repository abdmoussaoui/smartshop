import pytest
from werkzeug.security import check_password_hash
from smartshop import create_app
from smartshop.db import get_db
from smartshop.services import calculate_totals


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "SECRET_KEY": "test-only-key", "DATABASE": str(tmp_path / "test.sqlite")})


@pytest.fixture
def client(app):
    return app.test_client()


def post(client, url, **data):
    with client.session_transaction() as session:
        session["csrf_token"] = "test-token"
    return client.post(url, data={"csrf_token": "test-token", **data}, follow_redirects=True)


def register_login(client):
    post(client, "/inscription", name="Alice", email="alice@example.com", password="password123")
    return post(client, "/connexion", email="alice@example.com", password="password123")


def test_catalogue_search_and_category(client):
    assert client.get("/").status_code == 200
    response = client.get("/catalogue?q=Horizon&categorie=Audio")
    assert "Casque Horizon" in response.text
    assert "Lampe Halo" not in response.text
    assert "Aucun produit" in client.get("/catalogue?q=inexistant").text


def test_registration_auth_and_access(app, client):
    assert client.get("/admin").status_code == 302
    assert "Compte cr??" in post(client, "/inscription", name="Alice", email="ALICE@example.com", password="password123").text
    with app.app_context():
        user = get_db().execute("SELECT * FROM users WHERE email = ?", ("alice@example.com",)).fetchone()
        assert user["password_hash"] != "password123"
        assert check_password_hash(user["password_hash"], "password123")
    assert "d?j? utilis?e" in post(client, "/inscription", name="Alice", email="alice@example.com", password="password123").text
    assert "Identifiants incorrects" in post(client, "/connexion", email="alice@example.com", password="wrongpass").text
    post(client, "/connexion", email="alice@example.com", password="password123")
    assert client.get("/admin").status_code == 403
    assert client.post("/deconnexion").status_code == 400


def test_discount():
    assert calculate_totals([{"product": {"price": 199999}, "quantity": 1}]).discount == 0
    totals = calculate_totals([{"product": {"price": 100000}, "quantity": 2}])
    assert (totals.subtotal, totals.discount, totals.total) == (200000, 20000, 180000)


def test_cart_checkout_and_stock(app, client):
    post(client, "/panier/ajouter/1")
    register_login(client)
    assert "Casque Horizon" in client.get("/panier").text
    post(client, "/panier/modifier/1", quantity="2")
    assert "Commande n?1 confirm?e" in post(client, "/commander").text
    assert "Casque Horizon ? 2" in client.get("/commandes").text
    with app.app_context():
        db = get_db()
        assert db.execute("SELECT stock FROM products WHERE id = 1").fetchone()[0] == 16
        assert db.execute("SELECT total FROM orders").fetchone()[0] == 178000
    assert "Votre panier attend" in client.get("/panier").text


def test_stock_conflict_rolls_back(app, client):
    register_login(client)
    post(client, "/panier/ajouter/1")
    post(client, "/panier/ajouter/2")
    with app.app_context():
        db = get_db()
        db.execute("UPDATE products SET stock = 0 WHERE id = 2")
        db.commit()
    assert "Stock insuffisant" in post(client, "/commander").text
    with app.app_context():
        db = get_db()
        assert db.execute("SELECT stock FROM products WHERE id = 1").fetchone()[0] == 18
        assert db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0


def test_admin_stock_and_order_privacy(app, client):
    register_login(client)
    post(client, "/panier/ajouter/1")
    post(client, "/commander")
    with app.app_context():
        admin_id = get_db().execute("SELECT id FROM users WHERE is_admin = 1").fetchone()[0]
    with client.session_transaction() as session:
        session["user_id"] = admin_id
    assert "Alice" in client.get("/admin").text
    assert "Casque Horizon" not in client.get("/commandes").text
    assert "Stock mis ? jour" in post(client, "/admin/stock/1", stock="42").text
    with app.app_context():
        assert get_db().execute("SELECT stock FROM products WHERE id = 1").fetchone()[0] == 42
