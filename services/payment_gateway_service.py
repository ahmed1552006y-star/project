"""Payment Gateway service (simulated).

Strategy pattern: every payment method has its own strategy class that knows
how to validate its details and how the (simulated) gateway answers. No card
data is ever stored - details exist only for the duration of the request.

Test data for the demo / test cases:
  Credit Card  4242 4242 4242 4242, any future expiry (MM/YY), CVV 3-4 digits -> approved
               4000 0000 0000 0002 -> declined by the bank
  Digital Wallet  any 11-digit wallet number + PIN 4-6 digits -> approved
                  wallet number ending in 0000 -> declined (insufficient balance)
"""
import re
from abc import ABC, abstractmethod
from datetime import date


def _luhn_ok(number):
    total, alt = 0, False
    for ch in reversed(number):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


class PaymentStrategy(ABC):
    method = ""

    @abstractmethod
    def validate(self, details):
        """Return an error message for missing/badly formatted details, else None."""

    @abstractmethod
    def charge(self, amount, details):
        """Return {'approved': bool, 'message': str}."""


class CreditCardStrategy(PaymentStrategy):
    method = "Credit Card"

    @staticmethod
    def _number(details):
        return re.sub(r"[\s\-]", "", details.get("card_number") or "")

    def validate(self, details):
        number = self._number(details)
        if not re.fullmatch(r"\d{13,19}", number):
            return "Enter a valid card number."
        if not (details.get("card_name") or "").strip():
            return "Enter the name on the card."
        m = re.fullmatch(r"(\d{2})\s*/\s*(\d{2})", (details.get("card_expiry") or "").strip())
        if not m or not 1 <= int(m.group(1)) <= 12:
            return "Enter the expiry date as MM/YY."
        if not re.fullmatch(r"\d{3,4}", (details.get("card_cvv") or "").strip()):
            return "Enter the 3 or 4 digit CVV."
        return None

    def charge(self, amount, details):
        number = self._number(details)
        m = re.fullmatch(r"(\d{2})\s*/\s*(\d{2})", details["card_expiry"].strip())
        month, year = int(m.group(1)), 2000 + int(m.group(2))
        today = date.today()
        if (year, month) < (today.year, today.month):
            return {"approved": False, "message": "The card has expired."}
        if not _luhn_ok(number):
            return {"approved": False, "message": "The card number is not valid."}
        if number == "4000000000000002":
            return {"approved": False, "message": "The card was declined by the bank."}
        return {"approved": True, "message": "Payment approved."}


class DigitalWalletStrategy(PaymentStrategy):
    method = "Digital Wallet"

    def validate(self, details):
        if not re.fullmatch(r"\d{11}", re.sub(r"\s", "", details.get("wallet_number") or "")):
            return "Enter your 11-digit wallet number."
        if not re.fullmatch(r"\d{4,6}", (details.get("wallet_pin") or "").strip()):
            return "Enter your wallet PIN (4 to 6 digits)."
        return None

    def charge(self, amount, details):
        number = re.sub(r"\s", "", details["wallet_number"])
        if number.endswith("0000"):
            return {"approved": False, "message": "Insufficient wallet balance."}
        return {"approved": True, "message": "Payment approved."}


class CashOnDeliveryStrategy(PaymentStrategy):
    method = "COD"

    def validate(self, details):
        return None

    def charge(self, amount, details):               # never called: COD has no online payment
        return {"approved": True, "message": "Pay in cash on delivery."}


class PaymentGatewayService:
    STRATEGIES = {s.method: s for s in (CreditCardStrategy(), DigitalWalletStrategy(), CashOnDeliveryStrategy())}

    @classmethod
    def validate_details(cls, method, details):
        strategy = cls.STRATEGIES.get(method)
        if strategy is None:
            return "Please select a payment method."
        return strategy.validate(details)

    def charge(self, method, amount, details):
        return self.STRATEGIES[method].charge(amount, details)
