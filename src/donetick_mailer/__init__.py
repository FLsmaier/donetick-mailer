import uvicorn
from dotenv import load_dotenv

from donetick_mailer.app import create_app
from donetick_mailer.config import load_settings
from donetick_mailer.donetick import DonetickClient, DonetickError
from donetick_mailer.log_config import setup_logging
from donetick_mailer.mail import Mailer, MailError


def main() -> None:
    load_dotenv()
    settings = load_settings()
    setup_logging(settings.log_level)
    client = DonetickClient(settings.donetick_base_url, settings.donetick_api_key)
    mailer = Mailer(settings)
    try:
        client.load_users()
    except DonetickError as exc:
        raise SystemExit(1) from exc
    try:
        mailer.check()
    except MailError as exc:
        raise SystemExit(1) from exc
    app = create_app(settings, client, mailer)
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_config=None,
        access_log=False,
    )
