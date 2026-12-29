import re

import pytest

from shop.api import UUID
from shop.catalog import CURRENCY, list_books
from shop.formatting import format_amount
from shop.stripe_client import API_VERSION


@pytest.mark.parametrize("book", list_books(), ids=lambda book: book.id)
def test_shop_shows_every_book(client, book):
    response = client.get("/")
    price = format_amount(book.amount, CURRENCY)

    assert response.status_code == 200
    assert f"{book.title}</h2>" in response.text
    assert f"<strong>{book.author}</strong>" in response.text
    assert book.description in response.text
    assert f'src="/static/{book.image}"' in response.text
    assert f'alt="Cover of {book.title}"' in response.text
    assert f'href="/checkout?item={book.id}"' in response.text
    assert f"Purchase — {price}" in response.text


@pytest.mark.parametrize("book", list_books(), ids=lambda book: book.id)
def test_checkout_summarises_the_order(client, book):
    response = client.get(f"/checkout?item={book.id}")
    price = format_amount(book.amount, CURRENCY)

    assert response.status_code == 200
    assert f"{book.title}</h2>" in response.text
    assert f'src="/static/{book.image}"' in response.text
    assert f'alt="Cover of {book.title}"' in response.text
    assert "Qty 1" in response.text
    assert f">{price}</span>" in response.text
    assert "<strong>Total due</strong>" in response.text
    assert f"<strong>{price}</strong>" in response.text
    assert f"Pay {price}" in response.text


def test_checkout_page_has_what_the_script_needs(client):
    response = client.get("/checkout?item=2")

    assert 'data-publishable-key="pk_test_fake"' in response.text
    assert 'data-book-id="2"' in response.text
    assert 'data-amount="2500"' in response.text
    assert 'data-currency="sgd"' in response.text
    assert 'data-payment-method-configuration="pmc_fake"' in response.text
    for element_id in (
        "payment-form",
        "contact-details-element",
        "address-element",
        "payment-element",
        "payment-message",
        "submit",
    ):
        assert f'id="{element_id}"' in response.text
    assert '<script type="module" src="/static/js/checkout.js">' in response.text


def test_blank_payment_method_config_stays_blank(app, client):
    app.config["STRIPE_PAYMENT_METHOD_CONFIGURATION"] = ""

    response = client.get("/checkout?item=2")

    assert 'data-payment-method-configuration=""' in response.text


def test_every_checkout_gets_a_new_order_id(client):
    responses = [client.get("/checkout?item=1") for _ in range(2)]
    first, second = [
        re.search('data-order-id="(.*)"', response.text)[1] for response in responses
    ]

    assert UUID.fullmatch(first)
    assert first != second
    assert responses[0].headers["Cache-Control"] == "no-store"


def test_checkout_only_mentions_a_failed_payment_after_one(client):
    response = client.get("/checkout?item=1")

    assert "Your payment was not completed." not in response.text


@pytest.mark.parametrize("path", ["/checkout", "/checkout?item=9"])
def test_checkout_without_valid_book_is_not_found(client, path):
    response = client.get(path)

    assert response.status_code == 404
    assert "<h1>Book not found</h1>" in response.text
    assert "Please choose a book from the shop to check out." in response.text
    assert '<a href="/" class="btn btn-primary">Back to the shop</a>' in response.text


@pytest.mark.parametrize(
    ("path", "title"),
    [
        ("/", "Stripe Press Shop"),
        ("/checkout?item=1", "Checkout · Stripe Press Shop"),
        ("/checkout", "Book not found · Stripe Press Shop"),
    ],
)
def test_page_titles(client, path, title):
    response = client.get(path)

    assert f"<title>{title}</title>" in response.text


def test_layout_scales_on_phones(client):
    response = client.get("/")

    assert 'name="viewport" content="width=device-width' in response.text


def test_stripe_js_matches_api_version(client):
    release = API_VERSION.split(".")[1]

    response = client.get("/")

    assert f'src="https://js.stripe.com/{release}/stripe.js" defer' in response.text


@pytest.mark.parametrize("path", ["css/custom.css", "js/checkout.js"])
def test_static_files_are_served(client, path):
    response = client.get(f"/static/{path}")

    assert response.status_code == 200
