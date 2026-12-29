import pytest

from shop.catalog import CURRENCY, list_books
from shop.formatting import format_amount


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


@pytest.mark.parametrize(
    ("book_id", "title", "price"),
    [
        ("1", "The Art of Doing Science and Engineering", "$23.00"),
        ("2", "The Making of Prince of Persia", "$25.00"),
    ],
)
def test_checkout_shows_selected_book(client, book_id, title, price):
    response = client.get(f"/checkout?item={book_id}")

    assert response.status_code == 200
    assert title in response.text
    assert f"Total due: {price}" in response.text
    assert f"Pay {price}" in response.text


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


def test_success_page_loads(client):
    response = client.get("/success")

    assert response.status_code == 200


def test_stylesheet_is_served(client):
    response = client.get("/static/css/custom.css")

    assert response.status_code == 200
