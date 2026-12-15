
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS menu_items;
DROP TABLE IF EXISTS users;

-- Users table: customer and staff accounts
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('customer', 'staff'))
);

-- Menu items
CREATE TABLE menu_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price_cents INTEGER NOT NULL,
    description TEXT,
    available INTEGER NOT NULL DEFAULT 1
);

-- Orders linked to users
CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    customer_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Received',
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Order items
CREATE TABLE order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    menu_item_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (menu_item_id) REFERENCES menu_items(id)
);

-- Seed menu items
INSERT INTO menu_items (name, category, price_cents, description)
VALUES
('Cafe con Leche', 'Drinks', 350, 'Cuban coffee mixed with steamed milk.'),
('Cuban Sandwich', 'Sandwiches', 950, 'Roasted pork, ham, Swiss cheese, pickles, and mustard.'),
('Guava Pastry', 'Bakery', 300, 'Flaky pastry filled with sweet guava.'),
('Cuban Toast', 'Breakfast', 400, 'Toasted Cuban bread with butter.'),
('Chicken Empanada', 'Snacks', 425, 'Golden pastry filled with seasoned chicken.'),
('Mango Smoothie', 'Drinks', 550, 'Refreshing smoothie made with mango.');

-- Seed sample orders
INSERT INTO orders (id, customer_name, status)
VALUES
(101, 'Alex', 'Preparing'),
(102, 'Maria', 'Received'),
(103, 'David', 'Ready');

-- Seed order items
INSERT INTO order_items (order_id, menu_item_id, quantity)
VALUES
(101, 2, 1),
(101, 1, 1),
(102, 3, 1),
(102, 6, 1),
(103, 5, 1);
