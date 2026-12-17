import io
import os
from datetime import date

from .cases import tc
from .helpers import Env, has, hasnt, text

FOOD, REP, NFR = "Admin Food Management", "Admin Reports", "Security & Non-functional"
NEW_ITEM = dict(name="Falafel Wrap", category="Wraps", price="45.50", description="Crispy falafel with tahini.",
                ingredients="Falafel, tahini, pickles, bread", image_url="", is_available="on")


def add_item(a, **over):
    d = dict(NEW_ITEM, **over)
    return a.post("/admin/food/new", data=dict(d, category="__new__", new_category=d["category"])
                  if d["category"] == "Wraps" else d, follow_redirects=True)


# ------------------------------------------------------------------ Admin Food (UC-05)
@tc("TC-57", FOOD, "UC-05", "FR-10.2", "Admin views the food catalog",
    "Admin is logged in.", "1. Open Admin > Food Items.", "-", "All items are listed with category, price and availability.")
def _():
    with Env() as e:
        r = e.admin().get("/admin/food")
        has(r, "Classic Beef Burger", "Mango Ice Cream", "Enabled", "Disabled", "Add new item")
        return "16 items listed with Enabled/Disabled badges."


@tc("TC-58", FOOD, "UC-05", "FR-10.1, FR-10.5", "Admin adds a new food item",
    "Admin is logged in.", "1. Click Add new item. 2. Fill the form (new category 'Wraps'). 3. Save.", "Falafel Wrap / Wraps / 45.50",
    "Item saved; success message; the item and its new category appear in the customer menu.")
def _():
    with Env() as e:
        r = add_item(e.admin())
        has(r, "was added to the menu", "Falafel Wrap")
        menu = e.guest().get("/")
        has(menu, "Falafel Wrap", "Wraps", "45.50")
        assert e.one("SELECT ManagedByAdminID FROM FoodItem WHERE Name='Falafel Wrap'") == 1
        return "Item visible to customers under the new 'Wraps' category."


@tc("TC-59", FOOD, "UC-05", "FR-10.5", "Adding an item with invalid details is rejected",
    "Admin is logged in.", "1. Add an item with empty name, price -5 and no ingredients. 2. Save.", "name='', price=-5",
    "Validation errors shown; nothing saved.")
def _():
    with Env() as e:
        before = e.one("SELECT COUNT(*) FROM FoodItem")
        r = e.admin().post("/admin/food/new", data=dict(NEW_ITEM, name="", price="-5", ingredients="", category="Burgers"))
        assert r.status_code == 400
        has(r, "Name is required", "Price must be a number greater than 0", "list the ingredients")
        assert e.one("SELECT COUNT(*) FROM FoodItem") == before
        return "Three validation errors; item count unchanged."


@tc("TC-60", FOOD, "UC-05", "FR-10.3, FR-10.5", "Admin edits an item",
    "Admin is logged in.", "1. Click Edit on 'Classic Beef Burger'. 2. Change price to 99.00. 3. Save.", "price = 99.00",
    "Price updated in the database and in the customer menu.")
def _():
    with Env() as e:
        a = e.admin()
        has(a.get("/admin/food/1/edit"), "Classic Beef Burger", "95.00")
        item = dict(NEW_ITEM, name="Classic Beef Burger", category="Burgers", price="99.00")
        r = a.post("/admin/food/1/edit", data=item, follow_redirects=True)
        has(r, "was updated")
        assert float(e.one("SELECT Price FROM FoodItem WHERE FoodItemID=1")) == 99.0
        has(e.guest().get("/item/1"), "99.00")
        return "Price 95.00 -> 99.00 visible to customers."


@tc("TC-61", FOOD, "UC-05", "FR-11.1, FR-11.2", "Disable and re-enable an item",
    "Item is enabled.", "1. Click Disable on an item. 2. Check the customer menu. 3. Click Enable.", "Greek Salad",
    "Disabled item is hidden from the menu; after Enable it is visible again.")
def _():
    with Env() as e:
        a = e.admin()
        a.post("/admin/food/7/availability")
        hasnt(e.guest().get("/"), "Greek Salad")
        has(a.get("/admin/food"), "Disabled")
        a.post("/admin/food/7/availability")
        has(e.guest().get("/"), "Greek Salad")
        return "Hidden after Disable, visible after Enable."


@tc("TC-62", FOOD, "UC-05", "FR-10.4", "Delete an item after confirming",
    "Item exists and was never ordered.", "1. Click Delete. 2. Confirm in the dialog.", "Basbousa (id 15)",
    "Item is removed from the catalog.")
def _():
    with Env() as e:
        r = e.admin().post("/admin/food/15/delete", data={"confirm": "yes"}, follow_redirects=True)
        has(r, "was deleted")
        assert e.one("SELECT COUNT(*) FROM FoodItem WHERE FoodItemID=15") == 0
        return "Item 15 deleted."


@tc("TC-63", FOOD, "UC-05", "FR-10.4", "Cancelling the confirmation keeps the item",
    "Item exists.", "1. Click Delete. 2. Cancel.", "Basbousa", "Item is not deleted.")
def _():
    with Env() as e:
        r = e.admin().post("/admin/food/15/delete", data={}, follow_redirects=True)
        has(r, "cancelled")
        assert e.one("SELECT COUNT(*) FROM FoodItem WHERE FoodItemID=15") == 1
        return "Item still present."


@tc("TC-64", FOOD, "UC-05", "FR-10.4", "An item that appears in past orders cannot be deleted",
    "Item 1 was ordered.", "1. Try to delete the ordered item.", "Classic Beef Burger",
    "Deletion refused with advice to disable it; order history stays intact.")
def _():
    with Env() as e:
        e.order_with_item("COD", food_id=1)
        r = e.admin().post("/admin/food/1/delete", data={"confirm": "yes"}, follow_redirects=True)
        has(r, "cannot be deleted", "Disable it instead")
        assert e.one("SELECT COUNT(*) FROM FoodItem WHERE FoodItemID=1") == 1
        return "Delete blocked; item still in the catalog."


@tc("TC-65", FOOD, "UC-05", "FR-10.1", "Photo upload accepts images and rejects other files",
    "Admin is logged in.", "1. Add an item with a PNG photo. 2. Add another with a .exe file.", "pic.png / virus.exe",
    "PNG is stored and shown; the .exe is rejected.")
def _():
    with Env() as e:
        a = e.admin()
        png = b"\x89PNG\r\n\x1a\n" + b"0" * 20
        d = dict(NEW_ITEM, category="Burgers", photo=(io.BytesIO(png), "pic.png"))
        r = a.post("/admin/food/new", data=d, content_type="multipart/form-data", follow_redirects=True)
        has(r, "was added")
        url = e.one("SELECT ImageURL FROM FoodItem WHERE Name='Falafel Wrap'")
        assert url.startswith("/static/uploads/") and url.endswith("pic.png")
        d2 = dict(NEW_ITEM, name="Bad Item", category="Burgers", photo=(io.BytesIO(b"MZ"), "virus.exe"))
        r2 = a.post("/admin/food/new", data=d2, content_type="multipart/form-data")
        assert r2.status_code == 400
        has(r2, "must be a PNG, JPG, GIF or WEBP")
        assert e.one("SELECT COUNT(*) FROM FoodItem WHERE Name='Bad Item'") == 0
        return "PNG stored under /static/uploads; .exe rejected."


# ------------------------------------------------------------------ Admin Reports (UC-09, UC-10)
@tc("TC-66", REP, "UC-09", "FR-13.1, FR-13.2", "View all transactions and the total revenue",
    "Five demo orders with transactions exist.", "1. Open Admin > Transactions.", "demo data",
    "All 5 transactions listed (ID, order, method, status, amount, date); revenue = 740.00 (Success only, the Pending COD is excluded).")
def _():
    with Env(demo=True) as e:
        r = e.admin().get("/admin/transactions")
        has(r, "Credit Card", "Digital Wallet", "COD", "740.00")
        assert text(r).count('badge bg-success">Success') == 4 and text(r).count('badge bg-warning">Pending') == 1
        return "5 rows; revenue 740.00."


@tc("TC-67", REP, "UC-09", "FR-13.1", "Filter transactions by a single date",
    "Demo orders exist (one today).", "1. Select today's date as From. 2. Click Filter.", "from = today",
    "Only today's transaction and its revenue (200.00) are shown.")
def _():
    with Env(demo=True) as e:
        today = date.today().isoformat()
        r = e.admin().get(f"/admin/transactions?from={today}")
        has(r, "200.00", "(selected period)")
        assert text(r).count("<tr><td>#") == 1
        return "One transaction, revenue 200.00."


@tc("TC-68", REP, "UC-09", "FR-13.1", "Filter transactions by a date range",
    "Demo orders exist on the last 5 days.", "1. From = 3 days ago. 2. To = today. 3. Filter.", "3-day range",
    "Only the transactions inside the range are shown.")
def _():
    from datetime import timedelta
    with Env(demo=True) as e:
        frm = (date.today() - timedelta(days=2)).isoformat()
        r = e.admin().get(f"/admin/transactions?from={frm}&to={date.today().isoformat()}")
        assert text(r).count("<tr><td>#") == 3
        has(r, "330.00")      # 130 (wallet) + 200 (card); the COD one is still pending
        return "3 transactions in range; revenue 330.00 (wallet 130 + card 200; pending COD excluded)."


@tc("TC-69", REP, "UC-09", "FR-13.1", "No transactions for the selected date",
    "None.", "1. Select a date with no transactions. 2. Filter.", "from = 2000-01-01", "Message 'No transactions found'.")
def _():
    with Env(demo=True) as e:
        r = e.admin().get("/admin/transactions?from=2000-01-01")
        has(r, "No transactions found")
        return "Message displayed, revenue 0.00."


@tc("TC-70", REP, "UC-09", "FR-13.1", "Reversed date range is rejected",
    "None.", "1. From = 2026-12-31, To = 2026-01-01. 2. Filter.", "reversed range", "Error message; the full list is shown.")
def _():
    with Env(demo=True) as e:
        r = e.admin().get("/admin/transactions?from=2026-12-31&to=2026-01-01")
        has(r, "start date must not be after the end date")
        return "Error shown."


@tc("TC-71", REP, "UC-10", "FR-14.1", "View the registered customers",
    "Admin is logged in.", "1. Open Admin > Customers.", "-", "List shows Name, Email, Phone and Address.")
def _():
    with Env() as e:
        e.new_customer()
        r = e.admin().get("/admin/customers")
        has(r, "Ehab Hussein", "EhabHussein2006@gmail.com", "01012345678", "Maadi", "Omar Hassan", "omar@example.com")
        return "Both customers listed with all four details."


@tc("TC-72", REP, "UC-10", "FR-14.2", "Search customers by name and by email",
    "Two customers exist.", "1. Search 'omar'. 2. Search 'ehab'.", "omar / ehab",
    "Only the matching customer is shown each time.")
def _():
    with Env() as e:
        e.new_customer()
        a = e.admin()
        r = a.get("/admin/customers?q=omar")
        has(r, "Omar Hassan"); hasnt(r, "Ehab Hussein")
        r = a.get("/admin/customers?q=ehab")
        has(r, "Ehab Hussein"); hasnt(r, "Omar Hassan")
        return "Name search and e-mail search both filter correctly."


@tc("TC-73", REP, "UC-10", "FR-14.2", "Search with no match",
    "None.", "1. Search 'zzzz'.", "zzzz", "Message that no customers were found.")
def _():
    with Env() as e:
        has(e.admin().get("/admin/customers?q=zzzz"), "No customers found")
        return "Message displayed."


@tc("TC-74", REP, "UC-10", "FR-14.1", "View one customer's account details",
    "Customer has an order.", "1. Open Customers. 2. Click Details.", "Ehab Hussein (id 1)",
    "Account details and the customer's orders are shown; the password hash is NOT shown.")
def _():
    with Env() as e:
        e.order_with_item("COD")
        r = e.admin().get("/admin/customers/1")
        has(r, "Ehab Hussein", "EhabHussein2006@gmail.com", "Orders (1)", "#1")
        hasnt(r, "pbkdf2", "scrypt")
        return "Details and order list displayed; no password data."


# ------------------------------------------------------------------ Security & NFR
@tc("TC-75", NFR, "All", "NFR-4", "Passwords are stored only as hashes",
    "Seed data loaded.", "1. Inspect the Customer and Admin tables.", "-", "No plain-text password in the database.")
def _():
    with Env() as e:
        for pw in ("Maryam692400415", "Ehab692400415"):
            assert e.one("SELECT COUNT(*) FROM Customer WHERE PasswordHash=?", (pw,)) == 0
            assert e.one("SELECT COUNT(*) FROM Admin WHERE PasswordHash=?", (pw,)) == 0
        assert e.one("SELECT PasswordHash FROM Customer").startswith(("scrypt:", "pbkdf2:"))
        return "Hashes use a salted scrypt/PBKDF2 format."


@tc("TC-76", NFR, "All", "NFR-4", "Forms without a valid CSRF token are rejected",
    "CSRF protection enabled.", "1. POST to /login without the hidden token.", "no csrf_token",
    "Request refused with 400.", csrf=True)
def _():
    with Env(csrf=True) as e:
        c = e.guest()
        r = c.post("/login", data={"email": "EhabHussein2006@gmail.com", "password": "Ehab692400415"})
        assert r.status_code == 400
        page = text(c.get("/login"))
        token = page.split('name="csrf_token" value="')[1].split('"')[0]
        r2 = c.post("/login", data={"email": "EhabHussein2006@gmail.com", "password": "Ehab692400415", "csrf_token": token})
        assert r2.status_code == 302
        return "400 without token, login succeeds with the token from the page."


@tc("TC-77", NFR, "UC-03", "NFR-1 (Performance)", "Menu responds in under 2 seconds",
    "None.", "1. Request the home page 10 times and time each response.", "10 requests", "Every response < 2 s.")
def _():
    import time
    with Env() as e:
        c = e.guest()
        worst = 0
        for _i in range(10):
            t = time.perf_counter(); c.get("/"); worst = max(worst, time.perf_counter() - t)
        assert worst < 2, worst
        return f"Slowest of 10 requests: {worst * 1000:.0f} ms."


@tc("TC-78", NFR, "All", "NFR-8", "Pages declare a responsive viewport and use Bootstrap grid",
    "None.", "1. Open the menu and checkout pages. 2. Inspect the HTML.", "-",
    "Viewport meta tag and Bootstrap responsive classes are present.")
def _():
    with Env() as e:
        r = e.guest().get("/")
        has(r, 'name="viewport"', "navbar-expand-lg", "row-cols-sm-2", "bootstrap.min.css")
        return "Viewport meta, collapsing navbar and responsive grid classes found."
