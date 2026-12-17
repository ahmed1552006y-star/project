"""Sample data: one admin, one customer, a menu, and (optionally) demo orders."""
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

ADMIN = ("Maryam Nasr El-Din", "AdminEhab2006@gmail.com", "Maryam692400415")
CUSTOMER = ("Ehab Hussein", "EhabHussein2006@gmail.com", "Ehab692400415", "01012345678",
            "12 Nile Street, Maadi, Cairo")

MENU = [
    # category, name, price, description, ingredients, available
    ("Burgers", "Classic Beef Burger", 95, "Juicy grilled beef patty with fresh vegetables in a toasted bun.", "Beef patty, bun, lettuce, tomato, onion, pickles, house sauce", 1),
    ("Burgers", "Crispy Chicken Burger", 85, "Golden fried chicken fillet with creamy coleslaw.", "Chicken fillet, bun, coleslaw, lettuce, mayo", 1),
    ("Burgers", "Mushroom Swiss Burger", 105, "Beef patty topped with sautéed mushrooms and melted Swiss cheese.", "Beef patty, bun, mushrooms, Swiss cheese, garlic mayo", 1),
    ("Pizza", "Margherita Pizza", 110, "Classic pizza with tomato sauce, mozzarella and fresh basil.", "Dough, tomato sauce, mozzarella, basil, olive oil", 1),
    ("Pizza", "Veggie Supreme Pizza", 120, "Loaded with seasonal vegetables and melted cheese.", "Dough, tomato sauce, mozzarella, peppers, olives, mushrooms, onion", 1),
    ("Pizza", "Pepperoni Pizza", 130, "Spicy pepperoni slices on a crispy thin crust.", "Dough, tomato sauce, mozzarella, pepperoni", 1),
    ("Salads", "Greek Salad", 70, "Fresh crunchy salad with feta cheese and olives.", "Cucumber, tomato, feta cheese, olives, red onion, olive oil", 1),
    ("Salads", "Caesar Salad", 75, "Romaine lettuce with grilled chicken, parmesan and croutons.", "Romaine lettuce, grilled chicken, parmesan, croutons, Caesar dressing", 1),
    ("Pasta", "Creamy Alfredo Pasta", 100, "Fettuccine in a rich garlic parmesan cream sauce.", "Fettuccine, cream, parmesan, garlic, butter", 1),
    ("Pasta", "Penne Arrabbiata", 90, "Penne in a spicy tomato and garlic sauce.", "Penne, tomato, garlic, chili, olive oil, parsley", 1),
    ("Drinks", "Fresh Orange Juice", 35, "Freshly squeezed orange juice, no added sugar.", "Fresh oranges", 1),
    ("Drinks", "Mint Lemonade", 30, "Refreshing lemonade with fresh mint leaves.", "Lemon, mint, sugar, water, ice", 1),
    ("Drinks", "Iced Coffee", 40, "Chilled coffee with milk over ice.", "Coffee, milk, ice, sugar", 1),
    ("Desserts", "Chocolate Lava Cake", 65, "Warm chocolate cake with a molten centre.", "Dark chocolate, butter, eggs, flour, sugar", 1),
    ("Desserts", "Basbousa", 45, "Traditional semolina cake soaked in sweet syrup.", "Semolina, coconut, sugar syrup, yoghurt, almonds", 1),
    ("Desserts", "Mango Ice Cream (Seasonal)", 50, "Creamy mango ice cream, available in summer only.", "Mango, cream, milk, sugar", 0),
]


def seed(conn, demo_orders=False):
    cur = conn.execute("INSERT INTO Admin(Name, Email, PasswordHash) VALUES (?,?,?)",
                       (ADMIN[0], ADMIN[1], generate_password_hash(ADMIN[2])))
    admin_id = cur.lastrowid
    cur = conn.execute("INSERT INTO Customer(Name, Email, PasswordHash, Phone, Address) VALUES (?,?,?,?,?)",
                       (CUSTOMER[0], CUSTOMER[1], generate_password_hash(CUSTOMER[2]), CUSTOMER[3], CUSTOMER[4]))
    customer_id = cur.lastrowid
    for cat, name, price, desc, ingr, avail in MENU:
        conn.execute("INSERT INTO FoodItem(ManagedByAdminID, Name, Category, Price, Description, Ingredients, "
                     "ImageURL, IsAvailable) VALUES (?,?,?,?,?,?,?,?)",
                     (admin_id, name, cat, price, desc, ingr, "", avail))
    if demo_orders:
        _demo_orders(conn, customer_id, admin_id)
    conn.commit()


def _demo_orders(conn, customer_id, admin_id):
    """A few orders on different days so the Transactions page has something to show."""
    now = datetime.now()
    samples = [  # days ago, items [(foodId, qty)], status, method, pay status
        (4, [(1, 2), (11, 2)], "Delivered", "Credit Card", "Success"),
        (3, [(4, 1), (13, 1)], "Delivered", "COD", "Success"),
        (2, [(9, 1), (12, 1)], "Out for Delivery", "Digital Wallet", "Success"),
        (1, [(2, 2)], "Preparing", "COD", "Pending"),
        (0, [(7, 1), (14, 2)], "Pending", "Credit Card", "Success"),
    ]
    for days, items, status, method, pay in samples:
        when = (now - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        total = 0
        lines = []
        for fid, qty in items:
            price = conn.execute("SELECT Price FROM FoodItem WHERE FoodItemID=?", (fid,)).fetchone()[0]
            lines.append((fid, qty, price * qty))
            total += price * qty
        handled = admin_id if status != "Pending" else None
        cur = conn.execute("INSERT INTO Orders(CustomerID, HandledByAdminID, TotalAmount, OrderStatus, "
                           "DeliveryAddress, OrderDate) VALUES (?,?,?,?,?,?)",
                           (customer_id, handled, total, status, CUSTOMER[4], when))
        oid = cur.lastrowid
        for fid, qty, sub in lines:
            conn.execute("INSERT INTO OrderItem(OrderID, FoodItemID, Quantity, Subtotal) VALUES (?,?,?,?)",
                         (oid, fid, qty, sub))
        conn.execute("INSERT INTO \"Transaction\"(OrderID, PaymentMethod, PaymentStatus, Amount, TransactionDate) "
                     "VALUES (?,?,?,?,?)", (oid, method, pay, total, when))
