import hashlib
import json
import os
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch
from urllib.parse import quote_plus, urlencode
from urllib.request import Request, urlopen

import payfast
import server as backend


class StoreApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_database = backend.DATABASE
        cls.original_delivery_fee = backend.DELIVERY_FEE_MINOR
        cls.temp_directory = tempfile.TemporaryDirectory()
        backend.DATABASE = Path(cls.temp_directory.name) / "orders.sqlite3"
        backend.DELIVERY_FEE_MINOR = None
        backend.initialize_database()
        cls.http_server = backend.ThreadingHTTPServer(
            ("127.0.0.1", 0),
            backend.StoreHandler
        )
        cls.server_thread = threading.Thread(
            target=cls.http_server.serve_forever,
            daemon=True
        )
        cls.server_thread.start()
        cls.base_url = "http://127.0.0.1:{0}".format(
            cls.http_server.server_address[1]
        )

    @classmethod
    def tearDownClass(cls):
        cls.http_server.shutdown()
        cls.http_server.server_close()
        cls.server_thread.join()
        backend.DATABASE = cls.original_database
        backend.DELIVERY_FEE_MINOR = cls.original_delivery_fee
        cls.temp_directory.cleanup()

    def request_json(self, path, payload=None, idempotency_key=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        status, response_body, _ = self.request(path, data, headers)
        return status, json.loads(response_body)

    def request(self, path, data=None, headers=None):
        request = Request(self.base_url + path, data=data, headers=headers or {})
        try:
            with urlopen(request) as response:
                return response.status, response.read(), response.headers
        except HTTPError as error:
            with error:
                return error.code, error.read(), error.headers

    def valid_order(self):
        return {
            "idempotencyKey": "store-api-test-order-001",
            "customer": {
                "fullName": "Test Customer",
                "email": "customer@example.com",
                "phone": "+27123456789",
                "address": "10 Example Street",
                "city": "Johannesburg",
                "province": "Gauteng",
                "postalCode": "2000"
            },
            "items": [{
                "categoryId": "short",
                "name": "Essential Short Sleeve",
                "color": "Black",
                "size": "M",
                "quantity": 2,
                "unitPriceMinor": 1
            }]
        }

    def test_order_uses_catalog_price_and_retries_idempotently(self):
        payload = self.valid_order()
        status, created = self.request_json(
            "/api/orders",
            payload,
            payload["idempotencyKey"]
        )
        self.assertEqual(status, 201)
        self.assertEqual(created["items"][0]["unitPriceMinor"], 69900)
        self.assertEqual(created["subtotalMinor"], 139800)
        self.assertIsNone(created["deliveryFeeMinor"])
        self.assertIsNone(created["totalMinor"])

        retry_status, retried = self.request_json(
            "/api/orders",
            payload,
            payload["idempotencyKey"]
        )
        self.assertEqual(retry_status, 200)
        self.assertEqual(retried["reference"], created["reference"])

        with closing(backend.connect_database()) as connection:
            order_count = connection.execute(
                "SELECT COUNT(*) FROM orders WHERE idempotency_key = ?",
                (payload["idempotencyKey"],)
            ).fetchone()[0]
        self.assertEqual(order_count, 1)

    def test_invalid_item_is_rejected(self):
        payload = self.valid_order()
        payload["idempotencyKey"] = "store-api-test-invalid-001"
        payload["items"][0]["categoryId"] = []

        status, response = self.request_json(
            "/api/orders",
            payload,
            payload["idempotencyKey"]
        )
        self.assertEqual(status, 400)
        self.assertIn("category", response["error"].lower())

    def test_configuration_keeps_payment_and_delivery_unconfigured(self):
        status, config = self.request_json("/api/config")
        self.assertEqual(status, 200)
        self.assertIsNone(config["deliveryFeeZar"])
        self.assertFalse(config["paymentEnabled"])
        self.assertTrue(config["pricesAreMock"])
        self.assertEqual(config["paymentMethods"], [
            "Credit / debit cards",
            "Bank / EFT transfer",
            "Apple Pay",
        ])

    def test_configured_delivery_fee_is_included_in_total(self):
        backend.DELIVERY_FEE_MINOR = 8500
        payload = self.valid_order()
        payload["idempotencyKey"] = "store-api-test-fee-001"

        try:
            status, order = self.request_json(
                "/api/orders",
                payload,
                payload["idempotencyKey"]
            )
        finally:
            backend.DELIVERY_FEE_MINOR = None

        self.assertEqual(status, 201)
        self.assertEqual(order["subtotalMinor"], 139800)
        self.assertEqual(order["deliveryFeeMinor"], 8500)
        self.assertEqual(order["totalMinor"], 148300)

    def test_payfast_is_disabled_without_real_prices_and_complete_config(self):
        with patch.dict(os.environ, {
            "PAYFAST_MODE": "sandbox",
            "PAYFAST_MERCHANT_ID": "merchant",
            "PAYFAST_MERCHANT_KEY": "merchant-key",
            "PAYFAST_PASSPHRASE": "passphrase",
            "PUBLIC_BASE_URL": "https://shop.example",
            "CATALOG_PRICES_ARE_MOCK": "true",
        }, clear=True):
            with patch.object(backend, "DELIVERY_FEE_MINOR", 8500):
                status, config = self.request_json("/api/config")

        self.assertEqual(status, 200)
        self.assertFalse(config["paymentEnabled"])
        self.assertTrue(config["pricesAreMock"])

    def test_payfast_checkout_handoff_uses_server_signed_fields(self):
        with patch.dict(os.environ, {
            "PAYFAST_MODE": "sandbox",
            "PAYFAST_MERCHANT_ID": "10000100",
            "PAYFAST_MERCHANT_KEY": "merchant-key",
            "PAYFAST_PASSPHRASE": "test passphrase",
            "PUBLIC_BASE_URL": "https://shop.example",
            "CATALOG_PRICES_ARE_MOCK": "false",
        }, clear=True):
            with patch.object(backend, "DELIVERY_FEE_MINOR", 8500):
                payload = self.valid_order()
                payload["idempotencyKey"] = "payfast-handoff-test-001"
                status, order = self.request_json(
                    "/api/orders",
                    payload,
                    payload["idempotencyKey"]
                )
                self.assertEqual(status, 201)

                status, body, headers = self.request(
                    "/payfast/checkout/" + order["reference"]
                )

        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        page = body.decode("utf-8")
        self.assertIn("https://sandbox.payfast.co.za/eng/process", page)
        self.assertIn('name="amount" value="1483.00"', page)
        self.assertIn('name="currency" value="ZAR"', page)
        self.assertIn('name="merchant_key" value="merchant-key"', page)
        self.assertNotIn("test passphrase", page)

    def make_itn_body(self, reference, amount_gross, status="COMPLETE"):
        fields = [
            ("m_payment_id", reference),
            ("pf_payment_id", "test-payment-" + reference[-8:]),
            ("payment_status", status),
            ("item_name", "LYD Studios order"),
            ("item_description", "clothing order"),
            ("amount_gross", amount_gross),
            ("amount_fee", "-10.00"),
            ("amount_net", str(float(amount_gross) - 10)),
            ("custom_str1", reference),
            ("merchant_id", "test-merchant"),
            ("currency", "ZAR"),
        ]
        signature_input = "&".join(
            "{0}={1}".format(name, quote_plus(value, safe="-_."))
            for name, value in fields
        )
        signature_input += "&passphrase={0}".format(
            quote_plus("test-passphrase", safe="-_.")
        )
        signature = hashlib.md5(signature_input.encode("utf-8")).hexdigest()
        fields.append(("signature", signature))
        return urlencode(fields).encode("utf-8")

    def create_payable_order(self, key):
        payload = self.valid_order()
        payload["idempotencyKey"] = key
        with patch.object(backend, "DELIVERY_FEE_MINOR", 8500):
            status, order = self.request_json(
                "/api/orders",
                payload,
                key
            )
        self.assertEqual(status, 201)
        return order

    def post_itn(self, raw_body):
        with patch.object(
            backend,
            "payfast_settings",
            return_value={
                "ready": True,
                "credentials": {
                    "merchant_id": "test-merchant",
                    "merchant_key": "test-key",
                    "passphrase": "test-passphrase",
                },
                "validationUrl": "https://sandbox.payfast.co.za/eng/query/validate",
            },
        ), patch.object(
            backend.payfast,
            "is_payfast_source_ip",
            return_value=True,
        ), patch.object(
            backend,
            "validate_payfast_server_side",
            return_value="COMPLETE",
        ):
            return self.request(
                "/payfast/itn",
                raw_body,
                {"Content-Type": "application/x-www-form-urlencoded"},
            )

    def test_valid_payfast_itn_marks_order_paid_and_duplicate_is_idempotent(self):
        order = self.create_payable_order("payfast-itn-success-001")
        body = self.make_itn_body(order["reference"], "1483.00")

        status, response, _ = self.post_itn(body)
        self.assertEqual(status, 200)
        self.assertEqual(response, b"OK")

        status, order_status = self.request_json(
            "/api/orders/{0}/status".format(order["reference"])
        )
        self.assertEqual(status, 200)
        self.assertEqual(order_status["paymentStatus"], "paid")
        self.assertEqual(order_status["status"], "paid")

        duplicate_status, _, _ = self.post_itn(body)
        self.assertEqual(duplicate_status, 200)
        with closing(backend.connect_database()) as connection:
            event_count = connection.execute(
                "SELECT COUNT(*) FROM payfast_notifications "
                "WHERE order_reference = ?",
                (order["reference"],)
            ).fetchone()[0]
        self.assertEqual(event_count, 1)

    def test_invalid_payfast_itn_does_not_change_order_status(self):
        order = self.create_payable_order("payfast-itn-invalid-001")
        body = self.make_itn_body(order["reference"], "1.00")

        status, _, _ = self.post_itn(body)
        self.assertEqual(status, 400)
        _, order_status = self.request_json(
            "/api/orders/{0}/status".format(order["reference"])
        )
        self.assertEqual(order_status["paymentStatus"], "not_started")

    def test_payfast_cancel_return_never_overwrites_a_verified_payment(self):
        order = self.create_payable_order("payfast-cancelled-001")
        body = self.make_itn_body(order["reference"], "1483.00")
        paid_status, _, _ = self.post_itn(body)
        self.assertEqual(paid_status, 200)

        cancel_status, _, _ = self.request(
            "/payfast/cancel/" + order["reference"]
        )
        self.assertEqual(cancel_status, 200)
        _, order_status = self.request_json(
            "/api/orders/{0}/status".format(order["reference"])
        )
        self.assertEqual(order_status["paymentStatus"], "paid")


if __name__ == "__main__":
    unittest.main()
