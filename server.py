import json
import html
import os
import re
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

import payfast


ROOT = Path(__file__).resolve().parent
DEFAULT_DATA_DIR = (
    Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    / "LYD23-Studios"
)
DATABASE = Path(os.environ.get(
    "ORDERS_DB_PATH",
    str(DEFAULT_DATA_DIR / "orders.sqlite3")
))
CATALOG_PATH = ROOT / "catalog.json"
MAX_REQUEST_BYTES = 64 * 1024
ALLOWED_COLORS = {"Black", "White"}
STANDARD_SIZES = {"XS", "S", "M", "L", "XL"}
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
DELIVERY_ESTIMATE = os.environ.get(
    "DELIVERY_ESTIMATE",
    "Delivery timeframe to be confirmed"
)


def catalog_prices_are_mock():
    return os.environ.get("CATALOG_PRICES_ARE_MOCK", "true").strip().lower() not in {
        "0",
        "false",
        "no",
    }


def load_catalog():
    with CATALOG_PATH.open("r", encoding="utf-8") as file:
        catalog = json.load(file)
    if not isinstance(catalog, list) or len(catalog) != 6:
        raise RuntimeError("catalog.json must define exactly six categories")
    for category in catalog:
        if (
            not isinstance(category, dict)
            or not isinstance(category.get("id"), str)
            or not isinstance(category.get("name"), str)
            or not isinstance(category.get("type"), str)
            or isinstance(category.get("price"), bool)
            or not isinstance(category.get("price"), int)
            or category["price"] < 1
            or not isinstance(category.get("products"), list)
            or not category["products"]
            or not all(isinstance(product, str) for product in category["products"])
        ):
            raise RuntimeError("catalog.json contains an invalid category")
    return catalog


CATALOG = load_catalog()
CATEGORIES = {category["id"]: category for category in CATALOG}


def configured_delivery_fee_minor():
    raw_fee = os.environ.get("DELIVERY_FEE_ZAR", "").strip()
    if not raw_fee:
        return None
    try:
        amount = Decimal(raw_fee)
    except InvalidOperation as error:
        raise RuntimeError("DELIVERY_FEE_ZAR must be a valid amount") from error
    if not amount.is_finite() or amount < 0:
        raise RuntimeError("DELIVERY_FEE_ZAR must be non-negative")
    try:
        return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except InvalidOperation as error:
        raise RuntimeError("DELIVERY_FEE_ZAR is too large") from error


def configured_payment_methods():
    raw_methods = os.environ.get(
        "PAYFAST_PAYMENT_METHODS",
        "Credit / debit cards,Bank / EFT transfer,Apple Pay",
    )
    labels = []
    for raw_method in raw_methods.split(","):
        label = raw_method.strip()
        if label and label not in labels:
            labels.append(label)
    return labels


DELIVERY_FEE_MINOR = configured_delivery_fee_minor()


def payfast_settings():
    mode = os.environ.get("PAYFAST_MODE", "sandbox").strip().lower()
    public_base_url = os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/")
    parsed_base_url = urlparse(public_base_url)
    has_public_https_url = (
        parsed_base_url.scheme == "https"
        and bool(parsed_base_url.hostname)
        and parsed_base_url.path in {"", "/"}
        and not parsed_base_url.username
        and not parsed_base_url.password
        and not parsed_base_url.query
        and not parsed_base_url.fragment
    )
    credentials = {
        "merchant_id": os.environ.get("PAYFAST_MERCHANT_ID", "").strip(),
        "merchant_key": os.environ.get("PAYFAST_MERCHANT_KEY", "").strip(),
        "passphrase": os.environ.get("PAYFAST_PASSPHRASE", "").strip(),
    }
    credentials_ready = all(credentials.values())
    valid_mode = mode in {"sandbox", "production"}
    ready = (
        valid_mode
        and credentials_ready
        and has_public_https_url
        and DELIVERY_FEE_MINOR is not None
        and not catalog_prices_are_mock()
    )
    base_url = (
        "https://sandbox.payfast.co.za"
        if mode == "sandbox"
        else "https://www.payfast.co.za"
    )
    validation_url = base_url + "/eng/query/validate"
    return {
        "mode": mode,
        "publicBaseUrl": public_base_url,
        "credentials": credentials,
        "ready": ready,
        "baseUrl": base_url,
        "validationUrl": validation_url,
        "paymentMethods": configured_payment_methods(),
    }


def connect_database():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with closing(connect_database()) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference TEXT NOT NULL UNIQUE,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL,
                    customer_json TEXT NOT NULL,
                    items_json TEXT NOT NULL,
                    subtotal_minor INTEGER NOT NULL,
                    delivery_minor INTEGER,
                    total_minor INTEGER,
                    created_at TEXT NOT NULL,
                    currency TEXT NOT NULL DEFAULT 'ZAR',
                    payment_status TEXT NOT NULL DEFAULT 'not_started',
                    payment_id TEXT,
                    payment_updated_at TEXT
                )
            """)
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(orders)")
            }
            migrations = {
                "currency": "ALTER TABLE orders ADD COLUMN currency TEXT NOT NULL DEFAULT 'ZAR'",
                "payment_status": "ALTER TABLE orders ADD COLUMN payment_status TEXT NOT NULL DEFAULT 'not_started'",
                "payment_id": "ALTER TABLE orders ADD COLUMN payment_id TEXT",
                "payment_updated_at": "ALTER TABLE orders ADD COLUMN payment_updated_at TEXT",
            }
            for name, statement in migrations.items():
                if name not in columns:
                    connection.execute(statement)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS payfast_notifications (
                    pf_payment_id TEXT NOT NULL,
                    payment_status TEXT NOT NULL,
                    order_reference TEXT NOT NULL,
                    received_at TEXT NOT NULL,
                    PRIMARY KEY (pf_payment_id, payment_status)
                )
            """)


def json_response(handler, status, payload):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def validate_text(value, label, maximum=200):
    if not isinstance(value, str):
        raise ValueError(f"{label} is required")
    result = value.strip()
    if not result or len(result) > maximum:
        raise ValueError(f"{label} is required and must be under {maximum} characters")
    return result


def validate_order(payload, request_idempotency_key=None):
    if not isinstance(payload, dict):
        raise ValueError("Request body must be an object")

    customer_payload = payload.get("customer")
    if not isinstance(customer_payload, dict):
        raise ValueError("Customer details are required")

    customer = {
        "fullName": validate_text(customer_payload.get("fullName"), "Full name"),
        "email": validate_text(customer_payload.get("email"), "Email", 254).lower(),
        "phone": validate_text(customer_payload.get("phone"), "Phone", 40),
        "address": validate_text(customer_payload.get("address"), "Address"),
        "city": validate_text(customer_payload.get("city"), "City", 100),
        "province": validate_text(customer_payload.get("province"), "Province", 100),
        "postalCode": validate_text(customer_payload.get("postalCode"), "Postal code", 20),
    }

    if not EMAIL_PATTERN.fullmatch(customer["email"]):
        raise ValueError("A valid email address is required")
    if not re.search(r"\d", customer["phone"]) or len(customer["phone"]) < 7:
        raise ValueError("A valid contact number is required")

    raw_items = payload.get("items")
    if not isinstance(raw_items, list) or not raw_items or len(raw_items) > 30:
        raise ValueError("Order must contain between 1 and 30 product lines")

    item_map = {}
    for submitted in raw_items:
        if not isinstance(submitted, dict):
            raise ValueError("Each item must be an object")

        category_id = submitted.get("categoryId")
        name = submitted.get("name")
        color = submitted.get("color")
        size = submitted.get("size")
        quantity = submitted.get("quantity")

        if not isinstance(category_id, str):
            raise ValueError("An item category is invalid")
        category = CATEGORIES.get(category_id)
        if not category or not isinstance(name, str) or name not in category["products"]:
            raise ValueError("An item is not in the current catalog")
        if not isinstance(color, str) or color not in ALLOWED_COLORS:
            raise ValueError("Unsupported product colour")
        if not isinstance(size, str):
            raise ValueError("Unsupported product size")
        allowed_sizes = {"One Size"} if category["id"] == "caps" else STANDARD_SIZES
        if size not in allowed_sizes:
            raise ValueError("Unsupported product size")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= 99:
            raise ValueError("Quantity must be a whole number between 1 and 99")

        key = (category["id"], name, color, size)
        if key in item_map:
            item_map[key]["quantity"] += quantity
        else:
            item_map[key] = {
                "categoryId": category["id"],
                "categoryName": category["name"],
                "name": name,
                "type": category["type"],
                "color": color,
                "size": size,
                "quantity": quantity,
                "unitPriceMinor": int(category["price"]) * 100,
            }

        if item_map[key]["quantity"] > 99:
            raise ValueError("Combined item quantity cannot exceed 99")

    items = list(item_map.values())
    subtotal_minor = sum(
        item["unitPriceMinor"] * item["quantity"] for item in items
    )
    delivery_minor = DELIVERY_FEE_MINOR
    total_minor = (
        subtotal_minor + delivery_minor
        if delivery_minor is not None
        else None
    )

    body_key = payload.get("idempotencyKey")
    if (
        body_key is not None
        and request_idempotency_key is not None
        and body_key != request_idempotency_key
    ):
        raise ValueError("Idempotency keys do not match")
    idempotency_key = request_idempotency_key or body_key
    if not isinstance(idempotency_key, str) or not re.fullmatch(
        r"[A-Za-z0-9._:-]{12,100}", idempotency_key
    ):
        raise ValueError("A valid idempotency key is required")

    return customer, items, subtotal_minor, delivery_minor, total_minor, idempotency_key


def order_response(row):
    return {
        "reference": row["reference"],
        "status": row["status"],
        "paymentStatus": row["payment_status"],
        "customer": json.loads(row["customer_json"]),
        "items": json.loads(row["items_json"]),
        "subtotalMinor": row["subtotal_minor"],
        "deliveryFeeMinor": row["delivery_minor"],
        "totalMinor": row["total_minor"],
        "currency": row["currency"],
        "createdAt": row["created_at"],
    }


def public_order_status(row):
    return {
        "reference": row["reference"],
        "status": row["status"],
        "paymentStatus": row["payment_status"],
        "items": json.loads(row["items_json"]),
        "subtotalMinor": row["subtotal_minor"],
        "deliveryFeeMinor": row["delivery_minor"],
        "totalMinor": row["total_minor"],
        "currency": row["currency"],
    }


def build_payfast_fields(order, settings):
    customer = json.loads(order["customer_json"])
    name_parts = customer["fullName"].split()
    fields = {
        "merchant_id": settings["credentials"]["merchant_id"],
        "merchant_key": settings["credentials"]["merchant_key"],
        "return_url": (
            settings["publicBaseUrl"]
            + "/?payment=return&reference="
            + order["reference"]
        ),
        "cancel_url": (
            settings["publicBaseUrl"]
            + "/payfast/cancel/"
            + order["reference"]
        ),
        "notify_url": settings["publicBaseUrl"] + "/payfast/itn",
        "name_first": name_parts[0],
        "name_last": " ".join(name_parts[1:]),
        "email_address": customer["email"],
        "cell_number": customer["phone"],
        "m_payment_id": order["reference"],
        "amount": "{0:.2f}".format(Decimal(order["total_minor"]) / 100),
        "item_name": "LYD 23 Studios order " + order["reference"],
        "item_description": "LYD 23 Studios clothing order",
        "custom_str1": order["reference"],
        "currency": "ZAR",
    }
    fields["signature"] = payfast.generate_form_signature(
        fields,
        settings["credentials"]["passphrase"],
    )
    return fields


def payment_handoff_html(action_url, fields):
    inputs = "\n".join(
        '<input type="hidden" name="{0}" value="{1}">'.format(
            html.escape(name, quote=True),
            html.escape(value, quote=True),
        )
        for name, value in fields.items()
    )
    safe_action = html.escape(action_url, quote=True)
    template = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="referrer" content="no-referrer">
  <title>Continue to PayFast — LYD 23 Studios</title>
  <style>
    :root { color-scheme: light; font-family: Arial, sans-serif; color: #191916; background: #f3efe5; }
    body { min-height: 100vh; margin: 0; display: grid; place-items: center; }
    main { width: min(440px, calc(100% - 40px)); padding: 38px; border: 1px solid #d6d1c7; border-radius: 18px; background: #f8f6f0; box-shadow: 0 20px 60px #19191618; text-align: center; }
    h1 { margin: 0 0 12px; font-size: 30px; letter-spacing: -.05em; }
    p { color: #68675f; line-height: 1.7; }
    button { min-height: 52px; width: 100%; margin-top: 20px; border: 1px solid #191916; border-radius: 8px; background: #191916; color: white; font-weight: 700; cursor: pointer; }
    a { display: inline-block; margin-top: 18px; color: #191916; }
  </style>
</head>
<body>
  <main>
    <p>LYD 23 STUDIOS / SECURE CHECKOUT</p>
    <h1>Continue to PayFast</h1>
    <p>You will complete payment on PayFast. Available payment methods depend on the merchant account.</p>
    <form method="post" action="{ACTION}">
      {FIELDS}
      <button type="submit">Continue securely</button>
    </form>
    <a href="/">Return to LYD 23 Studios</a>
  </main>
</body>
</html>"""
    return template.replace("{ACTION}", safe_action).replace("{FIELDS}", inputs)


def record_payment_cancel(reference):
    with closing(connect_database()) as connection:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("""
                UPDATE orders
                SET status = 'payment_cancelled',
                    payment_status = 'cancelled',
                    payment_updated_at = ?
                WHERE reference = ? AND payment_status != 'paid'
            """, (datetime.now(timezone.utc).isoformat(), reference))


def validate_payfast_server_side(pairs, fields, settings):
    parameter_string = payfast.notification_parameter_string(pairs)
    request = Request(
        settings["validationUrl"],
        data=parameter_string.encode("utf-8"),
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "LYD23-Studios-PayFast-ITN/1.0",
        },
        method="POST",
    )
    with urlopen(request, timeout=10) as response:
        validation = response.read(64).decode("ascii", errors="strict").strip()
    if validation != "VALID":
        raise payfast.PayFastError("PayFast server validation failed")
    return fields["payment_status"].upper()


class StoreHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, format_string, *args):
        print("%s - %s" % (self.address_string(), format_string % args))

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            json_response(self, 200, {"ok": True})
            return
        if path == "/api/catalog":
            json_response(self, 200, CATALOG)
            return
        if path == "/api/config":
            settings = payfast_settings()
            json_response(self, 200, {
                "currency": "ZAR",
                "deliveryFeeZar": (
                    DELIVERY_FEE_MINOR / 100
                    if DELIVERY_FEE_MINOR is not None
                    else None
                ),
                "deliveryEstimate": DELIVERY_ESTIMATE,
                "paymentEnabled": settings["ready"],
                "paymentProvider": "PayFast",
                "paymentMode": settings["mode"],
                "paymentMethods": settings["paymentMethods"],
                "paymentMessage": (
                    "Secure PayFast checkout is ready."
                    if settings["ready"]
                    else "Online payment is unavailable until real catalog prices, delivery, PayFast credentials, and a public HTTPS URL are configured."
                ),
                "pricesAreMock": catalog_prices_are_mock(),
            })
            return
        order_status_match = re.fullmatch(
            r"/api/orders/(LYD-[A-F0-9]{32})/status",
            path,
        )
        if order_status_match:
            with closing(connect_database()) as connection:
                row = connection.execute(
                    "SELECT * FROM orders WHERE reference = ?",
                    (order_status_match.group(1),),
                ).fetchone()
            if row is None:
                json_response(self, 404, {"error": "Order not found"})
            else:
                json_response(self, 200, public_order_status(row))
            return
        checkout_match = re.fullmatch(
            r"/payfast/checkout/(LYD-[A-F0-9]{32})",
            path,
        )
        if checkout_match:
            settings = payfast_settings()
            if not settings["ready"]:
                json_response(self, 503, {
                    "error": "PayFast checkout is not configured for live use."
                })
                return
            reference = checkout_match.group(1)
            with closing(connect_database()) as connection:
                with connection:
                    connection.execute("BEGIN IMMEDIATE")
                    row = connection.execute(
                        "SELECT * FROM orders WHERE reference = ?",
                        (reference,),
                    ).fetchone()
                    if row is None or row["total_minor"] is None:
                        json_response(self, 404, {"error": "Payable order not found"})
                        return
                    if row["payment_status"] == "paid":
                        json_response(self, 409, {"error": "This order is already paid"})
                        return
                    fields = build_payfast_fields(row, settings)
                    connection.execute("""
                        UPDATE orders
                        SET status = 'payment_pending',
                            payment_status = 'pending',
                            payment_updated_at = ?
                        WHERE reference = ? AND payment_status != 'paid'
                    """, (datetime.now(timezone.utc).isoformat(), reference))
            body = payment_handoff_html(
                settings["baseUrl"] + "/eng/process",
                fields,
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; "
                "form-action https://www.payfast.co.za https://sandbox.payfast.co.za; "
                "base-uri 'none'; frame-ancestors 'none'",
            )
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)
            return
        cancel_match = re.fullmatch(
            r"/payfast/cancel/(LYD-[A-F0-9]{32})",
            path,
        )
        if cancel_match:
            reference = cancel_match.group(1)
            record_payment_cancel(reference)
            self.send_response(302)
            self.send_header(
                "Location",
                "/?payment=cancelled&reference=" + reference,
            )
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        if path.startswith("/api/"):
            json_response(self, 404, {"error": "API route not found"})
            return
        super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/payfast/itn":
            self.handle_payfast_itn()
            return
        if path != "/api/orders":
            json_response(self, 404, {"error": "API route not found"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length <= 0 or content_length > MAX_REQUEST_BYTES:
                raise ValueError("Request body size is invalid")
            if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                raise ValueError("Content-Type must be application/json")
            payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
            customer, items, subtotal, delivery, total, key = validate_order(
                payload,
                self.headers.get("Idempotency-Key")
            )
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as error:
            json_response(self, 400, {"error": str(error)})
            return

        try:
            with closing(connect_database()) as connection:
                with connection:
                    connection.execute("BEGIN IMMEDIATE")
                    existing = connection.execute(
                        "SELECT * FROM orders WHERE idempotency_key = ?",
                        (key,)
                    ).fetchone()
                    if existing:
                        existing_order = order_response(existing)
                        row = None
                    else:
                        existing_order = None
                        reference = "LYD-" + secrets.token_hex(16).upper()
                        created_at = datetime.now(timezone.utc).isoformat()
                        connection.execute("""
                            INSERT INTO orders (
                                reference, idempotency_key, status, customer_json,
                                items_json, subtotal_minor, delivery_minor, total_minor,
                                created_at, currency, payment_status
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            reference,
                            key,
                            "awaiting_payment",
                            json.dumps(customer, ensure_ascii=False),
                            json.dumps(items, ensure_ascii=False),
                            subtotal,
                            delivery,
                            total,
                            created_at,
                            "ZAR",
                            "not_started",
                        ))
                        row = connection.execute(
                            "SELECT * FROM orders WHERE reference = ?",
                            (reference,)
                        ).fetchone()
            if existing_order:
                json_response(self, 200, existing_order)
                return
            json_response(self, 201, order_response(row))
        except sqlite3.Error:
            self.log_error("Could not save order to SQLite")
            json_response(self, 500, {"error": "Order could not be recorded"})

    def handle_payfast_itn(self):
        settings = payfast_settings()
        if not settings["ready"]:
            self.send_error(503, "PayFast integration is not configured")
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length <= 0 or content_length > MAX_REQUEST_BYTES:
                raise payfast.PayFastError("Notification size is invalid")
            content_type = self.headers.get("Content-Type", "")
            if content_type.split(";")[0].strip().lower() != "application/x-www-form-urlencoded":
                raise payfast.PayFastError("Notification content type is invalid")
            raw_body = self.rfile.read(content_length)
            pairs, fields = payfast.parse_notification(raw_body)
            payfast.verify_notification_signature(
                pairs,
                fields,
                settings["credentials"]["passphrase"],
            )
            if not payfast.is_payfast_source_ip(self.client_address[0]):
                raise payfast.PayFastError("Notification source is not PayFast")

            reference = fields.get("m_payment_id", "")
            if not re.fullmatch(r"LYD-[A-F0-9]{32}", reference):
                raise payfast.PayFastError("Notification order reference is invalid")
            with closing(connect_database()) as connection:
                row = connection.execute(
                    "SELECT * FROM orders WHERE reference = ?",
                    (reference,),
                ).fetchone()
            if row is None or row["total_minor"] is None:
                raise payfast.PayFastError("Notification order was not found")

            payment_status = payfast.validate_notification_fields(fields, {
                "merchant_id": settings["credentials"]["merchant_id"],
                "reference": reference,
                "total_minor": row["total_minor"],
                "currency": row["currency"],
            })
            validate_payfast_server_side(pairs, fields, settings)
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as error:
            self.log_error("Rejected PayFast notification: %s", error)
            self.send_error(400, str(error))
            return
        except (OSError, TimeoutError) as error:
            self.log_error("PayFast notification validation unavailable: %s", error)
            self.send_error(503, "PayFast notification could not be validated")
            return

        try:
            with closing(connect_database()) as connection:
                with connection:
                    connection.execute("BEGIN IMMEDIATE")
                    existing_payment = connection.execute(
                        "SELECT order_reference FROM payfast_notifications "
                        "WHERE pf_payment_id = ? LIMIT 1",
                        (fields["pf_payment_id"],),
                    ).fetchone()
                    if (
                        existing_payment
                        and existing_payment["order_reference"] != reference
                    ):
                        raise payfast.PayFastError(
                            "PayFast transaction is already linked to another order"
                        )

                    connection.execute("""
                        INSERT OR IGNORE INTO payfast_notifications (
                            pf_payment_id, payment_status, order_reference, received_at
                        ) VALUES (?, ?, ?, ?)
                    """, (
                        fields["pf_payment_id"],
                        payment_status.lower(),
                        reference,
                        datetime.now(timezone.utc).isoformat(),
                    ))
                    current = connection.execute(
                        "SELECT payment_status FROM orders WHERE reference = ?",
                        (reference,),
                    ).fetchone()
                    if current["payment_status"] != "paid":
                        status_map = {
                            "COMPLETE": ("paid", "paid"),
                            "FAILED": ("payment_failed", "failed"),
                            "PENDING": ("payment_pending", "pending"),
                            "CANCELLED": ("payment_cancelled", "cancelled"),
                        }
                        order_status, payment_state = status_map[payment_status]
                        connection.execute("""
                            UPDATE orders
                            SET status = ?, payment_status = ?, payment_id = ?,
                                payment_updated_at = ?
                            WHERE reference = ?
                        """, (
                            order_status,
                            payment_state,
                            fields["pf_payment_id"],
                            datetime.now(timezone.utc).isoformat(),
                            reference,
                        ))
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", "2")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b"OK")
        except payfast.PayFastError as error:
            self.log_error("Rejected PayFast notification: %s", error)
            self.send_error(400, str(error))
        except sqlite3.Error as error:
            self.log_error("Could not record PayFast notification: %s", error)
            self.send_error(500, "Payment status could not be recorded")


def main():
    initialize_database()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer((host, port), StoreHandler)
    print(f"LYD 23 Studios running at http://{host}:{port}")
    print(f"SQLite order database: {DATABASE}")
    server.serve_forever()


if __name__ == "__main__":
    main()
