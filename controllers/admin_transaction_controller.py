from datetime import datetime

from flask import flash, render_template, request

from models import Transaction


def _parse(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return None


class AdminTransactionController:
    # ---------- UC-09 ----------
    def get_transactions(self):
        date_from = _parse(request.args.get("from"))
        date_to = _parse(request.args.get("to"))
        filtered = False
        if date_from or date_to:
            date_from = date_from or date_to              # a single date = that one day
            date_to = date_to or date_from
            if date_from > date_to:
                flash("The start date must not be after the end date.", "danger")
                transactions = Transaction.find_all()
            else:
                filtered = True
                transactions = Transaction.find_by_date(date_from, date_to)
        else:
            transactions = Transaction.find_all()
        revenue = Transaction.calculate_revenue(transactions)
        return render_template("admin/transactions.html", transactions=transactions, revenue=revenue,
                               filtered=filtered, date_from=date_from or "", date_to=date_to or "")
