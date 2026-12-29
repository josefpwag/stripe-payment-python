import pytest

from shop.config import ConfigError, load_config

SECRET_KEY = "sk_test_fake"
PUBLISHABLE_KEY = "pk_test_fake"


@pytest.mark.parametrize("secret_key", [SECRET_KEY, "rk_test_fake", "rkcs_test_fake"])
def test_load_config_accepts_test_keys(secret_key):
    environ = {
        "STRIPE_SECRET_KEY": secret_key,
        "STRIPE_PUBLISHABLE_KEY": PUBLISHABLE_KEY,
    }

    assert load_config(environ) == environ


def test_load_config_lists_every_missing_key():
    with pytest.raises(ConfigError) as error:
        load_config({})

    assert str(error.value).splitlines() == [
        "Invalid configuration:",
        "  - STRIPE_SECRET_KEY must be a test key (sk_test_, rk_test_ or rkcs_test_)",
        "  - STRIPE_PUBLISHABLE_KEY must be a test key (pk_test_)",
        "Set your Stripe test keys in .env (see .env.example).",
    ]


@pytest.mark.parametrize(
    ("secret_key", "publishable_key", "problem"),
    [
        ("<your-secret-key>", PUBLISHABLE_KEY, "STRIPE_SECRET_KEY"),
        ("sk_live_fake", PUBLISHABLE_KEY, "STRIPE_SECRET_KEY"),
        ("rk_live_fake", PUBLISHABLE_KEY, "STRIPE_SECRET_KEY"),
        (PUBLISHABLE_KEY, PUBLISHABLE_KEY, "STRIPE_SECRET_KEY"),
        (SECRET_KEY, "<your-publishable-key>", "STRIPE_PUBLISHABLE_KEY"),
        (SECRET_KEY, "pk_live_fake", "STRIPE_PUBLISHABLE_KEY"),
        (SECRET_KEY, SECRET_KEY, "STRIPE_PUBLISHABLE_KEY"),
    ],
)
def test_load_config_rejects_wrong_key(secret_key, publishable_key, problem):
    environ = {
        "STRIPE_SECRET_KEY": secret_key,
        "STRIPE_PUBLISHABLE_KEY": publishable_key,
    }

    with pytest.raises(ConfigError) as error:
        load_config(environ)

    message = str(error.value)
    assert message.count("must be a test key") == 1
    assert f"{problem} must be a test key" in message
    assert secret_key not in message
    assert publishable_key not in message
