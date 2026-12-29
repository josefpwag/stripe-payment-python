# Stripe Press Shop

A small bookshop built with Python and [Flask](https://flask.palletsprojects.com/). It has server-rendered pages, no database and no build step. A customer can choose one of three books, pay for it with Stripe and see a confirmation. Prices are in Singapore dollars (SGD).

## Getting started

You need [Python](https://www.python.org/downloads/) 3.12 or later, and a [Stripe account](https://dashboard.stripe.com/register) (free, no business details needed for testing).

**1. Get the code and install the dependencies**

```bash
git clone https://github.com/josefpwag/stripe-payment-python.git
cd stripe-payment-python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows, activate the virtual environment with `.venv\Scripts\activate` instead.

**2. Add your API keys**

```bash
cp .env.example .env
```

Open `.env` and fill in the two keys from the [API keys page](https://dashboard.stripe.com/apikeys) of a Stripe sandbox:

| Variable                              | Required | Value                                                                      |
| ------------------------------------- | -------- | -------------------------------------------------------------------------- |
| `STRIPE_SECRET_KEY`                   | Yes      | `sk_test_...`                                                              |
| `STRIPE_PUBLISHABLE_KEY`              | Yes      | `pk_test_...`                                                              |
| `STRIPE_PAYMENT_METHOD_CONFIGURATION` | No       | `pmc_...`, only to [replace the default payment methods](#payment-methods) |

The app checks these when it starts. If a key is missing or is a live key, it stops with `Invalid configuration` and tells you what to fix. Restart the app after changing `.env`.

Git ignores `.env`, so your keys stay on your machine.

**3. Start the app**

```bash
flask run
```

Then open <http://localhost:4242>. To use another port, run `flask run --port 5001`.

## Payment methods

The checkout page offers the payment methods that are turned on in your Stripe account and that work with SGD. You can change them on the Dashboard's [payment methods page](https://dashboard.stripe.com/test/settings/payment_methods), without touching the code. Make sure you are in the same sandbox as your API keys.

Cards are enough to try the shop. [PayNow](https://docs.stripe.com/payments/paynow) and [GrabPay](https://docs.stripe.com/payments/grabpay) also work if your Stripe account is in Singapore and they are turned on.

These settings come from the account's default [payment method configuration](https://docs.stripe.com/payments/payment-method-configurations). To use another one, copy its `pmc_...` ID into `STRIPE_PAYMENT_METHOD_CONFIGURATION`. It has to belong to the same sandbox as your keys.

## Test payments

Choose a book and fill in the checkout form. The details can be made up, but the email has to be a valid one, such as `reader@example.com`. The name, address and phone number are required too.

### Cards

Use any future expiry date and any three-digit security code with these [test cards](https://docs.stripe.com/testing):

| Card number           | What happens                                                  |
| --------------------- | ------------------------------------------------------------- |
| `4242 4242 4242 4242` | The payment succeeds                                          |
| `4000 0025 0000 3155` | The bank asks for 3D Secure, which you can complete or fail   |
| `4000 0000 0000 0002` | The card is declined, and you can try again with another card |

### PayNow and GrabPay

- **PayNow** shows a QR code. Click **Simulate scan** on it to open Stripe's test page, then choose **Authorize Test Payment** or **Expire Test Payment**.
- **GrabPay** sends you to Stripe's test page. Choose **Authorize Test Payment** or **Fail Test Payment**.

### Results

| Result                             | What the shop shows                                                            |
| ---------------------------------- | ------------------------------------------------------------------------------ |
| Paid                               | A confirmation with the total charged and the Payment Intent ID (`pi_...`)     |
| Declined, failed or expired        | The checkout page with a message, so you can try again                         |
| PayNow window closed before paying | A waiting page that checks again every five seconds and links back to checkout |

In the Dashboard, the payment is under **Transactions** with the same Payment Intent ID, and the buyer is under **Customers**. Each order creates its own customer, even if you use the same email again.

Stripe does not automatically email [receipts](https://docs.stripe.com/receipts) for test payments, so do not expect one.

## Development

Install the development tools first:

```bash
pip install -r requirements-dev.txt
```

| Command             | Purpose                                             |
| ------------------- | --------------------------------------------------- |
| `flask run --debug` | Start the app and restart it when a file changes    |
| `pytest`            | Run the tests; no Stripe keys or network are needed |
| `ruff check .`      | Check the code for mistakes                         |
| `ruff format .`     | Format the code                                     |

## How it works

The shop has three pages: the list of books (`/`), the checkout page (`/checkout`) and the confirmation page (`/success`). This is what happens during one purchase:

```mermaid
sequenceDiagram
    participant Browser
    participant Shop as Flask app
    participant Stripe

    Browser->>Shop: GET /checkout?item=1
    Shop-->>Browser: Page with the price and a new order ID
    Browser->>Stripe: Load the checkout form (Stripe Elements)
    Note over Browser: Customer presses Pay
    Browser->>Browser: elements.submit() checks the form
    Browser->>Shop: POST /api/payment-intents (book ID, order ID, customer details)
    Shop->>Stripe: Create the Customer and add their details
    Shop->>Stripe: Create the PaymentIntent
    Stripe-->>Shop: PaymentIntent with a client secret
    Shop-->>Browser: Client secret
    Browser->>Stripe: stripe.confirmPayment()
    Note over Browser,Stripe: 3D Secure, PayNow or GrabPay, if needed
    Stripe-->>Browser: Redirect to /success
    Browser->>Shop: GET /success?payment_intent=pi_...
    Shop->>Stripe: Retrieve the PaymentIntent
    Stripe-->>Shop: Status and amount
    Shop-->>Browser: Confirmation page
```

Card details go straight from the form to Stripe and never reach the Flask app. If a card is declined, the customer stays on the checkout page and can try again.

The confirmation page depends on the [status](https://docs.stripe.com/payments/paymentintents/lifecycle) of the PaymentIntent:

| Status            | What the customer sees                                                         |
| ----------------- | ------------------------------------------------------------------------------ |
| `succeeded`       | The total charged and the Payment Intent ID                                    |
| `processing`      | A message that the bank still has to confirm the payment                       |
| `requires_action` | A waiting page that checks again every five seconds and links back to checkout |
| Anything else     | The checkout page, with a message that the payment was not completed           |

If the payment is waiting for a bank account to be verified, the page links to Stripe's verification page instead. Cards, PayNow and GrabPay never need this, but some bank debits do.

### Stripe products and APIs

| What                                                                                                 | Used in                      | Why                                                                                     |
| ---------------------------------------------------------------------------------------------------- | ---------------------------- | --------------------------------------------------------------------------------------- |
| [Payment Element](https://docs.stripe.com/payments/payment-element)                                  | `checkout.js`                | Shows the payment methods and collects the payment details                              |
| [Contact Details Element](https://docs.stripe.com/js/elements_object/create_contact_details_element) | `checkout.js`                | Collects the email address                                                              |
| [Address Element](https://docs.stripe.com/elements/address-element)                                  | `checkout.js`                | Collects the name, delivery address and phone number                                    |
| [`stripe.confirmPayment()`](https://docs.stripe.com/js/payment_intents/confirm_payment)              | `checkout.js`                | Takes the payment, handles steps such as 3D Secure and returns the customer to the shop |
| [PaymentIntents API](https://docs.stripe.com/api/payment_intents)                                    | `payments.py`                | Creates the payment, then looks up its real status and amount                           |
| [Customers API](https://docs.stripe.com/api/customers)                                               | `payments.py`                | Saves the customer's email, name, phone number and address                              |
| [Idempotency keys](https://docs.stripe.com/api/idempotent_requests)                                  | `payments.py`                | Stop one order from creating two payments                                               |
| [Metadata](https://docs.stripe.com/api/metadata)                                                     | `payments.py`                | Stores the order ID and book ID on the payment, because there is no database            |
| [Payment method configurations](https://docs.stripe.com/payments/payment-method-configurations)      | `payments.py`, `checkout.js` | Let the Dashboard decide which payment methods to offer                                 |

The server uses a fixed API version (in `stripe_client.py`) and the pages load the [matching release of Stripe.js](https://docs.stripe.com/sdks/stripejs-versioning), so a breaking change in a newer version cannot reach the app by itself.

## Architecture

```
app.py                Starts the app, or stops if .env is not set up
shop/
  __init__.py         create_app(), which puts the parts together
  config.py           Reads and checks the settings
  catalog.py          The books and their prices
  pages.py            The three pages
  api.py              The endpoint that the checkout page calls
  payments.py         Creates customers and payments, and looks up payments
  stripe_client.py    Sets up the Stripe library
  errors.py           Error pages, and JSON errors for the API
  formatting.py       Formats prices
  templates/          HTML pages (Jinja)
  static/             Stylesheet, images and checkout.js
tests/                Tests, mostly one file per module
```

`pages.py` and `api.py` read the request and send the response. The server's calls to Stripe are all in `payments.py`, so a new Stripe feature usually means a new function there and a route that uses it.

`create_app()` can be given its settings and Stripe client. The tests use this to run the real routes with a fake Stripe client. `checkout.js` has no automated tests, so try the [test payments](#test-payments) after changing it.

### Design decisions

**The server sets the price.** The browser sends the server a book ID, not a price. The amount always comes from `catalog.py`, so nobody can change it by editing the request.

**The PaymentIntent is created when the customer presses Pay.** Creating it when the page loads would leave an unfinished payment in Stripe for every visit. Stripe calls this [collecting payment details before creating an Intent](https://docs.stripe.com/payments/accept-a-payment-deferred).

**One order has one PaymentIntent.** Each new checkout page gets its own order ID, which is used as the idempotency key. If a card is declined and the customer tries again, or they come back from the waiting page, the order ID stays the same. Stripe then returns the same PaymentIntent, so they cannot pay twice for that order. This works for as long as Stripe remembers the key, which is at least 24 hours. If a PayNow or GrabPay payment fails, nothing was charged, so the shop starts a new order.

**The confirmation page asks Stripe for the result.** Opening `/success` does not prove that anyone paid, so the server looks up the PaymentIntent. The link must also contain the matching client secret, because knowing a Payment Intent ID should not be enough to see someone's order.

**A PayNow payment that is not finished is not shown as failed.** The customer may have closed the QR code but still approve the payment on their phone. If the shop said it failed, they might pay again.

**The secret key is kept out of the Flask config.** Templates can read that config, so the key is only given to the Stripe client.

## Credits

Based on [sa-takehome-project-python](https://github.com/marko-stripe/sa-takehome-project-python), which supplied the page design, book descriptions and cover images.
