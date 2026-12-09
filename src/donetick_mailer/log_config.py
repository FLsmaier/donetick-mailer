import logging

from rich.logging import RichHandler


def setup_logging(log_level: str) -> None:
    """Send application logs to the console through Rich."""
    handler = RichHandler(show_path=False)
    logging.basicConfig(
        level=log_level,
        format="[%(name)s] %(message)s",
        datefmt="[%X]",
        handlers=[handler],
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
