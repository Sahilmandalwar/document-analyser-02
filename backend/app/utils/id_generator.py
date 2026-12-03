import uuid


def generate_id(prefix: str = "") -> str:
    """Generate a unique string identifier, optionally prefixed."""
    raw = uuid.uuid4().hex
    return f"{prefix}_{raw}" if prefix else raw
