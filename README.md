# LYD 23 Studios

LYD 23 Studios is a responsive streetwear storefront built with HTML, CSS, vanilla JavaScript, and a Python/SQLite API.

## Run locally

From the project directory, start the application server:

```powershell
python server.py
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080). The API and storefront must use this server; a static server such as `python -m http.server` cannot serve the catalog or accept orders.

To use a different port:

```powershell
$env:PORT = "8081"
python server.py
```

## Configuration

- `catalog.json` is the server-owned catalog and currently contains **mock** prices in South African rand. The API ignores browser-submitted prices and calculates order amounts from this file. Payments stay disabled while `CATALOG_PRICES_ARE_MOCK` is unset or true. Replace the mock prices with approved prices before setting it to `false`.
- Delivery is unconfigured by default. Set `DELIVERY_FEE_ZAR` to the agreed amount and `DELIVERY_ESTIMATE` to delivery information you can support. Do not configure an invented amount or timeframe.
- PayFast stays unavailable unless all the following are configured:

  ```powershell
  $env:PAYFAST_MODE = "sandbox"
  $env:PAYFAST_MERCHANT_ID = "<sandbox merchant ID>"
  $env:PAYFAST_MERCHANT_KEY = "<sandbox merchant key>"
  $env:PAYFAST_PASSPHRASE = "<sandbox passphrase>"
  $env:PUBLIC_BASE_URL = "https://<your-public-https-host>"
  $env:DELIVERY_FEE_ZAR = "<approved delivery amount>"
  $env:DELIVERY_ESTIMATE = "<confirmed delivery estimate>"
  $env:CATALOG_PRICES_ARE_MOCK = "false"
  python server.py
  ```

- Replace the example values with credentials from your PayFast merchant/sandbox account and your real public HTTPS hostname. Set secrets in the server process environment or your hosting secret manager; never commit them or paste them into chats. The site uses PayFast's hosted Standard Redirect flow. The server generates the signature and the handoff page posts the required merchant fields to PayFast; the passphrase is never sent to the browser. Confirm PayFast's current protocol requirements before launch: [PayFast Developer Documentation](https://developers.payfast.co.za/docs) and the [official PayFast PHP SDK](https://github.com/PayFast/payfast-php-sdk).
- Configure the PayFast merchant account to offer only activated methods you accept. In particular, disable Payflex, MoreTyme, instalment, and all other BNPL/credit facilities. Card, EFT, Capitec Pay, wallet, and QR options depend on account eligibility and activation; the site does not promise that any particular method will be offered.
- ITNs are checked against the configured PayFast host IPs, signature, merchant and order references, expected amount/currency, and PayFast's server-side validation endpoint. Only a verified ITN can mark an order paid. Browser return and cancellation links do not establish payment success.
- A public HTTPS callback endpoint is required even for sandbox ITN testing. The local Python development server is not a production server and should not be exposed directly to the internet. Use a properly secured HTTPS deployment for real callbacks and live transactions.
- Orders are stored in SQLite at `%LOCALAPPDATA%\LYD23-Studios\orders.sqlite3` on Windows. Set `ORDERS_DB_PATH` to choose another location.

## API

- `GET /api/health` — server health check.
- `GET /api/catalog` — available categories and products.
- `GET /api/config` — currency, delivery settings, and payment availability.
- `POST /api/orders` — validates customer and product details, calculates prices server-side, and records the order. Repeated submissions using the same idempotency key return the original order.
- `GET /payfast/checkout/<reference>` — server-generated PayFast hosted-checkout handoff (disabled until all required settings are valid).
- `POST /payfast/itn` — validates and records PayFast Instant Transaction Notifications.
- `GET /api/orders/<reference>/status` — returns non-customer payment/order status for the browser confirmation view.

## Tests

Run the backend API tests with:

```powershell
python -m unittest -v
```

The tests cover server-owned pricing, delivery totals, checkout gating, PayFast signatures/ITN validation, and payment state transitions. Browser checks should also cover category browsing, cart persistence, checkout validation, WhatsApp context links, and mobile layout.

This is a local development backend, not a production deployment. Before launching publicly, configure HTTPS, a production web server and database, backups, privacy/data-retention practices, PayFast account settings, and real approved prices. Customer details are personal information and must be handled accordingly.
