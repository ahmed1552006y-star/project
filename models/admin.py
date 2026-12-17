from .account import Account


class Admin(Account):
    table = "Admin"
    id_col = "AdminID"
    role = "admin"
