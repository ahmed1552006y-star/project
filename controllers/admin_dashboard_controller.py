from flask import render_template

from database import get_db
from models import Customer, FoodItem, Orders, Transaction


class AdminDashboardController:
    def dashboard(self):
        counts = Orders.count_by_status()
        revenue = Transaction.calculate_revenue(Transaction.find_all())
        items = FoodItem.find_all()
        stats = {
            "orders": sum(counts.values()), "pending": counts["Pending"],
            "customers": len(Customer.find_all()), "revenue": revenue,
            "items": len(items), "disabled": sum(1 for i in items if not i.is_available),
        }
        return render_template("admin/dashboard.html", stats=stats, counts=counts,
                               recent=Orders.find_incoming()[:5])
