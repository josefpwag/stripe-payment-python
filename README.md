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

## Credits

Based on [sa-takehome-project-python](https://github.com/marko-stripe/sa-takehome-project-python), which supplied the page design, book descriptions and cover images.
