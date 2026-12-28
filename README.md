# Stripe Press Shop

A small bookshop built with Python and [Flask](https://flask.palletsprojects.com/). It has server-rendered pages, no database and no build step. A customer can browse three books and open a checkout page for each one. Payments with Stripe are being added next.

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

| Variable                 | Value         |
| ------------------------ | ------------- |
| `STRIPE_SECRET_KEY`      | `sk_test_...` |
| `STRIPE_PUBLISHABLE_KEY` | `pk_test_...` |

Use test keys only. Git ignores `.env`, so your keys stay on your machine.

**3. Start the app**

```bash
flask run
```

Then open <http://localhost:4242>. To use another port, run `flask run --port 5001`.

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
