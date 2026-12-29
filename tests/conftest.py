from types import SimpleNamespace
from unittest.mock import create_autospec

import pytest
import stripe

from shop import create_app

TEST_CONFIG = {
    "TESTING": True,
    "STRIPE_SECRET_KEY": "sk_test_fake",
    "STRIPE_PUBLISHABLE_KEY": "pk_test_fake",
    "STRIPE_PAYMENT_METHOD_CONFIGURATION": "pmc_fake",
}


@pytest.fixture
def stripe_client():
    customers = create_autospec(stripe.CustomerService, instance=True)
    payment_intents = create_autospec(stripe.PaymentIntentService, instance=True)
    return SimpleNamespace(
        v1=SimpleNamespace(customers=customers, payment_intents=payment_intents)
    )


@pytest.fixture
def app(stripe_client):
    return create_app(TEST_CONFIG, stripe_client)


@pytest.fixture
def client(app):
    return app.test_client()
