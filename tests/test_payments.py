import pytest
import stripe

from shop.catalog import find_book
from shop.payments import (
    PaymentState,
    create_payment_intent,
    find_returned_payment_intent,
    payment_state,
    save_customer,
)

SECRET = "pi_1Ab_secret_456"
PAYMENT_INTENT = stripe.PaymentIntent.construct_from(
    {"id": "pi_1Ab", "client_secret": SECRET}, None
)


def test_save_customer(stripe_client):
    customers = stripe_client.v1.customers
    customers.create.return_value = stripe.Customer.construct_from(
        {"id": "cus_1Ab"}, None
    )
    address = {"line1": "1 Test Street", "postal_code": "123456", "country": "SG"}

    customer_id = save_customer(
        stripe_client,
        order_id="abc",
        email="test@example.com",
        name="Test Buyer",
        phone="+6581234567",
        address=address,
    )

    assert customer_id == "cus_1Ab"
    customers.create.assert_called_once_with(
        params={"metadata": {"order_id": "abc"}},
        options={"idempotency_key": "customer-abc"},
    )
    customers.update.assert_called_once_with(
        "cus_1Ab",
        params={
            "email": "test@example.com",
            "name": "Test Buyer",
            "phone": "+6581234567",
            "address": address,
            "shipping": {
                "name": "Test Buyer",
                "phone": "+6581234567",
                "address": address,
            },
        },
    )


def test_create_payment_intent(stripe_client):
    create = stripe_client.v1.payment_intents.create

    payment_intent = create_payment_intent(
        stripe_client,
        book=find_book("2"),
        order_id="abc",
        customer_id="cus_1Ab",
        payment_method_config="",
    )

    create.assert_called_once_with(
        params={
            "amount": 2500,
            "currency": "sgd",
            "customer": "cus_1Ab",
            "automatic_payment_methods": {"enabled": True},
            "description": "The Making of Prince of Persia: Journals 1985-1993",
            "metadata": {"order_id": "abc", "book_id": "2"},
        },
        options={"idempotency_key": "order-abc"},
    )
    assert payment_intent is create.return_value


def test_create_payment_intent_with_payment_method_config(stripe_client):
    create = stripe_client.v1.payment_intents.create

    create_payment_intent(
        stripe_client,
        book=find_book("2"),
        order_id="abc",
        customer_id="cus_1Ab",
        payment_method_config="pmc_fake",
    )

    params = create.call_args.kwargs["params"]
    assert params["payment_method_configuration"] == "pmc_fake"


def test_finds_returned_payment_intent(stripe_client):
    retrieve = stripe_client.v1.payment_intents.retrieve
    retrieve.return_value = PAYMENT_INTENT

    found = find_returned_payment_intent(stripe_client, "pi_1Ab", SECRET)

    retrieve.assert_called_once_with("pi_1Ab")
    assert found is PAYMENT_INTENT


@pytest.mark.parametrize("client_secret", ["pi_1Ab_secret_457", "pi_1Ab_secret_é"])
def test_wrong_secret_finds_nothing(stripe_client, client_secret):
    stripe_client.v1.payment_intents.retrieve.return_value = PAYMENT_INTENT

    assert find_returned_payment_intent(stripe_client, "pi_1Ab", client_secret) is None


@pytest.mark.parametrize(
    ("payment_intent_id", "client_secret"),
    [
        (None, SECRET),
        ("pi_1Ab", None),
        ("pi_", SECRET),
        ("ch_123", SECRET),
        ("pi_1Ab/cancel", SECRET),
        ("pi_é", SECRET),
        ("pi_1Ab\n", SECRET),
    ],
)
def test_malformed_link_never_reaches_stripe(
    stripe_client, payment_intent_id, client_secret
):
    found = find_returned_payment_intent(
        stripe_client, payment_intent_id, client_secret
    )

    assert found is None
    stripe_client.v1.payment_intents.retrieve.assert_not_called()


def test_unknown_payment_intent_finds_nothing(stripe_client):
    stripe_client.v1.payment_intents.retrieve.side_effect = stripe.InvalidRequestError(
        "No such payment_intent", param="intent", code="resource_missing"
    )

    assert find_returned_payment_intent(stripe_client, "pi_1Ab", SECRET) is None


def test_other_stripe_errors_are_raised(stripe_client):
    stripe_client.v1.payment_intents.retrieve.side_effect = stripe.InvalidRequestError(
        "Something else", param=None, code="parameter_unknown"
    )

    with pytest.raises(stripe.InvalidRequestError):
        find_returned_payment_intent(stripe_client, "pi_1Ab", SECRET)


@pytest.mark.parametrize(
    ("status", "state"),
    [
        ("succeeded", PaymentState.PAID),
        ("processing", PaymentState.PROCESSING),
        ("requires_action", PaymentState.PENDING),
        ("requires_payment_method", PaymentState.FAILED),
        ("requires_confirmation", PaymentState.FAILED),
        ("canceled", PaymentState.FAILED),
    ],
)
def test_payment_state(status, state):
    payment_intent = stripe.PaymentIntent.construct_from(
        {"status": status, "next_action": None}, None
    )

    assert payment_state(payment_intent) is state


@pytest.mark.parametrize(
    ("action", "state"),
    [
        ("paynow_display_qr_code", PaymentState.PENDING),
        ("verify_with_microdeposits", PaymentState.NEEDS_VERIFICATION),
    ],
)
def test_payment_state_depends_on_required_action(action, state):
    payment_intent = stripe.PaymentIntent.construct_from(
        {"status": "requires_action", "next_action": {"type": action}}, None
    )

    assert payment_state(payment_intent) is state
