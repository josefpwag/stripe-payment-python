import pytest
import stripe

URL = "/api/payment-intents"
ORDER_ID = "3f2b8c1e-5d4a-4b6f-9e7d-1a2b3c4d5e6f"


def test_creates_payment_intent_with_catalog_price(client, stripe_client, order):
    stripe_client.v1.customers.create.return_value.id = "cus_1Ab"
    create = stripe_client.v1.payment_intents.create
    create.return_value.client_secret = "pi_123_secret_456"

    response = client.post(URL, json=order | {"amount": 1})

    assert response.status_code == 201
    assert response.json == {"clientSecret": "pi_123_secret_456"}
    customer_params = stripe_client.v1.customers.create.call_args.kwargs["params"]
    assert customer_params == {"metadata": {"order_id": order["orderId"]}}
    create.assert_called_once()
    params = create.call_args.kwargs["params"]
    assert params["amount"] == 2300
    assert params["customer"] == "cus_1Ab"
    assert params["metadata"] == {"order_id": order["orderId"], "book_id": "1"}
    assert params["payment_method_configuration"] == "pmc_fake"


def test_saves_only_the_expected_customer_details(client, stripe_client, order):
    stripe_client.v1.payment_intents.create.return_value.client_secret = "secret"
    order["customer"] |= {"name": " Test Buyer ", "balance": -5000}
    order["customer"]["address"] |= {"city": 5, "planet": "Earth"}

    client.post(URL, json=order)

    params = stripe_client.v1.customers.update.call_args.kwargs["params"]
    address = {
        "line1": "1 Test Street",
        "line2": "",
        "city": "",
        "state": "",
        "postal_code": "123456",
        "country": "SG",
    }
    assert params == {
        "email": "test@example.com",
        "name": "Test Buyer",
        "phone": "+6581234567",
        "address": address,
        "shipping": {"name": "Test Buyer", "phone": "+6581234567", "address": address},
    }


@pytest.mark.parametrize("book_id", [None, "9", 1, ["1"]])
def test_rejects_unknown_book(client, stripe_client, order, book_id):
    response = client.post(URL, json=order | {"bookId": book_id})

    assert response.status_code == 400
    assert response.json == {"error": {"message": "Unknown book."}}
    stripe_client.v1.customers.create.assert_not_called()


@pytest.mark.parametrize(
    "order_id",
    [None, 123, "abc", ORDER_ID[:-1] + "g", ORDER_ID.upper(), ORDER_ID + "\n"],
)
def test_rejects_malformed_order_id(client, stripe_client, order, order_id):
    response = client.post(URL, json=order | {"orderId": order_id})

    assert response.status_code == 400
    assert response.json == {"error": {"message": "Missing or malformed order ID."}}
    stripe_client.v1.customers.create.assert_not_called()


@pytest.mark.parametrize("customer", [None, "Test Buyer", {}])
def test_rejects_missing_customer(client, stripe_client, order, customer):
    response = client.post(URL, json=order | {"customer": customer})

    assert response.status_code == 400
    assert response.json["error"]["type"] == "invalid_details"
    stripe_client.v1.customers.create.assert_not_called()


@pytest.mark.parametrize(
    "details",
    [
        {"email": ""},
        {"name": "  "},
        {"phone": None},
        {"address": None},
        {"address": {"line1": "1 Test Street"}},
        {"address": {"country": "SG"}},
    ],
)
def test_rejects_incomplete_customer(client, stripe_client, order, details):
    order["customer"] |= details

    response = client.post(URL, json=order)

    assert response.status_code == 400
    assert response.json["error"]["type"] == "invalid_details"
    stripe_client.v1.customers.create.assert_not_called()


def test_rejects_email_that_stripe_rejects(client, stripe_client, order):
    stripe_client.v1.customers.update.side_effect = stripe.InvalidRequestError(
        "Invalid email address", "email", code="email_invalid"
    )

    response = client.post(URL, json=order)

    assert response.status_code == 400
    assert response.json == {
        "error": {
            "type": "invalid_details",
            "message": "Please enter a valid email address.",
        }
    }
    stripe_client.v1.payment_intents.create.assert_not_called()


def test_other_customer_errors_are_not_blamed_on_the_buyer(
    client, stripe_client, order
):
    stripe_client.v1.customers.update.side_effect = stripe.InvalidRequestError(
        "Invalid country", "address[country]", code="country_code_invalid"
    )

    response = client.post(URL, json=order)

    assert response.status_code == 500
    assert "type" not in response.json["error"]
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
