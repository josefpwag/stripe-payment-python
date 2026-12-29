import stripe

# Keep in step with the stripe version in requirements.txt
API_VERSION = "2026-12-16.endive"


def create_stripe_client(secret_key: str) -> stripe.StripeClient:
    # By default the client never retries and waits up to 80 seconds
    return stripe.StripeClient(
        secret_key,
        stripe_version=API_VERSION,
        max_network_retries=2,
        http_client=stripe.RequestsClient(timeout=10),
    )
