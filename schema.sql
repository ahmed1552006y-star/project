-- Bite Basket database schema (SRS Section 6, Tables 6.2 - 6.7)
CREATE TABLE IF NOT EXISTS Customer (
    CustomerID   INTEGER PRIMARY KEY AUTOINCREMENT,
    Name         TEXT NOT NULL,
    Email        TEXT NOT NULL UNIQUE,
    PasswordHash TEXT NOT NULL,
    Phone        TEXT NOT NULL,
    Address      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS Admin (
    AdminID      INTEGER PRIMARY KEY AUTOINCREMENT,
    Name         TEXT NOT NULL,
    Email        TEXT NOT NULL UNIQUE,
    PasswordHash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS FoodItem (
    FoodItemID       INTEGER PRIMARY KEY AUTOINCREMENT,
    ManagedByAdminID INTEGER NOT NULL REFERENCES Admin(AdminID),
    Name             TEXT NOT NULL,
    Category         TEXT NOT NULL,
    Price            NUMERIC NOT NULL CHECK (Price > 0),
    Description      TEXT,
    Ingredients      TEXT,
    ImageURL         TEXT,
    IsAvailable      INTEGER NOT NULL DEFAULT 1 CHECK (IsAvailable IN (0, 1))
);

CREATE TABLE IF NOT EXISTS Orders (
    OrderID          INTEGER PRIMARY KEY AUTOINCREMENT,
    CustomerID       INTEGER NOT NULL REFERENCES Customer(CustomerID),
    HandledByAdminID INTEGER REFERENCES Admin(AdminID),
    TotalAmount      NUMERIC NOT NULL,
    OrderStatus      TEXT NOT NULL DEFAULT 'Pending'
                     CHECK (OrderStatus IN ('Pending','Preparing','Out for Delivery','Delivered')),
    DeliveryAddress  TEXT NOT NULL,
    OrderDate        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS OrderItem (
    OrderItemID INTEGER PRIMARY KEY AUTOINCREMENT,
    OrderID     INTEGER NOT NULL REFERENCES Orders(OrderID) ON DELETE CASCADE,
    FoodItemID  INTEGER NOT NULL REFERENCES FoodItem(FoodItemID) ON DELETE RESTRICT,
    Quantity    INTEGER NOT NULL CHECK (Quantity > 0),
    Subtotal    NUMERIC NOT NULL
);

CREATE TABLE IF NOT EXISTS "Transaction" (
    TransactionID   INTEGER PRIMARY KEY AUTOINCREMENT,
    OrderID         INTEGER NOT NULL REFERENCES Orders(OrderID) ON DELETE CASCADE,
    PaymentMethod   TEXT NOT NULL CHECK (PaymentMethod IN ('Credit Card','Digital Wallet','COD')),
    PaymentStatus   TEXT NOT NULL CHECK (PaymentStatus IN ('Success','Failed','Pending')),
    Amount          NUMERIC NOT NULL,
    TransactionDate TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_orders_customer ON Orders(CustomerID);
CREATE INDEX IF NOT EXISTS idx_orderitem_order ON OrderItem(OrderID);
CREATE INDEX IF NOT EXISTS idx_tx_order ON "Transaction"(OrderID);
CREATE INDEX IF NOT EXISTS idx_tx_date ON "Transaction"(TransactionDate);
