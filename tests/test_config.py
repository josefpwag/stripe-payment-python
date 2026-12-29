import pytest

from shop.config import ConfigError, load_config

SECRET_KEY = "sk_test_fake"
PUBLISHABLE_KEY = "pk_test_fake"


@pytest.mark.parametrize("secret_key", [SECRET_KEY, "rk_test_fake", "rkcs_test_fake"])
def test_load_config_accepts_test_keys(secret_key):
    environ = {
        "STRIPE_SECRET_KEY": secret_key,
        "STRIPE_PUBLISHABLE_KEY": PUBLISHABLE_KEY,
        "STRIPE_PAYMENT_METHOD_CONFIGURATION": "pmc_fake",
    }

    assert load_config(environ) == environ


@pytest.mark.parametrize("optional", [{}, {"STRIPE_PAYMENT_METHOD_CONFIGURATION": ""}])
def test_payment_method_configuration_is_optional(optional):
    environ = {
        "STRIPE_SECRET_KEY": SECRET_KEY,
        "STRIPE_PUBLISHABLE_KEY": PUBLISHABLE_KEY,
        **optional,
    }

    assert load_config(environ)["STRIPE_PAYMENT_METHOD_CONFIGURATION"] == ""


def test_load_config_rejects_wrong_payment_method_configuration():
    environ = {
        "STRIPE_SECRET_KEY": SECRET_KEY,
        "STRIPE_PUBLISHABLE_KEY": PUBLISHABLE_KEY,
        "STRIPE_PAYMENT_METHOD_CONFIGURATION": "<pmc_your_id>",
    }

    with pytest.raises(ConfigError) as error:
        load_config(environ)

    assert str(error.value).splitlines() == [
        "Invalid configuration:",
        "  - STRIPE_PAYMENT_METHOD_CONFIGURATION must start with pmc_ or be blank",
        "Fix this in .env (see .env.example).",
    ]


def test_load_config_lists_every_missing_key():
    with pytest.raises(ConfigError) as error:
        load_config({})

    assert str(error.value).splitlines() == [
        "Invalid configuration:",
        "  - STRIPE_SECRET_KEY must be a test key (sk_test_, rk_test_ or rkcs_test_)",
        "  - STRIPE_PUBLISHABLE_KEY must be a test key (pk_test_)",
        "Fix this in .env (see .env.example).",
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
