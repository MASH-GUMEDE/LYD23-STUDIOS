import hashlib
import hmac
import ipaddress
import socket
from decimal import Decimal, InvalidOperation
from urllib.parse import parse_qsl, quote_plus


FORM_SIGNATURE_FIELDS = (
    "merchant_id",
    "merchant_key",
    "return_url",
    "cancel_url",
    "notify_url",
    "notify_method",
    "name_first",
    "name_last",
    "email_address",
    "cell_number",
    "m_payment_id",
    "amount",
    "item_name",
    "item_description",
    "custom_int1",
    "custom_int2",
    "custom_int3",
    "custom_int4",
    "custom_int5",
    "custom_str1",
    "custom_str2",
    "custom_str3",
    "custom_str4",
    "custom_str5",
    "email_confirmation",
    "confirmation_address",
    "currency",
    "payment_method",
)

PAYFAST_HOSTS = (
    "www.payfast.co.za",
    "sandbox.payfast.co.za",
    "w1w.payfast.co.za",
    "w2w.payfast.co.za",
)


class PayFastError(ValueError):
    pass


def _encoded(value):
    return quote_plus(str(value), safe="-_.")


def generate_form_signature(fields, passphrase):
    parts = [
        "{0}={1}".format(name, _encoded(str(fields[name]).strip()))
        for name in FORM_SIGNATURE_FIELDS
        if name in fields and str(fields[name]).strip()
    ]
    if passphrase:
        parts.append("passphrase={0}".format(_encoded(passphrase.strip())))
    return hashlib.md5("&".join(parts).encode("utf-8")).hexdigest()


def parse_notification(raw_body):
    try:
        body = raw_body.decode("utf-8")
        pairs = parse_qsl(
            body,
            keep_blank_values=True,
            strict_parsing=True,
            encoding="utf-8",
            errors="strict",
        )
    except (UnicodeDecodeError, ValueError) as error:
        raise PayFastError("Invalid notification encoding") from error

    fields = {}
    for name, value in pairs:
        if name in fields:
            raise PayFastError("Duplicate notification field")
        fields[name] = value
    if "signature" not in fields:
        raise PayFastError("Notification signature is missing")
    if not pairs or pairs[-1][0] != "signature":
        raise PayFastError("Notification signature must be the final field")
    return pairs, fields


def notification_parameter_string(pairs):
    return "&".join(
        "{0}={1}".format(name, _encoded(value))
        for name, value in pairs
        if name != "signature"
    )


def verify_notification_signature(pairs, fields, passphrase):
    supplied_signature = fields.get("signature", "")
    parameter_string = notification_parameter_string(pairs)
    if passphrase:
        parameter_string += "&passphrase={0}".format(_encoded(passphrase))
    expected_signature = hashlib.md5(
        parameter_string.encode("utf-8")
    ).hexdigest()
    if not hmac.compare_digest(supplied_signature, expected_signature):
        raise PayFastError("Notification signature is invalid")


def validate_notification_fields(fields, expected):
    for field in ("merchant_id", "m_payment_id", "custom_str1", "pf_payment_id"):
        if not fields.get(field):
            raise PayFastError("Notification is missing {0}".format(field))

    if fields["merchant_id"] != expected["merchant_id"]:
        raise PayFastError("Notification merchant does not match")
    if fields["m_payment_id"] != expected["reference"]:
        raise PayFastError("Notification order reference does not match")
    if fields["custom_str1"] != expected["reference"]:
        raise PayFastError("Notification custom reference does not match")

    try:
        amount_minor = Decimal(fields["amount_gross"]) * 100
    except (InvalidOperation, KeyError) as error:
        raise PayFastError("Notification amount is invalid") from error
    if not amount_minor.is_finite() or amount_minor != expected["total_minor"]:
        raise PayFastError("Notification amount does not match the order")

    currency = fields.get("currency")
    if currency is not None and currency != expected["currency"]:
        raise PayFastError("Notification currency does not match the order")
    if expected["currency"] != "ZAR":
        raise PayFastError("Only ZAR payments are configured")

    payment_status = fields.get("payment_status", "").upper()
    if payment_status not in {"COMPLETE", "FAILED", "PENDING", "CANCELLED"}:
        raise PayFastError("Notification payment status is unsupported")
    return payment_status


def is_payfast_source_ip(remote_address):
    try:
        remote_ip = ipaddress.ip_address(remote_address)
    except ValueError:
        return False
    if getattr(remote_ip, "ipv4_mapped", None):
        remote_ip = remote_ip.ipv4_mapped

    allowed_addresses = set()
    for host in PAYFAST_HOSTS:
        try:
            addresses = socket.getaddrinfo(
                host,
                None,
                type=socket.SOCK_STREAM,
            )
        except OSError:
            continue
        for address in addresses:
            try:
                allowed_addresses.add(ipaddress.ip_address(address[4][0]))
            except ValueError:
                continue
    return remote_ip in allowed_addresses
