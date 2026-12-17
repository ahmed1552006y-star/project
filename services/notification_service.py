"""Order-status notifications (simulated): written to outbox/notifications.log.

The customer also sees the new status on the order page, which refreshes itself.
"""
import os
from datetime import datetime

from flask import current_app


class NotificationService:
    def notify_customer(self, order, status):
        folder = current_app.config["OUTBOX_DIR"]
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "notifications.log"), "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] Customer #{order.customer_id}: "
                    f"your order #{order.id} is now '{status}'\n")
        return True
