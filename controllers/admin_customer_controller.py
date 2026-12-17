from flask import abort, render_template, request

from models import Customer, Orders


class AdminCustomerController:
    # ---------- UC-10 ----------
    def get_customers(self):
        keyword = (request.args.get("q") or "").strip()
        customers = Customer.search(keyword) if keyword else Customer.find_all()
        return render_template("admin/customers.html", customers=customers, keyword=keyword)

    def get_customer_details(self, customer_id):
        customer = Customer.find_by_id(customer_id) or abort(404)
        return render_template("admin/customer_detail.html", customer=customer,
                               orders=Orders.find_by_customer(customer.id))
