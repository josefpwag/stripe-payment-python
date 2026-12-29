import stripe

from .catalog import CURRENCY, Book


def create_payment_intent(
    client: stripe.StripeClient, *, book: Book, order_id: str
) -> stripe.PaymentIntent:
    return client.v1.payment_intents.create(
        params={
            "amount": book.amount,
            "currency": CURRENCY,
            "automatic_payment_methods": {"enabled": True},
            "description": book.title,
            "metadata": {"order_id": order_id, "book_id": book.id},
        },
        # Creating it again for the same order returns the first one
        options={"idempotency_key": f"order-{order_id}"},
    )
