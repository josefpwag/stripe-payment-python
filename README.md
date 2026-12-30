# Stripe Press Shop

A small bookshop built with Python and [Flask](https://flask.palletsprojects.com/). A customer chooses one of three books, pays with Stripe's [Payment Element](https://docs.stripe.com/payments/payment-element), and sees a confirmation with the total charged and the Payment Intent ID. Prices are in Singapore dollars (SGD). The pages are rendered on the server, and there is no database and no build step.

- [Getting started](#getting-started)
- [Payment methods](#payment-methods)
- [Test payments](#test-payments)
- [Development](#development)
- [How it works](#how-it-works)
- [Architecture](#architecture)
- [Approach](#approach)
- [Challenges](#challenges)
- [Next steps](#next-steps)

The checkout page, and the confirmation page after a test payment:

<img src="docs/screenshot.png" alt="Checkout page with an order summary, customer details and the Payment Element, next to a confirmation page with the total charged and the Payment Intent ID" width="640">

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

Then open <http://localhost:4242>. To use another port, run `flask run --port 5001`. If the payment form does not load, check your connection, pause any ad blocker and refresh the page.

## Payment methods

The checkout page offers the payment methods that are turned on in your Stripe account and that work with SGD. You can change them on the Dashboard's [payment methods page](https://dashboard.stripe.com/test/settings/payment_methods), without touching the code. Make sure you are in the same sandbox as your API keys.

Cards are enough to try the shop. [PayNow](https://docs.stripe.com/payments/paynow) and [GrabPay](https://docs.stripe.com/payments/grabpay) also work if your Stripe account is in Singapore and they are turned on.

These settings come from the account's default [payment method configuration](https://docs.stripe.com/payments/payment-method-configurations). To use another one, copy its `pmc_...` ID into `STRIPE_PAYMENT_METHOD_CONFIGURATION`. It has to belong to the same sandbox as your keys. In a new configuration every payment method is turned off, so turn on the ones you want first.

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

- **PayNow** shows a QR code. Click **Simulate scan** on it to open Stripe's test page in a new tab, then choose **Authorize Test Payment** or **Expire Test Payment**.
- **GrabPay** sends you to Stripe's test page. Choose **Authorize Test Payment** or **Fail Test Payment**.

### Results

| Result                             | What the shop shows                                                           |
| ---------------------------------- | ----------------------------------------------------------------------------- |
| Paid                               | A confirmation with the total charged and the Payment Intent ID (`pi_...`)    |
| Declined, failed or expired        | The checkout page with a message, so you can try again                        |
| PayNow window closed before paying | A waiting page that checks again every few seconds and links back to checkout |

In the Dashboard, the payment is under **Transactions** with the same Payment Intent ID, and the buyer is under **Customers**. Each order creates its own customer, even if you use the same email again.

Stripe does not automatically email [receipts](https://docs.stripe.com/receipts) for test payments, so do not expect one.

## Development

Install the development tools first:

```bash
pip install -r requirements-dev.txt
```

| Command             | Purpose                                                 |
| ------------------- | ------------------------------------------------------- |
| `flask run --debug` | Start the app and restart it when a Python file changes |
| `pytest`            | Run the tests; no Stripe keys or network are needed     |
| `ruff check .`      | Check the code for mistakes                             |
| `ruff format .`     | Format the code                                         |
| `mypy`              | Check the types                                         |

## How it works

The shop has three pages: the list of books (`/`), the checkout page (`/checkout`) and the confirmation page (`/success`). This is one successful purchase:

```mermaid
sequenceDiagram
    participant Browser
    participant Shop as Flask app
    participant Stripe

    Note over Browser,Stripe: Step 1: Choose a book
    Browser->>Shop: GET /
    Shop-->>Browser: List of books

    Note over Browser,Stripe: Step 2: Open the checkout page
    Browser->>Shop: GET /checkout?item=1
    Shop-->>Browser: Page with the price and a new order ID
    Browser->>Stripe: Load the form (Stripe Elements)
    Stripe-->>Browser: Email, address and payment fields

    Note over Browser,Stripe: Step 3: Press Pay
    Browser->>Browser: elements.submit() checks the form
    Browser->>Shop: POST /api/payment-intents (book ID, order ID, customer details)

    Note over Browser,Stripe: Step 4: Create the payment
    Shop->>Stripe: Create a customer
    Stripe-->>Shop: Customer ID
    Shop->>Stripe: Add the customer's details
    Stripe-->>Shop: Updated customer
    Shop->>Stripe: Create a PaymentIntent
    Stripe-->>Shop: PaymentIntent with a client secret
    Shop-->>Browser: Client secret

    Note over Browser,Stripe: Step 5: Confirm the payment
    Browser->>Stripe: stripe.confirmPayment()
    Note over Browser,Stripe: Some payments need one more step here, such as 3D Secure, PayNow or GrabPay
    Stripe-->>Browser: Payment done

    Note over Browser,Stripe: Step 6: Show the result
    Browser->>Shop: GET /success (Payment Intent ID, client secret)
    Shop->>Stripe: Retrieve the PaymentIntent
    Stripe-->>Shop: PaymentIntent with its status and amount
    Shop->>Shop: Check that the client secrets match
    Shop-->>Browser: Confirmation page
```

1. **Choose a book.** The app shows the books in `catalog.py`. Each Purchase button opens the checkout page for that book.
2. **Open the checkout page.** The app sends a page with the price and a new order ID. Stripe.js, which is Stripe's script in the browser, then loads the form fields from Stripe. The Flask app has not contacted Stripe yet.
3. **Press Pay.** `checkout.js` asks Stripe.js to check the form. If something is missing, the customer sees which field to fix and nothing is sent to the app. If the form is complete, the browser sends the app the book ID, the order ID and the customer's details.
4. **Create the payment.** The app checks the request and takes the price from `catalog.py`. It then calls Stripe three times: to create a customer, to add their details, and to create a PaymentIntent for that customer. A PaymentIntent is Stripe's record of one payment. The details are a separate call because they can change if the customer tries again. The PaymentIntent comes with a client secret, and the app sends it to the browser. Nothing has been charged yet.
5. **Confirm the payment.** The customer does not press Pay again. The browser calls `stripe.confirmPayment()` with the client secret, and card details go straight from the form to Stripe. They never reach the Flask app. Some payments need one more step, for example:
   - **3D Secure**, if the bank asks for it, opens on top of the checkout page.
   - **PayNow** shows a QR code on top of the checkout page.
   - **GrabPay** takes the customer to another site and then back to the shop.

   If a card is declined or 3D Secure fails, the customer stays on the checkout page and can try again. A PayNow or GrabPay payment that fails still goes on to `/success`, and so does closing the QR code, so the next step has to check the result.
6. **Show the result.** The browser opens `/success` with the Payment Intent ID and the client secret in the link. The app gets the PaymentIntent from Stripe and checks that its client secret matches the one in the link. If it does not match, the page says that the payment was not found.

What `/success` shows depends on the [status](https://docs.stripe.com/payments/paymentintents/lifecycle) of the PaymentIntent:

| Status            | When                                                                                        | What the customer sees                                                                           |
| ----------------- | ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `succeeded`       | The payment went through                                                                    | The total charged and the Payment Intent ID                                                      |
| `processing`      | The bank still has to confirm the payment                                                   | A message that says so                                                                           |
| `requires_action` | The PayNow payment is not finished yet, for example because the customer closed the QR code | A waiting page that checks again every few seconds and links back to checkout for the same order |
| Anything else     | PayNow expired or GrabPay failed                                                            | A new checkout page, with a message that the payment was not completed                           |

The `processing` status is mainly for slower methods such as bank debits. The app also handles bank account verification, which some bank debits need. None of Stripe's bank debits work with SGD, so customers should not see either one unless the shop adds another currency.

The app does not use webhooks (messages from Stripe to the server) yet. [Next steps](#next-steps) explains what that means and how to add them.

### Stripe products and APIs

| What                                                                                                 | Used in                      | Why                                                                                     |
| ---------------------------------------------------------------------------------------------------- | ---------------------------- | --------------------------------------------------------------------------------------- |
| [Payment Element](https://docs.stripe.com/payments/payment-element)                                  | `checkout.js`                | Shows the payment methods and collects the payment details                              |
| [Contact Details Element](https://docs.stripe.com/js/elements_object/create_contact_details_element) | `checkout.js`                | Collects the email address                                                              |
| [Address Element](https://docs.stripe.com/elements/address-element)                                  | `checkout.js`                | Collects the name, delivery address and phone number                                    |
| [`stripe.confirmPayment()`](https://docs.stripe.com/js/payment_intents/confirm_payment)              | `checkout.js`                | Takes the payment, handles steps such as 3D Secure and returns the customer to the shop |
| [PaymentIntents API](https://docs.stripe.com/api/payment_intents)                                    | `payments.py`                | Creates the payment, then looks up its real status and amount                           |
| [Customers API](https://docs.stripe.com/api/customers)                                               | `payments.py`                | Saves the customer's email, name, phone number and address                              |
| [Idempotency keys](https://docs.stripe.com/api/idempotent_requests)                                  | `payments.py`                | Stop one order from creating two payments or two customers                              |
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
docs/                 The picture in this README
```

`pages.py` and `api.py` read the request and send the response. The server's calls to Stripe are all in `payments.py`, so a new Stripe feature usually means a new function there and a route that uses it.

`create_app()` can be given its settings and Stripe client. The tests use this to run the real routes with a fake Stripe client. `checkout.js` has no automated tests, so try the [test payments](#test-payments) after changing it.

### Design decisions

**The server sets the price.** The browser sends the server a book ID, not a price. The amount always comes from `catalog.py`, so nobody can change it by editing the request.

**The PaymentIntent is created when the customer presses Pay.** Stripe's general advice is to create it as soon as the amount is known, which helps to track how many people start checkout. In this shop, that would leave an unfinished payment in Stripe for every visit to the checkout page. Stripe calls the later option [collecting payment details before creating an Intent](https://docs.stripe.com/payments/accept-a-payment-deferred).

**One order has one PaymentIntent.** Each new checkout page gets its own order ID, which is used as the idempotency key. If a card is declined and the customer tries again, or they use the waiting page's link back to checkout, the order ID stays the same. Stripe then returns the same PaymentIntent, so they cannot pay twice for that order. If it is already paid, pressing Pay again opens its confirmation page instead of charging again. This works for as long as Stripe remembers the key, which is at least 24 hours. If a PayNow or GrabPay payment fails, nothing was charged, so the shop starts a new order.

**The confirmation page asks Stripe for the result.** Opening `/success` does not prove that anyone paid, so the server looks up the PaymentIntent. The link must also contain the matching client secret, because knowing a Payment Intent ID should not be enough to see someone's order.

**The secret key is kept out of the Flask config.** Templates can read that config, so the key is only given to the Stripe client.

## Approach

### How I started

I read the assignment first, to be clear about what the app had to do. Then I ran the starter template. It already had the pages, but no way to pay.

I read Stripe's docs before writing any payment code. [Challenges](#challenges) describes the main problems I ran into and how the app handles them.

### How I built it

I started from the template and did the basics first, so that payments were added to a shop that already worked. The commits follow this order:

1. **Set up the project.** Update the packages, add tests, and split the single `app.py` into the `shop/` package.
2. **Finish the pages without payments.** Keep the books and prices in one place, show prices in SGD and handle unknown books.
3. **Take a payment.** Check the Stripe keys, create the PaymentIntent on the server and show the Payment Element.
4. **Show the result.** Look up the payment and show the total and the Payment Intent ID, or a different page if the payment is waiting or has failed.
5. **Add extras beyond the assignment.** An order summary, a setting for the payment methods and the customer's details.

### Why I made these choices

When there was more than one way to build something, I looked at what Stripe recommends, what is standard practice, what the assignment needs and what would be easy to extend.

- **Stripe's advice and standard practice.** Every order has an idempotency key, the Stripe.js version matches the API version on the server, the secret key stays out of the code, and calls to Stripe have a time limit and automatic retries.
- **Keeping it simple.** There is no database, login or cart, because the assignment does not need them.
- **PaymentIntents instead of Checkout Sessions.** Stripe recommends its [Checkout Sessions API](https://docs.stripe.com/payments/checkout-sessions-and-payment-intents-comparison) for most integrations, and it needs less code. A PaymentIntent is enough for one book at a fixed price. The trade-off is that shipping costs and tax would each need extra code.
- **Easy to extend.** Pages, the API and the calls to Stripe are in separate files, so a new feature has a clear place to go.
- **Made for Singapore.** I pictured customers in Singapore, and my Stripe account is set up there, so prices are in SGD. I wanted PayNow and GrabPay as well as cards because people there use them. They also let me learn how to handle payments that the customer finishes in another app or on another site.
- **Saving the customer's details.** The assignment did not ask for this, but I wanted to know who paid, where to deliver the book, and how to find a payment if someone needs help or a refund. Saving them as a Stripe customer keeps the email, name, phone number and address in one record, which accounts and saved cards could use later.

[Design decisions](#design-decisions) explains the technical side in more detail.

### Testing and docs

I tested the app with Stripe test payments, the Stripe Dashboard and automated tests in Python. The automated tests check that the price comes from `catalog.py`, that incomplete orders are refused, that each payment status leads to the right page, that a link with the wrong client secret shows no payment details, and that the app does not start with missing or live keys.

These are the main Stripe pages I read:

- [Payment Element](https://docs.stripe.com/payments/payment-element)
- [Collect payment details before creating an Intent](https://docs.stripe.com/payments/accept-a-payment-deferred)
- [PaymentIntents API](https://docs.stripe.com/api/payment_intents)
- [Customers API](https://docs.stripe.com/api/customers)
- [Address Element](https://docs.stripe.com/elements/address-element)
- [Payment method configurations](https://docs.stripe.com/payments/payment-method-configurations)
- [PayNow](https://docs.stripe.com/payments/paynow)
- [GrabPay](https://docs.stripe.com/payments/grabpay)
- [Testing and test cards](https://docs.stripe.com/testing)
- [Idempotent requests](https://docs.stripe.com/api/idempotent_requests)

## Challenges

These are the main problems I ran into while working on this assignment. The app has a fix for each one, and the automated tests cover the server side of them.

### Buyers were not saved as customers

**Problem:** I paid with GrabPay and then with a card. Both payments went through, but the Stripe Dashboard had no saved customer for them. Stripe only creates one if the app asks for it.

**Fix:** The checkout form asks for the email, name, phone number and address. When the customer presses Pay, `save_customer()` in `payments.py` creates a Stripe customer with these details, and the payment is linked to that customer. If a required detail is missing, the server refuses the order before anything is created in Stripe.

**What I learned:** Always check the Dashboard after a test payment, not only the confirmation page.

### A PayNow payment showed two different results

**Problem:** Stripe's PayNow test page opens in a new tab. After I approved the payment there, that tab went to the shop and said the payment had failed, but the original tab said it had succeeded. The new tab had checked before Stripe finished updating the payment, and the app treated a payment that was still waiting as failed.

**Fix:** `payment_state()` in `payments.py` treats the `requires_action` status as waiting, not as failed, because the customer may still approve the payment on their phone. The confirmation page then shows "Waiting for your payment" and checks with Stripe again every few seconds until the payment has succeeded or failed. Its link back to checkout keeps the same order, so the customer cannot pay for it twice.

**What I learned:** Each payment method needs its own test. A working card payment does not mean that PayNow works too.

### The server and the checkout form had different settings

**Problem:** The server used the payment method configuration from `.env`, but the checkout form never received it and showed the account's default payment methods. A customer could have picked one that the payment was not set up to accept.

**Fix:** Both sides get the same setting. The server uses it to create the PaymentIntent, and `pages.py` also passes it to the checkout page, where `checkout.js` gives it to Stripe Elements. If the setting is blank, both sides use the account's default payment methods.

**What I learned:** Settings that affect both the server and the form have to match.

## Next steps

The app has some known limits:

- The shop keeps no record of orders. It only looks up a payment when the customer reaches the confirmation page, so if they pay and close the tab first, nothing in the shop shows that they paid.
- Every order creates a new Stripe customer, even for someone who has bought before.
- An order is always one book, and prices are only in SGD.
- The link back to an unfinished order works for anyone who has it. If someone else pays through that link, both people can see the order details. Customer accounts would fix this.

To turn it into a real shop, these would come next, in roughly this order:

1. **Webhooks.** Stripe can [notify the server](https://docs.stripe.com/webhooks) about every payment, even if the customer closes the tab. This would be a new route in `api.py`, with a signing secret in `.env` to check that each message really comes from Stripe.
2. **A database for orders.** Each order would be saved before payment, under the order ID that the checkout page already creates, and marked as paid when the webhook arrives. Sending the book would start from there.
3. **Customer accounts.** With a login, each person could have one Stripe customer and [save a card](https://docs.stripe.com/payments/advanced/save-during-payment) for next time. PayNow and GrabPay cannot be saved this way.
4. **A cart, shipping costs and tax.** This would be a good time to [move to the Checkout Sessions API](https://docs.stripe.com/payments/payment-element/migration-ewcs), which also works with the Payment Element and has shipping costs and tax built in.
5. **Refunds.** A page for shop staff could send [refunds](https://docs.stripe.com/refunds) through Stripe. PayNow and GrabPay refunds can take up to 5 minutes, so their result would come from a webhook too.
6. **Going live.** The Stripe account would have to be activated with business details, and `config.py` would have to accept live keys. The app would also need HTTPS, a [production server](https://flask.palletsprojects.com/en/stable/deploying/) instead of `flask run`, rate limiting, automated browser tests for `checkout.js`, and Stripe's [go-live checklist](https://docs.stripe.com/get-started/checklist/go-live).

## Credits

Based on [sa-takehome-project-python](https://github.com/marko-stripe/sa-takehome-project-python), which supplied the page design, book descriptions and cover images.
