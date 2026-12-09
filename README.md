# Donetick mailer

Receives [Donetick](https://donetick.com/) circle webhooks and emails the assignee
for task reminders (`pre_due`, `due`, `overdue`, `on_assignment`). Donetick itself
is at [donetick/donetick](https://github.com/donetick/donetick).

Copy `example .env` to `.env` and fill in the values. `SMTP_SECURITY` is `starttls`,
`ssl`, or `none`. `HOST` stays `0.0.0.0` so the process accepts connections inside the
container. `MAILER_PORT` is `8080`. Compose copies that value into the container as
`PORT`, which is what the process reads. Donetick uses `PORT` for its own server, so
the mailer has a separate name and a shared `.env` can keep Donetick on `2021`.

The process exits if a required variable is missing, or if the Donetick API or the
SMTP login fails. A user with no email address is skipped with a warning. Chores in a
private project are not sent.

## Run next to Donetick

Pull the image:

```bash
docker pull ghcr.io/flsmaier/donetick-mailer:latest
```

`latest` is the current commit on `main`. A git tag such as `1.0.0` is also published
under that version.

[Donetick's compose example](https://github.com/donetick/donetick) is a single
`donetick` service. Add this mailer to that same file. Compose reads `.env` from the
directory of the compose file for the `${...}` values. Every mailer variable must be
set. Compose refuses to start when one is missing or empty.

Put both services on a network named `donetick_mailer`. Donetick resolves
`donetick-mailer` only on a network both containers share. If Donetick is also
attached to another network, keep `donetick_mailer` on that service as well.

`DONETICK_BASE_URL` is the address this mailer uses to call Donetick. Use the
hostname Donetick is already served on. On `donetick_mailer` the service is also
reachable at `http://donetick:2021`.

```yaml
services:
  donetick:
    image: donetick/donetick:latest
    container_name: donetick
    restart: unless-stopped
    ports:
      - 2021:2021
    volumes:
      - ./data:/donetick-data
      - ./config:/config
    environment:
      DT_ENV: selfhosted
      DT_SQLITE_PATH: /donetick-data/donetick.db
      TZ: Etc/UTC
    healthcheck:
      test: wget --no-verbose --tries=1 --spider http://localhost:2021/api/v1/health || exit 1
      start_period: 1m
      timeout: 5s
      interval: 1m
      retries: 3
    networks:
      - donetick_mailer

  donetick-mailer:
    image: ghcr.io/flsmaier/donetick-mailer:latest
    restart: unless-stopped
    environment:
      DONETICK_BASE_URL: ${DONETICK_BASE_URL:?DONETICK_BASE_URL is required}
      DONETICK_API_KEY: ${DONETICK_API_KEY:?DONETICK_API_KEY is required}
      SMTP_HOST: ${SMTP_HOST:?SMTP_HOST is required}
      SMTP_PORT: ${SMTP_PORT:?SMTP_PORT is required}
      SMTP_SECURITY: ${SMTP_SECURITY:?SMTP_SECURITY is required}
      SMTP_USERNAME: ${SMTP_USERNAME:?SMTP_USERNAME is required}
      SMTP_PASSWORD: ${SMTP_PASSWORD:?SMTP_PASSWORD is required}
      SMTP_FROM: ${SMTP_FROM:?SMTP_FROM is required}
      WEBHOOK_TOKEN: ${WEBHOOK_TOKEN:?WEBHOOK_TOKEN is required}
      HOST: ${HOST:?HOST is required}
      # Donetick's listen port is PORT. This one is only the mailer.
      PORT: ${MAILER_PORT:?MAILER_PORT is required}
      LOG_LEVEL: ${LOG_LEVEL:?LOG_LEVEL is required}
    networks:
      - donetick_mailer

networks:
  donetick_mailer:
```

In Donetick, open Settings, Advanced and set the webhook URL to:

```text
http://donetick-mailer:8080/webhook/<WEBHOOK_TOKEN>
```

Donetick sends that request from inside its container. The host is the Compose
service `donetick-mailer` on `donetick_mailer`, and the port is `MAILER_PORT`.
`localhost` inside the Donetick container is Donetick itself. The mailer port does
not need to be published on the host for this webhook.

To test, edit a household task assigned to you:

1. Turn notifications on.
2. Add a template of 0 minutes (at due time).
3. Set the due time a few minutes ahead and save.

Assigning the task to yourself does not send an assignment email. A few minutes after
the due time, Donetick posts a `due` reminder and this server sends the mail. Complete
the task afterward so a later overdue template does not mail again.

## Run with this repository

`compose.yml` builds `Dockerfile` and publishes `${MAILER_PORT}` on the host. The
same `.env` rules apply.

```bash
docker compose up --build -d
```

When Donetick runs somewhere else, set its webhook to the address that container can
reach on this host:

```text
http://<this-machine>:8080/webhook/<WEBHOOK_TOKEN>
```

When both services share one compose file, keep the service-name URL from the previous
section.

## Development

This project uses Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
cp "example .env" .env
uv sync
uv run donetick-mailer
```

`uv sync` installs the locked dependencies. The process listens on `HOST` and
`PORT`. `PORT` defaults to `8080` when it is unset. Compose is what maps
`MAILER_PORT` onto `PORT` inside the container, so a local run still wants
`PORT=8080` when the shared `.env` sets `PORT` for Donetick. Point Donetick at
`http://<this-machine>:8080/webhook/<WEBHOOK_TOKEN>`. From a Donetick container,
`<this-machine>` is the Docker host.

Check the code the same way CI does:

```bash
uvx ruff check
uvx ruff format --check
```
