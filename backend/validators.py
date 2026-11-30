"""Girdi doğrulama (sunumdaki Zod karşılığı). Hatalar 422 ve alan bazlı mesajlarla döner."""
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

from utils import ApiError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
PHONE_RE = re.compile(r"^\+?[0-9 ()\-]{7,20}$")


class Validator:
    def __init__(self, data, partial: bool = False):
        self.data = data if isinstance(data, dict) else {}
        self.partial = partial
        self.out: dict = {}
        self.errors: dict = {}
        if not isinstance(data, dict):
            self.errors["_body"] = "A JSON object is required."

    def _present(self, key, required):
        if key in self.data and self.data[key] is not None and self.data[key] != "":
            return True
        if key in self.data and self.partial and not required:
            # Kısmi güncellemede açıkça gönderilen boş değer = alanı temizle
            self.out[key] = None
            return False
        if required and not self.partial:
            self.errors[key] = "This field is required."
        elif required and self.partial and key in self.data:
            self.errors[key] = "This field is required."
        return False

    def string(self, key, max_len, required=True, min_len=1):
        if not self._present(key, required):
            if not required and not self.partial:
                self.out[key] = None
            return self
        v = self.data[key]
        if not isinstance(v, str):
            self.errors[key] = "Must be text."
            return self
        v = " ".join(v.split()) if max_len <= 120 else v.strip()
        if len(v) < min_len:
            self.errors[key] = f"Must be at least {min_len} characters."
        elif len(v) > max_len:
            self.errors[key] = f"Must be at most {max_len} characters."
        else:
            self.out[key] = v
        return self

    def password(self, key, minimum=1):
        if not self._present(key, True):
            return self
        value = self.data[key]
        if not isinstance(value, str) or len(value) < minimum or len(value.encode("utf-8")) > 72:
            self.errors[key] = f"Password must contain at least {minimum} characters and at most 72 UTF-8 bytes."
        else:
            self.out[key] = value
        return self

    def integer(self, key, minimum=None, maximum=None, required=True):
        if not self._present(key, required):
            if not required and not self.partial:
                self.out[key] = None
            return self
        v = self.data[key]
        if isinstance(v, bool) or not isinstance(v, (int, str)) or (isinstance(v, str) and not v.strip().lstrip("-").isdigit()):
            self.errors[key] = "Must be a whole number."
            return self
        v = int(v)
        if minimum is not None and v < minimum or maximum is not None and v > maximum:
            self.errors[key] = f"Must be between {minimum} and {maximum}."
        else:
            self.out[key] = v
        return self

    def decimal(self, key, minimum="0", maximum="9999.99", required=True):
        if not self._present(key, required):
            return self
        try:
            v = Decimal(str(self.data[key]).replace(",", ".")).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            self.errors[key] = "Must be a number."
            return self
        if not v.is_finite() or v < Decimal(minimum) or v > Decimal(maximum):
            self.errors[key] = f"Must be between {minimum} and {maximum}."
        else:
            self.out[key] = v
        return self

    def boolean(self, key, default=False):
        if key in self.data:
            v = self.data[key]
            if isinstance(v, bool) or v in (0, 1):
                self.out[key] = bool(v)
            else:
                self.errors[key] = "Must be true or false."
        elif not self.partial:
            self.out[key] = default
        return self

    def email(self, key, required=True):
        self.string(key, 100, required)
        if key in self.out and self.out[key] and not EMAIL_RE.match(self.out[key]):
            self.errors[key] = "Enter a valid email address."
        return self

    def phone(self, key, required=True):
        self.string(key, 20, required)
        if key in self.out and self.out[key] and not PHONE_RE.match(self.out[key]):
            self.errors[key] = "Enter a valid phone number."
        return self

    def enum(self, key, choices, required=True):
        if not self._present(key, required):
            return self
        if self.data[key] not in choices:
            self.errors[key] = "Must be one of: " + ", ".join(choices) + "."
        else:
            self.out[key] = self.data[key]
        return self

    def datetime(self, key, required=True):
        if not self._present(key, required):
            return self
        raw = str(self.data[key]).strip().replace("Z", "")
        for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                self.out[key] = datetime.strptime(raw, fmt)
                return self
            except ValueError:
                continue
        self.errors[key] = "Enter a valid date and time."
        return self

    def id_list(self, key, max_items=30):
        if key not in self.data:
            if not self.partial:
                self.out[key] = []
            return self
        v = self.data[key]
        if not isinstance(v, list) or len(v) > max_items or not all(isinstance(i, int) and not isinstance(i, bool) for i in v):
            self.errors[key] = "Must be a list of ids."
        else:
            self.out[key] = sorted(set(v))
        return self

    def done(self):
        if self.errors:
            raise ApiError(422, "Please check the highlighted fields.", self.errors)
        return self.out
