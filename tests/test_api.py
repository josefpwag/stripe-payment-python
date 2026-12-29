import pytest

URL = "/api/payment-intents"
ORDER_ID = "3f2b8c1e-5d4a-4b6f-9e7d-1a2b3c4d5e6f"


def test_creates_payment_intent_with_catalog_price(client, stripe_client):
    create = stripe_client.v1.payment_intents.create
    create.return_value.client_secret = "pi_123_secret_456"

    response = client.post(URL, json={"bookId": "1", "orderId": ORDER_ID, "amount": 1})

    assert response.status_code == 201
    assert response.json == {"clientSecret": "pi_123_secret_456"}
    create.assert_called_once()
    params = create.call_args.kwargs["params"]
    assert params["amount"] == 2300
    assert params["metadata"] == {"order_id": ORDER_ID, "book_id": "1"}
    assert params["payment_method_configuration"] == "pmc_fake"


@pytest.mark.parametrize("book_id", [None, "9", 1, ["1"]])
def test_rejects_unknown_book(client, stripe_client, book_id):
    response = client.post(URL, json={"bookId": book_id, "orderId": ORDER_ID})

    assert response.status_code == 400
    assert response.json == {"error": {"message": "Unknown book."}}
    stripe_client.v1.payment_intents.create.assert_not_called()


@pytest.mark.parametrize(
    "order_id",
    [None, 123, "abc", ORDER_ID[:-1] + "g", ORDER_ID.upper(), ORDER_ID + "\n"],
)
def test_rejects_malformed_order_id(client, stripe_client, order_id):
    response = client.post(URL, json={"bookId": "1", "orderId": order_id})

    assert response.status_code == 400
    assert response.json == {"error": {"message": "Missing or malformed order ID."}}
    stripe_client.v1.payment_intents.create.assert_not_called()


@pytest.mark.parametrize("body", [{}, {"bookId": "1"}])
def test_rejects_missing_fields(client, stripe_client, body):
    response = client.post(URL, json=body)

    assert response.status_code == 400
    stripe_client.v1.payment_intents.create.assert_not_called()


def test_rejects_body_that_is_not_an_object(client):
    response = client.post(URL, json=["1"])

    assert response.status_code == 400


def test_rejects_large_body(client):
    response = client.post(URL, json={"bookId": "1" * 100 * 1024})

    assert response.status_code == 413
