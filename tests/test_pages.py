import pytest


def test_shop_lists_all_books(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "The Art of Doing Science and Engineering" in response.text
    assert "The Making of Prince of Persia" in response.text
    assert "Working in Public" in response.text


def test_checkout_shows_selected_book(client):
    response = client.get("/checkout?item=2")

    assert response.status_code == 200
    assert "The Making of Prince of Persia" in response.text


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


def test_success_page_loads(client):
    response = client.get("/success")

    assert response.status_code == 200


def test_stylesheet_is_served(client):
    response = client.get("/static/css/custom.css")

    assert response.status_code == 200
