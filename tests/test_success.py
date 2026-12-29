import pytest
import stripe

ORDER_ID = "3f2b8c1e-5d4a-4b6f-9e7d-1a2b3c4d5e6f"
RETURN_URL = "/success?payment_intent=pi_1Ab&payment_intent_client_secret=pi_1Ab_secret"


@pytest.fixture
def return_with(client, stripe_client):
    def return_with(**fields):
        payment_intent = {
            "id": "pi_1Ab",
            "client_secret": "pi_1Ab_secret",
            "status": "succeeded",
            "next_action": None,
            "amount": 1999,
            "currency": "sgd",
            "receipt_email": "test@example.com",
            "metadata": {"book_id": "2", "order_id": ORDER_ID},
        }
        stripe_client.v1.payment_intents.retrieve.return_value = (
            stripe.PaymentIntent.construct_from(payment_intent | fields, None)
        )
        return client.get(RETURN_URL)

    return return_with


def test_paid_order_shows_what_was_charged(return_with):
    response = return_with(status="succeeded")

    assert response.status_code == 200
    assert "<title>Order confirmation · Stripe Press Shop</title>" in response.text
    assert "<h1>Success!</h1>" in response.text
    assert "The Making of Prince of Persia" in response.text
    assert "Total charged" in response.text
    assert "$19.99" in response.text
    assert ">pi_1Ab</code>" in response.text
    assert "test@example.com" in response.text
    assert response.headers["Cache-Control"] == "no-store"
    assert "Refresh" not in response.headers


def test_missing_details_are_left_out(return_with):
    response = return_with(receipt_email=None, metadata={})

    assert response.status_code == 200
    assert "Total charged" in response.text
    assert "Item" not in response.text
    assert "Receipt email" not in response.text


def test_processing_payment_is_not_shown_as_charged(return_with):
    response = return_with(status="processing")

    assert response.status_code == 200
    assert "<h1>Payment processing</h1>" in response.text
    assert "$19.99" in response.text
    assert ">pi_1Ab</code>" in response.text
    assert "Total charged" not in response.text
    assert "Refresh" not in response.headers


def test_pending_payment_keeps_checking(return_with):
    response = return_with(status="requires_action")

    assert response.status_code == 200
    assert "<title>Waiting for your payment · " in response.text
    assert "<h1>Waiting for your payment</h1>" in response.text
    assert "$19.99" in response.text
    assert "Total charged" not in response.text
    assert response.headers["Refresh"] == "5"


def test_pending_payment_can_return_to_the_same_order(client, return_with):
    response = return_with(status="requires_action")
    link = f"/checkout?item=2&order={ORDER_ID}"

    assert f'href="{link.replace("&", "&amp;")}"' in response.text
    assert f'data-order-id="{ORDER_ID}"' in client.get(link).text


def test_unverified_bank_account_links_to_verification(return_with):
    url = "https://payments.stripe.com/microdeposit/test"
    response = return_with(
        status="requires_action",
        next_action={
            "type": "verify_with_microdeposits",
            "verify_with_microdeposits": {"hosted_verification_url": url},
        },
    )

    assert response.status_code == 200
    assert "<title>Verify your bank account · " in response.text
    assert "<h1>Verify your bank account</h1>" in response.text
    assert f'href="{url}"' in response.text
    assert "$19.99" in response.text
    assert ">Total</dt>" in response.text
    assert "Refresh" not in response.headers


@pytest.mark.parametrize("status", ["requires_payment_method", "canceled"])
def test_failed_payment_returns_to_checkout(client, return_with, status):
    response = return_with(status=status)

    assert response.status_code == 302
    assert response.location == "/checkout?item=2&payment=failed"
    assert "Your payment was not completed." in client.get(response.location).text


def test_failed_payment_for_unknown_book_returns_to_shop(return_with):
    response = return_with(status="canceled", metadata={})

    assert response.status_code == 302
    assert response.location == "/"


def test_link_with_the_wrong_secret_is_not_found(return_with):
    response = return_with(client_secret="pi_1Ab_another_secret")

    assert response.status_code == 404
    assert "<h1>Payment not found</h1>" in response.text
    assert "pi_1Ab" not in response.text


def test_success_without_a_payment_is_not_found(client):
    response = client.get("/success")

    assert response.status_code == 404
    assert "<h1>Payment not found</h1>" in response.text


def test_stripe_outage_does_not_look_like_a_failed_payment(client, stripe_client):
    retrieve = stripe_client.v1.payment_intents.retrieve
    retrieve.side_effect = stripe.APIConnectionError("private detail")

    response = client.get(RETURN_URL)

    assert response.status_code == 500
    assert "your payment may still have gone through" in response.text
    assert "private detail" not in response.text
