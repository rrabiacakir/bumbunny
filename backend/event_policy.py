"""Public collection policy; demo and live requests must be distinguished."""
from urllib.parse import urlsplit


def collection_policy(config, settings):
    demo = bool(config.get("DEMO_MODE"))
    local_demo = demo and not config.get("PUBLIC_BASE_URL")
    privacy = config.get("EVENT_PRIVACY_URL", "").strip()
    try:
        parsed = urlsplit(privacy)
        valid = parsed.scheme == "https" and bool(parsed.hostname) and not parsed.username and not parsed.password
    except ValueError:
        valid = False
    privacy = privacy if valid else ""
    # A configured public demo never collects personal data. Local demos use fake data only.
    live_ready = not demo and bool(privacy) and bool(config.get("PUBLIC_BASE_URL")) and bool(config.get("COOKIE_SECURE"))
    enabled = bool(settings.get("events_enabled")) and (local_demo or live_ready)
    return {"enabled": enabled, "demo": demo, "privacy_url": privacy}
