import runpy

import pytest


def test_app_starts_with_test_keys(monkeypatch, pytestconfig):
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setenv("STRIPE_PUBLISHABLE_KEY", "pk_test_fake")

    module = runpy.run_path(str(pytestconfig.rootpath / "app.py"))

    assert module["app"].config["STRIPE_PUBLISHABLE_KEY"] == "pk_test_fake"


def test_app_exits_without_keys(monkeypatch, pytestconfig):
    monkeypatch.delenv("STRIPE_SECRET_KEY", raising=False)
    monkeypatch.delenv("STRIPE_PUBLISHABLE_KEY", raising=False)

    with pytest.raises(SystemExit) as error:
        runpy.run_path(str(pytestconfig.rootpath / "app.py"))

    assert str(error.value).startswith("Invalid configuration:")
