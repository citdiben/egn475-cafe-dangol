import sqlite3
import os
import functools
import db

from flask import (
    Flask, render_template, abort, request,
    redirect, url_for, flash, session, g
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")
app.config["DATABASE"] = os.path.join(
    app.instance_path, "cafe.sqlite"
)

os.makedirs(app.instance_path, exist_ok=True)

db.init_app(app)

# Customer registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username:
            flash("Username is required.")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.")
            return render_template("register.html")

        database = db.get_db()

        try:
            database.execute(
                """
                INSERT INTO users (username, password_hash, role)
                VALUES (?, ?, 'customer')
                """,
                (username, generate_password_hash(password))
            )
            database.commit()

        except sqlite3.IntegrityError:
            flash("That username is taken.")
            return render_template("register.html")

        flash("Registration successful! Please log in.")
        return redirect(url_for("login"))

    return render_template("register.html")


# User login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        database = db.get_db()

        user = database.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        if user is None or not check_password_hash(
            user["password_hash"], password
        ):
            flash("Incorrect username or password.")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]

        flash("You are now logged in!")
        return redirect(url_for("index"))

    return render_template("login.html")


# User logout
@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("index"))

ALLOWED_CATEGORIES = [
    "Drinks", "Sandwiches", "Bakery",
    "Breakfast", "Snacks"
]
ORDER_STATUS_FLOW = {
    "Received": "Preparing",
    "Preparing": "Ready",
    "Ready": "Picked Up"
}

# Load the currently logged-in user
@app.before_request
def load_logged_in_user():
    user_id = session.get("user_id")

    if user_id is None:
        g.user = None
    else:
        g.user = db.get_db().execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()


# Require users to log in
def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for("login"))

        return view(**kwargs)

    return wrapped_view


# Require staff access
def staff_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for("login"))

        if g.user["role"] != "staff":
            abort(403)

        return view(**kwargs)

    return wrapped_view




def validate_menu_item(name, category, price, description):
    errors = []

    if not name:
        errors.append("Menu item name is required.")

    if category not in ALLOWED_CATEGORIES:
        errors.append("Please select a valid category.")

    if price is None or price <= 0 or price > 50:
        errors.append("Price must be greater than $0 and no more than $50.")

    if len(description) > 200:
        errors.append("Description must be 200 characters or fewer.")

    return errors
# Sample menu items
SAMPLE_ITEMS = [
    {
        "id": 1,
        "name": "Cafe con Leche",
        "category": "Drinks",
        "price_cents": 350,
        "description": "Cuban coffee mixed with steamed milk."
    },
    {
        "id": 2,
        "name": "Cuban Sandwich",
        "category": "Sandwiches",
        "price_cents": 950,
        "description": "Roasted pork, ham, Swiss cheese, pickles, and mustard."
    },
    {
        "id": 3,
        "name": "Guava Pastry",
        "category": "Bakery",
        "price_cents": 300,
        "description": "Flaky pastry filled with sweet guava."
    },
    {
        "id": 4,
        "name": "Cuban Toast",
        "category": "Breakfast",
        "price_cents": 400,
        "description": "Toasted Cuban bread with butter."
    },
    {
        "id": 5,
        "name": "Chicken Empanada",
        "category": "Snacks",
        "price_cents": 425,
        "description": "Golden pastry filled with seasoned chicken."
    },
    {
        "id": 6,
        "name": "Mango Smoothie",
        "category": "Drinks",
        "price_cents": 550,
        "description": "Refreshing smoothie made with mango."
    }
]

# Sample kitchen orders
SAMPLE_KITCHEN_ORDERS = [
    {
        "order_id": 101,
        "customer": "Alex",
        "items": "Cuban Sandwich, Cafe con Leche",
        "status": "Preparing"
    },
    {
        "order_id": 102,
        "customer": "Maria",
        "items": "Guava Pastry, Mango Smoothie",
        "status": "Received"
    },
    {
        "order_id": 103,
        "customer": "David",
        "items": "Chicken Empanada",
        "status": "Ready"
    }
]

# Sample order history
SAMPLE_ORDERS = [
    {
        "order_id": 101,
        "customer": "Alex",
        "items": "Cuban Sandwich, Cafe con Leche",
        "total_cents": 1300,
        "status": "Preparing"
    },
    {
        "order_id": 102,
        "customer": "Maria",
        "items": "Guava Pastry, Mango Smoothie",
        "total_cents": 850,
        "status": "Received"
    },
    {
        "order_id": 103,
        "customer": "David",
        "items": "Chicken Empanada",
        "total_cents": 425,
        "status": "Ready"
    }
]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/menu")
def menu():
    database = db.get_db()

    items = database.execute(
        """
        SELECT id, name, category, price_cents, description
        FROM menu_items
        WHERE available = 1
        ORDER BY name
        """
    ).fetchall()

    return render_template("menu.html", items=items)

@app.route("/menu/<int:item_id>")
def item_detail(item_id):
    database = db.get_db()

    item = database.execute(
        "SELECT * FROM menu_items WHERE id = ?",
        (item_id,)
    ).fetchone()

    if item is None:
        abort(404)

    return render_template("item.html", item=item)


@app.route("/items/<int:item_id>/edit", methods=["GET", "POST"])
def edit_item(item_id):
    database = db.get_db()

    item = database.execute(
        "SELECT * FROM menu_items WHERE id = ?",
        (item_id,)
    ).fetchone()

    if item is None:
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", type=float)

        errors = validate_menu_item(
            name, category, price, description
        )

        if errors:
            return render_template(
                "edit_item.html",
                item=item,
                error=" ".join(errors),
                name=name,
                category=category,
                price=request.form.get("price", ""),
                description=description
            )

        database.execute(
            """
            UPDATE menu_items
            SET name = ?, category = ?, price_cents = ?, description = ?
            WHERE id = ?
            """,
            (name, category, round(price * 100), description, item_id)
        )

        database.commit()

        flash("Menu item updated successfully!")
        return redirect(url_for("menu"))

    return render_template("edit_item.html", item=item)

@app.route("/items/<int:item_id>/delete", methods=["POST"])
def delete_item(item_id):
    database = db.get_db()

    item = database.execute(
        "SELECT * FROM menu_items WHERE id = ?",
        (item_id,)
    ).fetchone()

    if item is None:
        abort(404)

    ordered_item = database.execute(
        "SELECT id FROM order_items WHERE menu_item_id = ?",
        (item_id,)
    ).fetchone()

    if ordered_item:
        database.execute(
            "UPDATE menu_items SET available = 0 WHERE id = ?",
            (item_id,)
        )
        flash("This item has been ordered, so it was marked unavailable.")
    else:
        database.execute(
            "DELETE FROM menu_items WHERE id = ?",
            (item_id,)
        )
        flash("Menu item deleted successfully!")

    database.commit()
    return redirect(url_for("menu"))




@app.route("/admin/menu/new", methods=["GET", "POST"])
@staff_required
def menu_new():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", type=float)

        errors = validate_menu_item(
            name, category, price, description
        )

        if errors:
            return render_template(
                "menu_new.html",
                error=" ".join(errors),
                name=name,
                category=category,
                price=request.form.get("price", ""),
                description=description
            )

        price_cents = round(price * 100)

        database = db.get_db()

        database.execute(
            """
            INSERT INTO menu_items
            (name, category, price_cents, description)
            VALUES (?, ?, ?, ?)
            """,
            (name, category, price_cents, description)
        )

        database.commit()

        flash("Menu item added successfully!")
        return redirect(url_for("menu"))

    return render_template("menu_new.html")



   

@app.route("/kitchen")
@staff_required
def kitchen():
    return render_template(
        "kitchen.html",
        orders=SAMPLE_KITCHEN_ORDERS
    )

@app.route("/orders")
@login_required
def orders():
    database = db.get_db()

    if g.user["role"] == "staff":
        orders = database.execute(
            """
            SELECT *
            FROM orders
            ORDER BY created_at DESC
            """
        ).fetchall()
    else:
        orders = database.execute(
            """
            SELECT *
            FROM orders
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (g.user["id"],)
        ).fetchall()

    return render_template("orders.html", orders=orders)

@app.route("/orders/<int:order_id>/status", methods=["POST"])
@staff_required
def update_order_status(order_id):
    database = db.get_db()

    order = database.execute(
        "SELECT id, status FROM orders WHERE id = ?",
        (order_id,)
    ).fetchone()

    if order is None:
        abort(404)

    next_status = ORDER_STATUS_FLOW.get(order["status"])

    if next_status is None:
        flash("This order is already completed.")
        return redirect(url_for("orders"))

    database.execute(
        "UPDATE orders SET status = ? WHERE id = ?",
        (next_status, order_id)
    )

    database.commit()

    flash(f"Order status updated to {next_status}!")
    return redirect(url_for("orders"))





@app.route("/order/new", methods=["GET", "POST"])
@login_required
def order_new():
    database = db.get_db()

    if request.method == "POST":
        customer_name = request.form.get("customer_name", "").strip()
        item_id = request.form.get("item_id", type=int)
        quantity = request.form.get("quantity", type=int)

        if not customer_name or not item_id or not quantity:
            flash("Please complete all order fields.", "error")
            return redirect(url_for("order_new"))

        if quantity < 1 or quantity > 10:
            flash("Quantity must be between 1 and 10.", "error")
            return redirect(url_for("order_new"))

        item = database.execute(
            "SELECT id FROM menu_items WHERE id = ? AND available = 1",
            (item_id,)
        ).fetchone()

        if item is None:
            flash("Please select a valid menu item.", "error")
            return redirect(url_for("order_new"))

        
        cursor = database.execute(
            """
            INSERT INTO orders (user_id, customer_name, status)
            VALUES (?, ?, 'Received')
            """,
            (g.user["id"], customer_name)
        )


        order_id = cursor.lastrowid

        database.execute(
            """
            INSERT INTO order_items (order_id, menu_item_id, quantity)
            VALUES (?, ?, ?)
            """,
            (order_id, item_id, quantity)
        )

        database.commit()

        return redirect(url_for("order_confirmation", order_id=order_id))

    items = database.execute(
        """
        SELECT id, name, category, price_cents
        FROM menu_items
        WHERE available = 1
        ORDER BY name
        """
    ).fetchall()

    return render_template("order_new.html", items=items)
@app.route("/orders/<int:order_id>/confirmation")
def order_confirmation(order_id):
    database = db.get_db()

    order = database.execute(
        """
        SELECT id, customer_name, status, created_at
        FROM orders
        WHERE id = ?
        """,
        (order_id,)
    ).fetchone()

    if order is None:
        abort(404)

    items = database.execute(
        """
        SELECT menu_items.name, menu_items.price_cents,
               order_items.quantity
        FROM order_items
        JOIN menu_items
        ON order_items.menu_item_id = menu_items.id
        WHERE order_items.order_id = ?
        """,
        (order_id,)
    ).fetchall()

    return render_template(
        "order_confirmation.html",
        order=order,
        items=items
    )

# Custom 403 error page
@app.errorhandler(403)
def forbidden(error):
    return render_template("403.html"), 403


# Custom 404 error page
@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404
