import logging
import secrets
from datetime import UTC, datetime, tzinfo
from html.parser import HTMLParser
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import FastAPI, HTTPException
from pydantic import ValidationError

from donetick_mailer.config import Settings
from donetick_mailer.donetick import DonetickClient, DonetickError
from donetick_mailer.mail import Mailer, MailError
from donetick_mailer.models import DonetickUser, ReminderData, WebhookEvent

logger = logging.getLogger(__name__)

REMINDER_EVENT = "task.reminder"
MAILED_REMINDERS = {"pre_due", "due", "overdue", "on_assignment"}


def create_app(settings: Settings, client: DonetickClient, mailer: Mailer) -> FastAPI:
    app = FastAPI(title="Donetick mailer")

    @app.post("/webhook/{token}")
    def webhook(token: str, event: WebhookEvent) -> dict[str, str]:
        if not secrets.compare_digest(token.encode(), settings.webhook_token.encode()):
            raise HTTPException(status_code=401, detail="Unauthorized")
        if event.type != REMINDER_EVENT:
            logger.info("Ignoring webhook event %s", event.type)
            return {"status": "ignored"}
        try:
            reminder = ReminderData.model_validate(event.data)
        except ValidationError:
            logger.warning("Could not read reminder payload")
            return {"status": "ignored"}
        if reminder.type not in MAILED_REMINDERS:
            logger.info("Ignoring reminder type %s", reminder.type)
            return {"status": "ignored"}
        return _deliver(settings, client, mailer, reminder)

    return app


def _deliver(
    settings: Settings,
    client: DonetickClient,
    mailer: Mailer,
    reminder: ReminderData,
) -> dict[str, str]:
    task_name = reminder.name or "A task"
    if not reminder.assignee_username:
        logger.warning("Reminder for %s has no assignee; skipping", task_name)
        return {"status": "skipped"}
    try:
        user = client.find_user(reminder.assignee_username)
    except DonetickError as exc:
        raise HTTPException(
            status_code=500,
            detail="Could not look up Donetick user",
        ) from exc
    if user is None:
        logger.warning("No Donetick user named %s", reminder.assignee_username)
        return {"status": "skipped"}
    if not user.email:
        logger.warning(
            "User %s (%s) has no email address",
            user.username,
            user.display_name or user.username,
        )
        return {"status": "skipped"}

    explanation = _explanation(client, reminder)
    subject, body = _message(reminder, user, settings.donetick_base_url, explanation)
    try:
        mailer.send(user.email, subject, body)
    except MailError as exc:
        raise HTTPException(status_code=500, detail="Could not send email") from exc
    logger.info(
        "Sent %s reminder for %s to %s",
        reminder.type,
        task_name,
        user.username,
    )
    return {"status": "sent"}


def _explanation(client: DonetickClient, reminder: ReminderData) -> str | None:
    if reminder.id is None:
        return None
    description = client.get_description(reminder.id)
    if not description:
        return None
    text = _html_to_text(description)
    return text or None


def _message(
    reminder: ReminderData,
    user: DonetickUser,
    base_url: str,
    explanation: str | None,
) -> tuple[str, str]:
    task_name = reminder.name or "A task"
    due = _format_due(reminder.due_date, user.timezone)
    display_name = user.display_name or user.username
    subject = {
        "pre_due": f"Reminder: {task_name} is due {due}",
        "due": f"{task_name} is due",
        "overdue": f"{task_name} is overdue",
        "on_assignment": f"{task_name} was assigned to you",
    }[reminder.type]
    if reminder.type == "on_assignment":
        detail = f"{task_name} was assigned to you. It is due {due}."
    elif reminder.type == "overdue":
        detail = f"{task_name} is overdue. It was due {due}."
    else:
        detail = f"{task_name} is due {due}."
    parts = [f"Hello {display_name},", "", detail]
    if explanation:
        parts.extend(["", explanation])
    parts.extend(["", base_url, ""])
    return subject, "\n".join(parts)


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"p", "div", "br", "li", "h1", "h2", "h3"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _html_to_text(value: str) -> str:
    parser = _TextExtractor()
    parser.feed(value)
    parser.close()
    lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines()]
    return "\n".join(line for line in lines if line).strip()


def _format_due(due: datetime | None, timezone_name: str | None) -> str:
    if due is None:
        return "an unspecified time"
    if due.tzinfo is None:
        due = due.replace(tzinfo=UTC)
    zone: tzinfo
    try:
        zone = ZoneInfo(timezone_name) if timezone_name else UTC
    except ZoneInfoNotFoundError:
        logger.warning("Unknown timezone %s; using UTC", timezone_name)
        zone = UTC
    return due.astimezone(zone).strftime("%Y-%m-%d %H:%M %Z")
