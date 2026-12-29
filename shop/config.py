import os
from collections.abc import Mapping


class ConfigError(RuntimeError):
    pass


def load_config(environ: Mapping[str, str] = os.environ) -> dict[str, str]:
    secret_key = environ.get("STRIPE_SECRET_KEY", "")
    publishable_key = environ.get("STRIPE_PUBLISHABLE_KEY", "")
    payment_method_config = environ.get("STRIPE_PAYMENT_METHOD_CONFIGURATION", "")

    problems = []
    # rkcs_ keys come from `stripe sandbox create`
    if not secret_key.startswith(("sk_test_", "rk_test_", "rkcs_test_")):
        problems.append(
            "STRIPE_SECRET_KEY must be a test key (sk_test_, rk_test_ or rkcs_test_)"
        )
    if not publishable_key.startswith("pk_test_"):
        problems.append("STRIPE_PUBLISHABLE_KEY must be a test key (pk_test_)")
    if payment_method_config and not payment_method_config.startswith("pmc_"):
        problems.append(
            "STRIPE_PAYMENT_METHOD_CONFIGURATION must start with pmc_ or be blank"
        )
    if problems:
        raise ConfigError(
            "\n  - ".join(["Invalid configuration:", *problems])
            + "\nFix this in .env (see .env.example)."
        )

    return {
        "STRIPE_SECRET_KEY": secret_key,
        "STRIPE_PUBLISHABLE_KEY": publishable_key,
        "STRIPE_PAYMENT_METHOD_CONFIGURATION": payment_method_config,
    }
