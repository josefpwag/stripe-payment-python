from shop.catalog import find_book
from shop.payments import create_payment_intent


def test_create_payment_intent(stripe_client):
    create = stripe_client.v1.payment_intents.create

    payment_intent = create_payment_intent(
        stripe_client, book=find_book("2"), order_id="abc"
    )

    create.assert_called_once_with(
        params={
            "amount": 2500,
            "currency": "sgd",
            "automatic_payment_methods": {"enabled": True},
            "description": "The Making of Prince of Persia: Journals 1985-1993",
            "metadata": {"order_id": "abc", "book_id": "2"},
        },
        options={"idempotency_key": "order-abc"},
    )
    assert payment_intent is create.return_value
