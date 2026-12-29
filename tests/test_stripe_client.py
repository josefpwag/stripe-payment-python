import stripe

from shop import create_app
from shop.stripe_client import API_VERSION

CONFIG = {"STRIPE_SECRET_KEY": "sk_test_fake"}


def test_api_version_matches_installed_library():
    assert API_VERSION == stripe.api_version


def test_client_sends_secret_key_and_api_version(monkeypatch):
    sent = {}

    def fake_request(self, method, url, headers, post_data=None):
        sent.update(headers)
        return "{}", 200, {}

    monkeypatch.setattr(stripe.RequestsClient, "request", fake_request)
    app = create_app(CONFIG)

    app.extensions["stripe"].v1.balance.retrieve()

    assert sent["Authorization"] == "Bearer sk_test_fake"
    assert sent["Stripe-Version"] == API_VERSION


def test_app_uses_given_stripe_client():
    stripe_client = object()

    app = create_app(CONFIG, stripe_client)

    assert app.extensions["stripe"] is stripe_client


def test_secret_key_is_not_in_app_config(app):
    assert "STRIPE_SECRET_KEY" not in app.config
