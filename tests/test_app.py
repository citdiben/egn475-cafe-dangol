
from conftest import login
from db import get_db


def test_home_page_loads(client):
    response = client.get("/")

    assert response.status_code == 200


def test_menu_page_loads(client):
    response = client.get("/menu")

    assert response.status_code == 200


def test_customer_can_place_order(client, app):
    login(client, "ana")

    response = client.post(
        "/order/new",
        data={
            "customer_name": "Ana",
            "item_id": 1,
            "quantity": 2,
        },
    )

    assert response.status_code == 302

    with app.app_context():
        database = get_db()
        order = database.execute(
            "SELECT id, customer_name FROM orders WHERE customer_name = ?",
            ("Ana",),
        ).fetchone()
        assert order is not None

        order_item = database.execute(
            """
            SELECT menu_item_id, quantity
            FROM order_items
            WHERE order_id = ?
            """,
            (order["id"],),
        ).fetchone()

    assert order_item is not None
    assert order_item["menu_item_id"] == 1
    assert order_item["quantity"] == 2


def test_placing_order_redirects_to_confirmation(client):
    login(client, "ana")

    response = client.post(
        "/order/new",
        data={
            "customer_name": "Ana",
            "item_id": 1,
            "quantity": 1,
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"].startswith(
        "/orders/"
    )
    assert response.headers["Location"].endswith(
        "/confirmation"
    )


def test_staff_can_open_kitchen(client):
    login(client, "staff", password="Staff123!")

    response = client.get("/kitchen")

    assert response.status_code == 200

# EDGE CASE (mine): A customer name containing only spaces
# should be rejected after stripping whitespace.
def test_blank_customer_name_rejected(client):
    login(client, "ana")

    response = client.post(
        "/order/new",
        data={
            "customer_name": "   ",
            "item_id": 1,
            "quantity": 1
        }
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/order/new")


# EDGE CASE (mine): Quantity zero must not create an order.
def test_zero_quantity_rejected(client):
    login(client, "ana")

    response = client.post(
        "/order/new",
        data={
            "customer_name": "Ana",
            "item_id": 1,
            "quantity": 0
        }
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/order/new")


# EDGE CASE (mine): A customer must not access the staff kitchen.
def test_customer_cannot_open_kitchen(client):
    login(client, "ana")

    response = client.get("/kitchen")

    assert response.status_code == 403


# EDGE CASE (mine): A logged-out visitor must not place an order.
def test_logged_out_user_cannot_place_order(client):
    response = client.post(
        "/order/new",
        data={
            "customer_name": "Guest",
            "item_id": 1,
            "quantity": 1
        }
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
