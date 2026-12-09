import os
from dataclasses import dataclass
from typing import NoReturn

from rich.console import Console

REQUIRED_ENV = (
    "DONETICK_BASE_URL",
    "DONETICK_API_KEY",
    "SMTP_HOST",
    "SMTP_USERNAME",
    "SMTP_PASSWORD",
    "SMTP_FROM",
    "WEBHOOK_TOKEN",
)

SMTP_SECURITY_VALUES = ("starttls", "ssl", "none")
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


@dataclass(frozen=True)
class Settings:
    donetick_base_url: str
    donetick_api_key: str
    smtp_host: str
    smtp_port: int
    smtp_security: str
    smtp_username: str
    smtp_password: str
    smtp_from: str
    webhook_token: str
    host: str
    port: int
    log_level: str


def load_settings() -> Settings:
    """Read process environment. Exit when a required value is missing or invalid."""
    missing = [name for name in REQUIRED_ENV if not os.environ.get(name, "").strip()]
    if missing:
        names = ", ".join(missing)
        label = "variable is" if len(missing) == 1 else "variables are"
        _warn_and_exit(f"Required environment {label} not set: {names}.")

    smtp_port = _port("SMTP_PORT", os.environ.get("SMTP_PORT", "587"))
    port = _port("PORT", os.environ.get("PORT", "8080"))
    smtp_security = (
        os.environ.get("SMTP_SECURITY", "starttls").strip().lower() or "starttls"
    )
    if smtp_security not in SMTP_SECURITY_VALUES:
        allowed = ", ".join(SMTP_SECURITY_VALUES)
        _warn_and_exit(f"SMTP_SECURITY must be one of {allowed}.")

    log_level = os.environ.get("LOG_LEVEL", "INFO").strip().upper() or "INFO"
    if log_level not in LOG_LEVELS:
        allowed = ", ".join(LOG_LEVELS)
        _warn_and_exit(f"LOG_LEVEL must be one of {allowed}.")

    host = os.environ.get("HOST", "0.0.0.0").strip() or "0.0.0.0"
    return Settings(
        donetick_base_url=os.environ["DONETICK_BASE_URL"].strip().rstrip("/"),
        donetick_api_key=os.environ["DONETICK_API_KEY"].strip(),
        smtp_host=os.environ["SMTP_HOST"].strip(),
        smtp_port=smtp_port,
        smtp_security=smtp_security,
        smtp_username=os.environ["SMTP_USERNAME"].strip(),
        smtp_password=os.environ["SMTP_PASSWORD"].strip(),
        smtp_from=os.environ["SMTP_FROM"].strip(),
        webhook_token=os.environ["WEBHOOK_TOKEN"].strip(),
        host=host,
        port=port,
        log_level=log_level,
    )


def _port(name: str, raw: str) -> int:
    text = raw.strip() or ("587" if name == "SMTP_PORT" else "8080")
    try:
        value = int(text)
    except ValueError:
        _warn_and_exit(f"{name} must be an integer between 1 and 65535.")
    if not 1 <= value <= 65535:
        _warn_and_exit(f"{name} must be an integer between 1 and 65535.")
    return value


def _warn_and_exit(message: str) -> NoReturn:
    Console(stderr=True).print(f"[bold yellow]Warning:[/bold yellow] {message}")
    raise SystemExit(1)
