import os


def service_url() -> str:
    return os.environ.get("SAMPLE_SERVICE_URL", "http://localhost:8000")


def service_key() -> str | None:
    return os.environ.get("SAMPLE_SERVICE_KEY")
