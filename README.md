# Donetick mailer

Receives Donetick circle webhooks and emails the assignee for task reminders
(`pre_due`, `due`, `overdue`, `on_assignment`).

## Configuration

Copy `example .env` to `.env` and fill in the values. Compose passes that file through
with no defaults of its own. `SMTP_SECURITY` is `starttls`, `ssl`, or `none`.

The process exits if a required variable is missing, or if the Donetick API or the
SMTP login fails. A user with no email address is skipped with a warning.

## Run

```bash
uv run donetick-mailer
```

## Docker

`compose.yml` reads `.env` from this directory. Every variable in `example .env` must
be set. Compose refuses to start when one is missing or empty. `HOST` should stay
`0.0.0.0` so the published port can reach the process.

```bash
docker compose up --build -d
```

## Donetick

In Donetick, open Settings, Advanced and set the webhook URL to:

```text
http://<this-machine>:8080/webhook/<WEBHOOK_TOKEN>
```

Donetick must be able to reach that address. Chores in a private project are not sent.

To test, edit a household task assigned to you:

1. Turn notifications on.
2. Add a template of 0 minutes (at due time).
3. Set the due time a few minutes ahead and save.

Assigning the task to yourself does not send an assignment email. A few minutes after
the due time, Donetick posts a `due` reminder and this server sends the mail. Complete
the task afterward so a later overdue template does not mail again.
