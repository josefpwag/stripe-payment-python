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


def test_checkout_without_item_shows_error(client):
    response = client.get("/checkout")

    assert "No item selected" in response.text


def test_success_page_loads(client):
    response = client.get("/success")

    assert response.status_code == 200


def test_stylesheet_is_served(client):
    response = client.get("/static/css/custom.css")

    assert response.status_code == 200
