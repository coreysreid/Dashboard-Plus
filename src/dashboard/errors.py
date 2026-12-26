"""Errors whose message is written for the person using the program, not a programmer."""


class PlainError(Exception):
    """An error with a message that can be shown on screen as it is."""


def with_label(label: str, message: str) -> str:
    """A field's problem as a sentence: "Name is required.", or the message alone when it is a sentence already, such as
    "Is this on order? Add it as On order instead." (decision 0399)."""
    return message if not label or message[:1].isupper() else f"{label} {message}"
