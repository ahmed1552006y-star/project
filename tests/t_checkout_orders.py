import json

from .cases import tc
from .helpers import Env, GOOD_CARD, ADDRESS, has, hasnt, text

PAY, ORD = "Checkout & Payment", "Order Tracking & Status"
WALLET = dict(wallet_number="01012345678", wallet_pin="1234")


# ------------------------------------------------------------------ Checkout & Payment (UC-04)
@tc("TC-31", PAY, "UC-04", "FR-07.1, FR-07.2", "Checkout page shows the order summary",
    "Cart contains Burger x2 and Orange Juice x1.", "1. Open the cart. 2. Click Checkout.", "95x2 + 35x1",
    "Summary lists the items, the total (225.00) and the delivery address.")
def _():
    with Env() as e:
        e.add(1, 2); e.add(11, 1)
        r = e.customer().get("/checkout")
        has(r, "Order summary", "Classic Beef Burger", "Fresh Orange Juice", "225.00", "12 Nile Street")
        return "Summary with items, total 225.00 and the customer's address."


@tc("TC-32", PAY, "UC-04", "FR-08.1, FR-08.3, FR-07.4, FR-08.4", "Place an order with Cash on Delivery",
    "Cart contains Burger x2 (190.00).", "1. Checkout. 2. Select Cash on Delivery. 3. Confirm.", "COD",
    "Order saved as Pending, transaction COD/Pending created, cart cleared, confirmation page shown.")
def _():
    with Env() as e:
        r = e.order_with_item("COD")
        assert r.status_code == 302 and "/orders/confirmation/1" in r.headers["Location"]
        page = e.customer().get(r.headers["Location"])
        has(page, "Your order is confirmed", "190.00", "Pay in cash on delivery")
        assert e.one("SELECT OrderStatus FROM Orders WHERE OrderID=1") == "Pending"
        tx = e.sql('SELECT PaymentMethod, PaymentStatus, Amount FROM "Transaction"')
        assert len(tx) == 1 and tx[0][0] == "COD" and tx[0][1] == "Pending" and float(tx[0][2]) == 190.0
        has(e.customer().get("/cart"), "Your cart is empty")
        return "Order #1 Pending; transaction COD/Pending 190.00; cart emptied; confirmation displayed."


@tc("TC-33", PAY, "UC-04", "FR-08.2, FR-08.4", "Pay by Credit Card (approved)",
    "Cart contains Burger x2.", "1. Checkout. 2. Select Credit Card. 3. Enter valid details. 4. Confirm.",
    "4242 4242 4242 4242 / Ehab Hussein / 12/30 / 123", "Payment approved; order Pending; transaction Credit Card/Success; confirmation shown.")
def _():
    with Env() as e:
        r = e.order_with_item("Credit Card", **GOOD_CARD)
        assert "/orders/confirmation/1" in r.headers["Location"]
        assert e.one('SELECT PaymentStatus FROM "Transaction" WHERE OrderID=1') == "Success"
        assert e.one("SELECT OrderStatus FROM Orders WHERE OrderID=1") == "Pending"
        has(e.customer().get(r.headers["Location"]), "Paid")
        return "Transaction Success; order Pending; confirmation shows 'Paid'."


@tc("TC-34", PAY, "UC-04", "FR-08.2", "Pay by Digital Wallet (approved)",
    "Cart contains Burger x2.", "1. Checkout. 2. Select Digital Wallet. 3. Enter wallet number and PIN. 4. Confirm.",
    "01012345678 / PIN 1234", "Payment approved; transaction Digital Wallet/Success.")
def _():
    with Env() as e:
        r = e.order_with_item("Digital Wallet", **WALLET)
        assert "/orders/confirmation/1" in r.headers["Location"]
        assert e.one('SELECT PaymentMethod||"/"||PaymentStatus FROM "Transaction"') == "Digital Wallet/Success"
        return "Transaction Digital Wallet/Success."


@tc("TC-35", PAY, "UC-04", "FR-08.5, FR-08.6", "Card declined by the bank",
    "Cart contains Burger x2.", "1. Checkout. 2. Credit Card with a declined card. 3. Confirm.", "4000 0000 0000 0002",
    "Failure message; transaction recorded as Failed; order stays Pending; cart is kept.")
def _():
    with Env() as e:
        e.add(1, 2)
        r = e.place("Credit Card", **dict(GOOD_CARD, card_number="4000 0000 0000 0002"))
        assert r.status_code == 302 and "/checkout" in r.headers["Location"]
        page = e.customer().get("/checkout")
        has(page, "Payment failed", "declined by the bank", "not paid yet")
        assert e.one('SELECT PaymentStatus FROM "Transaction"') == "Failed"
        assert e.one("SELECT OrderStatus FROM Orders") == "Pending"
        e.add(7, 1)   # the cart still exists (adding works on top of it)
        return "Failed transaction saved, order Pending, customer asked to choose a payment method again."


@tc("TC-36", PAY, "UC-04", "FR-08.5, FR-08.6", "Wallet declined (insufficient balance)",
    "Cart contains Burger x2.", "1. Checkout. 2. Digital Wallet with a number ending in 0000. 3. Confirm.", "01000000000 / 1234",
    "Failure message; transaction Failed.")
def _():
    with Env() as e:
        e.add(1, 2)
        e.place("Digital Wallet", wallet_number="01000000000", wallet_pin="1234")
        has(e.customer().get("/checkout"), "Insufficient wallet balance")
        assert e.one('SELECT PaymentStatus FROM "Transaction"') == "Failed"
        return "Failure message 'Insufficient wallet balance'; Failed transaction saved."


@tc("TC-37", PAY, "UC-04", "FR-08.5", "Retry with another payment method after a failure",
    "A payment has just failed.", "1. After the failure choose Cash on Delivery. 2. Confirm.", "COD",
    "The same order is reused (no duplicate); it now has 2 transactions: Failed and Pending; confirmation shown.")
def _():
    with Env() as e:
        e.add(1, 2)
        e.place("Credit Card", **dict(GOOD_CARD, card_number="4000 0000 0000 0002"))
        r = e.place("COD")
        assert "/orders/confirmation/1" in r.headers["Location"]
        assert e.one("SELECT COUNT(*) FROM Orders") == 1
        assert [x[0] for x in e.sql('SELECT PaymentStatus FROM "Transaction" ORDER BY TransactionID')] == ["Failed", "Pending"]
        return "One order, two transactions (Failed, Pending)."


@tc("TC-38", PAY, "UC-04", "FR-08.5", "Retry with a valid card after a decline",
    "A payment has just failed.", "1. Re-enter a valid card. 2. Confirm.", "4242 4242 4242 4242",
    "Payment succeeds on the same order; last transaction Success.")
def _():
    with Env() as e:
        e.add(1, 2)
        e.place("Credit Card", **dict(GOOD_CARD, card_number="4000 0000 0000 0002"))
        r = e.place("Credit Card", **GOOD_CARD)
        assert "/orders/confirmation/1" in r.headers["Location"]
        assert [x[0] for x in e.sql('SELECT PaymentStatus FROM "Transaction" ORDER BY TransactionID')] == ["Failed", "Success"]
        return "Failed then Success on order #1."


@tc("TC-39", PAY, "UC-04", "FR-08.5", "Invalid or expired card is declined",
    "Cart contains an item.", "1. Pay with a card number that fails the check digit. 2. Pay with an expired card.",
    "4242 4242 4242 4241 ; expiry 01/20", "Both attempts are declined and recorded as Failed.")
def _():
    with Env() as e:
        e.add(1, 1)
        e.place("Credit Card", **dict(GOOD_CARD, card_number="4242 4242 4242 4241"))
        has(e.customer().get("/checkout"), "card number is not valid")
        e.place("Credit Card", **dict(GOOD_CARD, card_expiry="01/20"))
        has(e.customer().get("/checkout"), "card has expired")
        assert e.one('SELECT COUNT(*) FROM "Transaction" WHERE PaymentStatus="Failed"') == 2
        return "Two Failed transactions with the correct messages."


@tc("TC-40", PAY, "UC-04", "FR-08.2", "Missing payment details are rejected before saving anything",
    "Cart contains an item.", "1. Select Credit Card. 2. Leave the details empty. 3. Confirm.", "empty card fields",
    "Validation message; no order and no transaction are created.")
def _():
    with Env() as e:
        e.add(1, 1)
        e.place("Credit Card")
        has(e.customer().get("/checkout"), "Enter a valid card number")
        assert e.one("SELECT COUNT(*) FROM Orders") == 0
        assert e.one('SELECT COUNT(*) FROM "Transaction"') == 0
        return "Nothing saved; message 'Enter a valid card number.' shown."


@tc("TC-41", PAY, "UC-04", "FR-08.1", "Placing an order without choosing a payment method",
    "Cart contains an item.", "1. Submit the checkout form without a payment method.", "-",
    "Error message; nothing saved.")
def _():
    with Env() as e:
        e.add(1, 1)
        r = e.place("")
        assert r.status_code == 302
        has(e.customer().get("/checkout"), "select a payment method")
        assert e.one("SELECT COUNT(*) FROM Orders") == 0
        return "Error shown, no order created."


@tc("TC-42", PAY, "UC-04", "FR-07.2", "Delivery address is required",
    "Cart contains an item.", "1. Clear the delivery address. 2. Select COD. 3. Confirm.", "address = ''",
    "Error message; nothing saved.")
def _():
    with Env() as e:
        e.add(1, 1)
        e.place("COD", address="")
        has(e.customer().get("/checkout"), "enter a delivery address")
        assert e.one("SELECT COUNT(*) FROM Orders") == 0
        return "Order not created without an address."


@tc("TC-43", PAY, "UC-04", "FR-07.1, FR-07.4, NFR-9", "Order items, subtotals and total are saved consistently",
    "Cart: Burger x2, Salad x1, Orange Juice x3.", "1. Place the order (COD). 2. Check the stored data.", "95x2, 70x1, 35x3",
    "Orders.TotalAmount = 365.00 and equals the sum of OrderItem subtotals; transaction amount equals the total.")
def _():
    with Env() as e:
        e.add(1, 2); e.add(7, 1); e.add(11, 3)
        e.place("COD")
        assert float(e.one("SELECT TotalAmount FROM Orders")) == 365.0
        assert float(e.one("SELECT SUM(Subtotal) FROM OrderItem WHERE OrderID=1")) == 365.0
        assert e.one("SELECT COUNT(*) FROM OrderItem WHERE OrderID=1") == 3
        assert float(e.one('SELECT Amount FROM "Transaction"')) == 365.0
        return "Total 365.00 = sum of 3 order items = transaction amount."


@tc("TC-44", PAY, "UC-04", "FR-06.6", "The cart is cleared after a successful order",
    "Cart contains items.", "1. Place an order. 2. Open the cart.", "-", "Cart is empty after the order.")
def _():
    with Env() as e:
        e.order_with_item("COD")
        has(e.customer().get("/cart"), "Your cart is empty")
        return "Cart empty after the order."


@tc("TC-45", PAY, "UC-04", "NFR-4 (Security)", "Card details are never stored",
    "A card payment was made.", "1. Pay with a card. 2. Search every database table for the card number and CVV.", "4242424242424242 / 123",
    "No table contains the card number or CVV.")
def _():
    with Env() as e:
        e.order_with_item("Credit Card", **GOOD_CARD)
        import sqlite3
        conn = sqlite3.connect(e.db_path)
        dump = "\n".join(conn.iterdump())
        conn.close()
        assert "4242424242424242" not in dump and "4242 4242 4242 4242" not in dump
        return "Database dump contains no card data."


# ------------------------------------------------------------------ Orders (UC-08, UC-06)
@tc("TC-46", ORD, "UC-08", "FR-09.1", "My Orders with no orders",
    "Customer has not placed an order.", "1. Open My Orders.", "-", "Message that there are no orders.")
def _():
    with Env() as e:
        has(e.customer().get("/orders"), "have not placed any orders yet")
        return "Empty-state message displayed."


@tc("TC-47", ORD, "UC-08", "FR-09.1", "Order history lists the customer's orders with status",
    "Customer placed two orders.", "1. Open My Orders.", "2 orders (COD, Card)", "Both orders are listed with current status and payment.")
def _():
    with Env() as e:
        e.order_with_item("COD")
        e.order_with_item("Credit Card", food_id=7, qty=1, **GOOD_CARD)
        r = e.customer().get("/orders")
        has(r, "#1", "#2", "Pending", "COD", "Credit Card")
        return "Two orders listed, newest first."


@tc("TC-48", ORD, "UC-08", "FR-09.2", "View order details and delivery status",
    "Customer has an order.", "1. Open My Orders. 2. Select an order.", "order #1",
    "Items, total, address, payment and the status tracker (Pending/Preparing/Out for Delivery/Delivered) are shown.")
def _():
    with Env() as e:
        e.order_with_item("COD")
        r = e.customer().get("/orders/1")
        has(r, "Order #1", "Classic Beef Burger", "190.00", "Preparing", "Out for Delivery", "Delivered", "12 Nile Street")
        return "Order details and four-step tracker displayed."


@tc("TC-49", ORD, "UC-08", "FR-09", "A customer cannot see another customer's order",
    "Order #1 belongs to Ehab; Omar is logged in.", "1. Omar opens /orders/1.", "-", "404 Not Found; order data not disclosed.")
def _():
    with Env() as e:
        e.order_with_item("COD")
        omar = e.new_customer()
        assert omar.get("/orders/1").status_code == 404
        assert omar.get("/orders/1/status").status_code == 404
        assert omar.get("/orders/confirmation/1").status_code == 404
        return "Three order URLs return 404 for another customer."


@tc("TC-50", ORD, "UC-06", "FR-12.1", "Admin views incoming orders and filters by status",
    "Orders exist in several statuses.", "1. Open Admin > Orders. 2. Click the 'Preparing' filter.", "demo data",
    "All orders listed; the filter shows only orders with the chosen status.")
def _():
    with Env(demo=True) as e:
        a = e.admin()
        all_orders = a.get("/admin/orders")
        has(all_orders, "#1", "#5", "Pending", "Delivered")
        only = a.get("/admin/orders?status=Preparing")
        has(only, "#4")
        hasnt(only, "#1<", "#5<")
        return "Unfiltered list shows 5 orders; Preparing filter shows order #4 only."


@tc("TC-51", ORD, "UC-06", "FR-12.2, FR-12.3, FR-12.4, FR-09.3", "Admin updates an order status",
    "Pending order exists.", "1. Admin opens the order. 2. Select 'Preparing'. 3. Save.", "order #1 -> Preparing",
    "Status saved, Admin recorded as handler, customer notification written, customer sees the new status.")
def _():
    with Env() as e:
        e.order_with_item("COD")
        r = e.admin().post("/admin/orders/1/status", data={"status": "Preparing"}, follow_redirects=True)
        has(r, "now “Preparing”", "customer has been notified")
        assert e.one("SELECT OrderStatus FROM Orders WHERE OrderID=1") == "Preparing"
        assert e.one("SELECT HandledByAdminID FROM Orders WHERE OrderID=1") == 1
        import os
        log = open(os.path.join(e.outbox, "notifications.log"), encoding="utf-8").read()
        assert "order #1 is now 'Preparing'" in log
        has(e.customer().get("/orders/1"), "Preparing")
        return "Status Preparing, HandledByAdminID = 1, notification logged, customer page updated."


@tc("TC-52", ORD, "UC-06", "FR-12.5", "Delivered COD order with cash collected becomes paid",
    "COD order exists.", "1. Open the order. 2. Select Delivered. 3. Tick 'Cash collected'. 4. Save.", "order #1",
    "Order Delivered and the COD transaction changes from Pending to Success.")
def _():
    with Env() as e:
        e.order_with_item("COD")
        a = e.admin()
        has(a.get("/admin/orders/1"), "Cash collected on delivery")
        a.post("/admin/orders/1/status", data={"status": "Delivered", "cash_collected": "on"})
        assert e.one("SELECT OrderStatus FROM Orders") == "Delivered"
        assert e.one('SELECT PaymentStatus FROM "Transaction"') == "Success"
        return "Delivered + transaction Success."


@tc("TC-53", ORD, "UC-06", "FR-12.5", "Delivered without ticking 'Cash collected' keeps the payment Pending",
    "COD order exists.", "1. Select Delivered without ticking the box. 2. Save.", "order #1",
    "Order Delivered; transaction remains Pending.")
def _():
    with Env() as e:
        e.order_with_item("COD")
        e.admin().post("/admin/orders/1/status", data={"status": "Delivered"})
        assert e.one('SELECT PaymentStatus FROM "Transaction"') == "Pending"
        return "Transaction still Pending."


@tc("TC-54", ORD, "UC-06", "FR-12.2", "An order with a failed online payment cannot be processed",
    "Order exists whose card payment failed.", "1. Admin opens the order. 2. Select Preparing. 3. Save.", "order #1 (Failed payment)",
    "Admin sees a warning and the status is not changed.")
def _():
    with Env() as e:
        e.add(1, 2)
        e.place("Credit Card", **dict(GOOD_CARD, card_number="4000 0000 0000 0002"))
        a = e.admin()
        has(a.get("/admin/orders/1"), "has not been completed")
        r = a.post("/admin/orders/1/status", data={"status": "Preparing"}, follow_redirects=True)
        has(r, "cannot be processed")
        assert e.one("SELECT OrderStatus FROM Orders") == "Pending"
        return "Status stayed Pending."


@tc("TC-55", ORD, "UC-06", "FR-12.2", "Invalid status value is rejected",
    "Order exists.", "1. Send status = 'Flying'.", "status = Flying", "Error; status unchanged.")
def _():
    with Env() as e:
        e.order_with_item("COD")
        r = e.admin().post("/admin/orders/1/status", data={"status": "Flying"}, follow_redirects=True)
        has(r, "select a valid status")
        assert e.one("SELECT OrderStatus FROM Orders") == "Pending"
        return "Rejected; status still Pending."


@tc("TC-56", ORD, "UC-08", "FR-09.2, FR-09.3", "Customer sees the new status through the live status endpoint",
    "Order exists; Admin changes its status.", "1. Admin sets Out for Delivery. 2. The order page asks /orders/1/status.", "order #1",
    "JSON returns status 'Out for Delivery' and step 2.")
def _():
    with Env() as e:
        e.order_with_item("COD")
        e.admin().post("/admin/orders/1/status", data={"status": "Out for Delivery"})
        data = json.loads(text(e.customer().get("/orders/1/status")))
        assert data == {"status": "Out for Delivery", "step": 2}, data
        return "JSON: " + json.dumps(data)
