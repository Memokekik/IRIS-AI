"""Environment-based configuration for IRIS-AI."""

import os


def setting(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def provider_name() -> str:
    return setting("IRIS_PROVIDER", "mock").lower()
