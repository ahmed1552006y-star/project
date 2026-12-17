"""Build the test-case table (Excel) from test_results.json. Run run_tests.py first."""
import json
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule

results = json.load(open("test_results.json", encoding="utf-8"))
GREEN, LIGHT, WHITE = "1E7A46", "E8F4EC", "FFFFFF"
thin = Side(style="thin", color="B7C7BC")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
head_font = Font(name="Arial", bold=True, color=WHITE, size=10)
body_font = Font(name="Arial", size=10)
wrap = Alignment(wrap_text=True, vertical="top")

wb = Workbook()

# ---------------------------------------------------------------- Test Cases
ws = wb.active
ws.title = "Test Cases"
ws["A1"] = "Bite Basket – Test Cases Table (Phase 2)"
ws["A1"].font = Font(name="Arial", bold=True, size=14, color=GREEN)
ws["A2"] = ("Columns A–J are the test case design. 'Automated result' was produced by running run_tests.py against the "
            "implemented system. Fill the MANUAL columns (L–O) while you execute each case by hand and record the video.")
ws["A2"].font = Font(name="Arial", italic=True, size=9)
ws.merge_cells("A2:O2")
ws["A2"].alignment = Alignment(wrap_text=True, vertical="top")
ws.row_dimensions[2].height = 28

headers = ["Test ID", "Module", "Use Case", "Requirement", "Test Case Title", "Preconditions", "Test Steps",
           "Test Data", "Expected Result", "Automated Actual Result", "Automated Status",
           "Manual Actual Result", "Manual Status", "Tester", "Date / Video time"]
widths = [8, 20, 9, 18, 34, 28, 44, 28, 40, 40, 11, 32, 12, 12, 14]
HR = 4
for c, (h, w) in enumerate(zip(headers, widths), 1):
    cell = ws.cell(HR, c, h)
    cell.font = head_font
    cell.fill = PatternFill("solid", fgColor=GREEN if c <= 11 else "F08A24")
    cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    cell.border = border
    ws.column_dimensions[get_column_letter(c)].width = w
ws.row_dimensions[HR].height = 32

for r, t in enumerate(results, HR + 1):
    vals = [t["id"], t["module"], t["uc"], t["fr"], t["title"], t["pre"], t["steps"], t["data"], t["expected"],
            t["actual"], t["status"], "", "", "", ""]
    for c, v in enumerate(vals, 1):
        cell = ws.cell(r, c, v)
        cell.font = body_font
        cell.alignment = wrap
        cell.border = border
        if c in (1, 3, 11, 13):
            cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="center")
        if c >= 12:
            cell.fill = PatternFill("solid", fgColor="FFF6E8")
    if (r - HR) % 2 == 0:
        for c in range(1, 12):
            ws.cell(r, c).fill = PatternFill("solid", fgColor="F5FAF6")
last = HR + len(results)
ws.freeze_panes = ws.cell(HR + 1, 6)
ws.auto_filter.ref = f"A{HR}:O{last}"

dv_auto = DataValidation(type="list", formula1='"Pass,Fail"', allow_blank=True)
dv_man = DataValidation(type="list", formula1='"Pass,Fail,Blocked,Not run"', allow_blank=True)
ws.add_data_validation(dv_auto); ws.add_data_validation(dv_man)
dv_auto.add(f"K{HR+1}:K{last}"); dv_man.add(f"M{HR+1}:M{last}")
for col in ("K", "M"):
    rng = f"{col}{HR+1}:{col}{last}"
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Pass"'], fill=PatternFill("solid", bgColor="C6EFCE"), font=Font(color="006100", bold=True)))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Fail"'], fill=PatternFill("solid", bgColor="FFC7CE"), font=Font(color="9C0006", bold=True)))
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_title_rows = f"{HR}:{HR}"

# ---------------------------------------------------------------- Summary
sm = wb.create_sheet("Summary")
sm["A1"] = "Test execution summary"
sm["A1"].font = Font(name="Arial", bold=True, size=14, color=GREEN)
sm["A2"] = f"Generated {date.today().isoformat()} – system: Bite Basket (Flask / SQLite, MVC)"
sm["A2"].font = Font(name="Arial", italic=True, size=9)
hdr = ["Module", "Use cases", "Test cases", "Automated Pass", "Automated Fail", "Manual Pass", "Manual Fail", "Manual not yet run"]
for c, h in enumerate(hdr, 1):
    cell = sm.cell(4, c, h)
    cell.font = head_font; cell.fill = PatternFill("solid", fgColor=GREEN)
    cell.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center"); cell.border = border
modules = []
for t in results:
    if t["module"] not in [m[0] for m in modules]:
        modules.append((t["module"], set()))
    [m for m in modules if m[0] == t["module"]][0][1].add(t["uc"])
rng = lambda col: f"'Test Cases'!${col}${HR+1}:${col}${last}"
for i, (name, ucs) in enumerate(modules, 5):
    row = [name, ", ".join(sorted(ucs)),
           f'=COUNTIF({rng("B")},A{i})',
           f'=COUNTIFS({rng("B")},A{i},{rng("K")},"Pass")',
           f'=COUNTIFS({rng("B")},A{i},{rng("K")},"Fail")',
           f'=COUNTIFS({rng("B")},A{i},{rng("M")},"Pass")',
           f'=COUNTIFS({rng("B")},A{i},{rng("M")},"Fail")',
           f'=C{i}-F{i}-G{i}']
    for c, v in enumerate(row, 1):
        cell = sm.cell(i, c, v); cell.font = body_font; cell.border = border
        cell.alignment = Alignment(horizontal="left" if c <= 2 else "center", vertical="center", wrap_text=True)
tr = 5 + len(modules)
sm.cell(tr, 1, "TOTAL").font = Font(name="Arial", bold=True)
for c in range(3, 9):
    L = get_column_letter(c)
    cell = sm.cell(tr, c, f"=SUM({L}5:{L}{tr-1})")
    cell.font = Font(name="Arial", bold=True); cell.alignment = Alignment(horizontal="center")
for c in range(1, 9):
    sm.cell(tr, c).border = border; sm.cell(tr, c).fill = PatternFill("solid", fgColor=LIGHT)
for c, w in enumerate([28, 22, 12, 16, 16, 14, 14, 18], 1):
    sm.column_dimensions[get_column_letter(c)].width = w

# ---------------------------------------------------------------- Modules
md = wb.create_sheet("Modules")
md["A1"] = "Implemented modules (all worked and tested)"
md["A1"].font = Font(name="Arial", bold=True, size=14, color=GREEN)
mh = ["#", "Module name", "Use cases", "Controllers", "Models / services", "Views (HTML + Bootstrap)"]
mods = [
 (1, "Authentication", "UC-01, UC-02", "AuthController", "Customer, Admin, Account, EmailService", "register, login, forgot_password, reset_password"),
 (2, "Menu & Shopping Cart", "UC-03, UC-07", "MenuController, CartController", "FoodItem, Cart, CartItem", "menu, item_details, cart"),
 (3, "Checkout & Payment", "UC-04", "OrderController", "Orders, OrderItem, Transaction, PaymentGatewayService", "checkout, confirmation"),
 (4, "Order Tracking & Status", "UC-08, UC-06", "OrderController, AdminOrderController", "Orders, OrderItem, Transaction, NotificationService", "my_orders, order_details, admin/orders, admin/order_detail"),
 (5, "Admin Food Management", "UC-05", "AdminFoodController", "FoodItem", "admin/food_list, admin/food_form"),
 (6, "Admin Reports (Transactions & Customers)", "UC-09, UC-10", "AdminTransactionController, AdminCustomerController", "Transaction, Customer", "admin/transactions, admin/customers, admin/customer_detail, admin/dashboard"),
]
for c, h in enumerate(mh, 1):
    cell = md.cell(3, c, h); cell.font = head_font; cell.fill = PatternFill("solid", fgColor=GREEN); cell.border = border
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
for r, row in enumerate(mods, 4):
    for c, v in enumerate(row, 1):
        cell = md.cell(r, c, v); cell.font = body_font; cell.border = border; cell.alignment = wrap
for c, w in enumerate([5, 36, 16, 40, 46, 56], 1):
    md.column_dimensions[get_column_letter(c)].width = w

# ---------------------------------------------------------------- Test data
td = wb.create_sheet("Test Data")
td["A1"] = "Accounts and data to use while testing manually"
td["A1"].font = Font(name="Arial", bold=True, size=14, color=GREEN)
rows = [
 ("Admin login", "AdminEhab2006@gmail.com", "Maryam692400415"),
 ("Customer login", "EhabHussein2006@gmail.com", "Ehab692400415"),
 ("Credit card – approved", "4242 4242 4242 4242, any name, expiry 12/30, CVV 123", ""),
 ("Credit card – declined by bank", "4000 0000 0000 0002, expiry 12/30, CVV 123", ""),
 ("Credit card – invalid number", "4242 4242 4242 4241", ""),
 ("Digital wallet – approved", "01012345678, PIN 1234", ""),
 ("Digital wallet – declined", "01000000000 (ends with 0000), PIN 1234", ""),
 ("Valid new customer", "Omar Hassan / omar@example.com / Omar@2026x / 01099998888 / 5 Tahrir Square, Cairo", ""),
 ("Disabled item (hidden)", "Mango Ice Cream (Seasonal)", ""),
 ("Where e-mails / notifications go", "outbox/emails.log and outbox/notifications.log (demo mode also shows the reset link on screen)", ""),
]
for c, h in enumerate(["Item", "Value", "Password"], 1):
    cell = td.cell(3, c, h); cell.font = head_font; cell.fill = PatternFill("solid", fgColor=GREEN); cell.border = border
for r, row in enumerate(rows, 4):
    for c, v in enumerate(row, 1):
        cell = td.cell(r, c, v); cell.font = body_font; cell.border = border; cell.alignment = wrap
for c, w in enumerate([34, 80, 18], 1):
    td.column_dimensions[get_column_letter(c)].width = w

# ---------------------------------------------------------------- Video script
vs = wb.create_sheet("Video Script")
vs["A1"] = "Suggested order for the recorded manual test (≈ 12–15 minutes)"
vs["A1"].font = Font(name="Arial", bold=True, size=14, color=GREEN)
steps = [
 ("Start", "python app.py, open http://127.0.0.1:5000 – show the menu by category", "TC-16, TC-17"),
 ("Register", "Register a new customer; then try the same e-mail again; then invalid data", "TC-01, TC-02, TC-03"),
 ("Login", "Wrong password -> error; correct login; Reset Password flow", "TC-05, TC-07, TC-09, TC-10"),
 ("Cart", "Open an item, add to cart, edit quantity, remove item, empty cart", "TC-19, TC-20, TC-24, TC-26, TC-27"),
 ("Checkout – COD", "Checkout with Cash on Delivery, show the confirmation", "TC-31, TC-32"),
 ("Checkout – card", "Declined card -> failure message -> retry with valid card", "TC-35, TC-38"),
 ("Track", "My Orders, open the order, show the tracker", "TC-47, TC-48"),
 ("Admin – orders", "Log in as admin, set the order to Preparing, then Delivered with cash collected; show the customer page updating", "TC-51, TC-52, TC-56"),
 ("Admin – food", "Add an item, edit it, disable it (hidden for customers), delete confirmation", "TC-58, TC-60, TC-61, TC-62"),
 ("Admin – reports", "Transactions with date filter and revenue; customers search and details", "TC-66, TC-67, TC-72, TC-74"),
]
for c, h in enumerate(["Step", "What to do on camera", "Test cases covered"], 1):
    cell = vs.cell(3, c, h); cell.font = head_font; cell.fill = PatternFill("solid", fgColor=GREEN); cell.border = border
for r, row in enumerate(steps, 4):
    for c, v in enumerate(row, 1):
        cell = vs.cell(r, c, v); cell.font = body_font; cell.border = border; cell.alignment = wrap
for c, w in enumerate([20, 90, 34], 1):
    vs.column_dimensions[get_column_letter(c)].width = w

wb.move_sheet("Summary", offset=-1)
wb.save("Bite_Basket_Test_Cases.xlsx")
print("saved", len(results), "test cases")
