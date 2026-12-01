import hashlib
import unittest
from urllib.parse import quote_plus

import payfast


class PayFastSignatureTests(unittest.TestCase):
    def test_form_signature_matches_payfast_standard_field_order(self):
        fields = {
            "amount": "699.00",
            "merchant_key": "test-key",
            "merchant_id": "10000100",
            "item_name": "LYD Shirt",
        }
        expected = hashlib.md5(
            (
                "merchant_id=10000100&merchant_key=test-key&amount=699.00"
                "&item_name=LYD+Shirt&passphrase=test+passphrase"
            ).encode("utf-8")
        ).hexdigest()

        self.assertEqual(
            payfast.generate_form_signature(fields, "test passphrase"),
            expected,
        )

    def test_official_sdk_notification_signature_sample(self):
        values = [
            ("m_payment_id", "000000020"),
            ("pf_payment_id", "1579137"),
            ("payment_status", "COMPLETE"),
            ("item_name", "Order #000000020"),
            ("item_description", ""),
            ("amount_gross", "15.00"),
            ("amount_fee", "-2.30"),
            ("amount_net", "12.70"),
            ("custom_str1", ""),
            ("custom_str2", ""),
            ("custom_str3", ""),
            ("custom_str4", ""),
            ("custom_str5", ""),
            ("custom_int1", ""),
            ("custom_int2", ""),
            ("custom_int3", ""),
            ("custom_int4", ""),
            ("custom_int5", ""),
            ("name_first", "Tom"),
            ("name_last", "Tom"),
            ("email_address", "lindley+user1@appinlet.com"),
            ("merchant_id", "10027938"),
        ]
        body = "&".join(
            "{0}={1}".format(name, quote_plus(value, safe="-_."))
            for name, value in values
        )
        body += "&signature=4078bca2c8987e0e0c4e7230f2f46323"
        pairs, fields = payfast.parse_notification(body.encode("utf-8"))

        payfast.verify_notification_signature(pairs, fields, "")
        self.assertEqual(fields["payment_status"], "COMPLETE")

    def test_notification_signature_and_duplicate_fields_are_rejected(self):
        with self.assertRaises(payfast.PayFastError):
            payfast.parse_notification(
                b"payment_status=COMPLETE&signature=one&signature=two"
            )

        pairs, fields = payfast.parse_notification(
            b"payment_status=COMPLETE&signature=incorrect"
        )
        with self.assertRaisesRegex(payfast.PayFastError, "signature"):
            payfast.verify_notification_signature(pairs, fields, "passphrase")

    def test_notification_checks_order_amount_currency_and_status(self):
        expected = {
            "merchant_id": "merchant-1",
            "reference": "LYD-" + "A" * 32,
            "total_minor": 139800,
            "currency": "ZAR",
        }
        fields = {
            "merchant_id": "merchant-1",
            "m_payment_id": expected["reference"],
            "custom_str1": expected["reference"],
            "pf_payment_id": "123456",
            "amount_gross": "1398.00",
            "currency": "ZAR",
            "payment_status": "COMPLETE",
        }
        self.assertEqual(
            payfast.validate_notification_fields(fields, expected),
            "COMPLETE",
        )

        for field, value in (
            ("amount_gross", "1.00"),
            ("currency", "USD"),
            ("custom_str1", "another-order"),
            ("payment_status", "REFUNDED"),
        ):
            altered = dict(fields)
            altered[field] = value
            with self.subTest(field=field):
                with self.assertRaises(payfast.PayFastError):
                    payfast.validate_notification_fields(altered, expected)


if __name__ == "__main__":
    unittest.main()
