from datetime import datetime, timezone


def utc_now():
    """Hora UTC atual como texto ISO, semelhante ao DateTime.UtcNow.ToString("o") do C#."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
