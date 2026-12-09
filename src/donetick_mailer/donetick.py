import logging
import threading

import httpx
from pydantic import TypeAdapter, ValidationError

from donetick_mailer.models import Chore, DonetickUser

logger = logging.getLogger(__name__)

_USERS = TypeAdapter(list[DonetickUser])


class DonetickError(Exception):
    """Donetick could not be read."""


class DonetickClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 20) -> None:
        self._http = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={"Accept": "application/json", "secretkey": api_key},
            timeout=timeout,
        )
        self._lock = threading.Lock()
        self._users_by_username: dict[str, DonetickUser] = {}

    @property
    def user_count(self) -> int:
        with self._lock:
            return len(self._users_by_username)

    def load_users(self) -> None:
        users = self._fetch_users()
        by_username = {user.username.casefold(): user for user in users}
        with self._lock:
            self._users_by_username = by_username
        logger.info("Loaded %s Donetick users", len(by_username))

    def find_user(self, username: str) -> DonetickUser | None:
        key = username.casefold()
        with self._lock:
            cached = self._users_by_username.get(key)
        if cached is not None:
            return cached
        logger.info("User %s is not cached; refreshing Donetick users", username)
        self.load_users()
        with self._lock:
            return self._users_by_username.get(key)

    def get_description(self, chore_id: int) -> str | None:
        """Return the chore explanation, or None when it is missing or unreadable."""
        try:
            response = self._http.get(f"/api/v1/chores/{chore_id}")
        except httpx.HTTPError as exc:
            logger.warning("Could not read chore %s: %s", chore_id, exc)
            return None
        if response.status_code != 200:
            logger.warning(
                "Could not read chore %s (%s)", chore_id, response.status_code
            )
            return None
        try:
            payload = response.json()
        except ValueError:
            logger.warning("Chore %s was not valid JSON", chore_id)
            return None
        if isinstance(payload, dict) and "res" in payload:
            chore = payload["res"]
        else:
            chore = payload
        try:
            return Chore.model_validate(chore).description
        except ValidationError as exc:
            logger.warning("Could not read chore %s: %s", chore_id, exc)
            return None

    def _fetch_users(self) -> list[DonetickUser]:
        try:
            response = self._http.get("/api/v1/users/")
        except httpx.HTTPError as exc:
            logger.error("Donetick request failed: %s", exc)
            raise DonetickError("Donetick request failed") from exc
        if response.status_code != 200:
            detail = response.text.strip().replace("\n", " ")
            logger.error(
                "Donetick request failed (%s): %s",
                response.status_code,
                detail[:300],
            )
            raise DonetickError(f"Donetick request failed ({response.status_code})")
        try:
            payload = response.json()
        except ValueError as exc:
            logger.error("Donetick returned invalid JSON")
            raise DonetickError("Donetick returned invalid JSON") from exc
        items = payload.get("res") if isinstance(payload, dict) else payload
        try:
            return _USERS.validate_python(items)
        except ValidationError as exc:
            logger.error("Could not read Donetick users: %s", exc)
            raise DonetickError("Could not read Donetick users") from exc
