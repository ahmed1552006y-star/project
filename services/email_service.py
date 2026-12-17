"""E-mail service (simulated): messages are appended to outbox/emails.log."""
import os
from datetime import datetime

from flask import current_app


class EmailService:
    def send_verification_email(self, email, token, link):
        folder = current_app.config["OUTBOX_DIR"]
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "emails.log"), "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] To: {email}\n"
                    f"Subject: Bite Basket - verify your password reset\n"
                    f"Open this link to choose a new password: {link}\n\n")
        return True
