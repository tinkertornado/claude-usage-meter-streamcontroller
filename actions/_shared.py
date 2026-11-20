"""
Shared constants and helpers for the Claude Usage (Official) actions: the
progress-ring drawing, brand colors, and the official usage API client.
"""

import json
import os
import threading

from PIL import Image, ImageDraw

DEFAULT_REFRESH_SECONDS = 60

# Claude / Anthropic brand palette (https://www.anthropic.com brand colors:
# cream #faf9f5, light gray #e8e6dc, dark #141413, orange accent #d97757,
# green accent #788c5d). There's no official "alert red" in the brand kit,
# so the two hottest stops are hand-picked, more saturated shades of the
# orange accent that stay in the same warm family instead of jumping to a
# generic stock red.
CLAUDE_CREAM = (250, 249, 245)
CLAUDE_LIGHT_GRAY = (232, 230, 220)
CLAUDE_DARK = (20, 20, 19)
CLAUDE_GREEN = (120, 140, 93)
CLAUDE_ORANGE = (217, 119, 87)
CLAUDE_RUST = (168, 66, 34)
CLAUDE_RUST_DARK = (122, 45, 21)

COLOR_OK = [*CLAUDE_GREEN, 255]
COLOR_WARN = [*CLAUDE_ORANGE, 255]
COLOR_CRIT = [*CLAUDE_RUST, 255]
COLOR_NONE = [0, 0, 0, 0]

LABEL_OUTLINE = {"outline_width": 2, "outline_color": [*CLAUDE_DARK, 190]}

# Rendered at 4x and downsampled - PIL's arc drawing has no anti-aliasing of
# its own, so this is a cheap way to avoid a jagged ring on the key.
RING_CANVAS = 1024
RING_OUTPUT = 256
RING_THICKNESS = 90
RING_INSET = 70
RING_TRACK_COLOR = (*CLAUDE_LIGHT_GRAY, 55)
RING_OVERFLOW_COLOR = (*CLAUDE_RUST_DARK, 255)


def render_ring_image(percent: float, color) -> "Image.Image":
    """
    Draws a circular progress ring (0-100%, clockwise from the top) as a
    transparent-background RGBA image, meant to be used as the key's media
    so it sits behind the text labels.
    """
    size = RING_CANVAS
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    bbox = [RING_INSET, RING_INSET, size - RING_INSET, size - RING_INSET]

    draw.arc(bbox, start=0, end=360, fill=RING_TRACK_COLOR, width=RING_THICKNESS)

    sweep = max(0.0, min(percent, 100.0)) / 100.0 * 360.0
    if sweep > 0.5:
        # Start at the top (12 o'clock) and sweep clockwise.
        draw.arc(bbox, start=-90, end=-90 + sweep, fill=tuple(color), width=RING_THICKNESS)

    if percent > 100:
        outer = [c + (-40 if i < 2 else 40) for i, c in enumerate(bbox)]
        draw.arc(outer, start=0, end=360, fill=RING_OVERFLOW_COLOR, width=28)

    return img.resize((RING_OUTPUT, RING_OUTPUT), Image.LANCZOS)


# --------------------------------------------------------------------------- #
# Dual ring (session outer, week inner) - a self-contained key face with its
# own text, laid out to stay readable on 96 px Stream Deck Neo keys.
# --------------------------------------------------------------------------- #

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts")
DUAL_BG_TOP = (34, 33, 31)
DUAL_BG_BOTTOM = (12, 12, 11)
DUAL_TRACK = (54, 53, 50)
DUAL_MUTED = (184, 180, 168)
_font_cache: dict = {}


def _font(name: str, size: int):
    from PIL import ImageFont

    key = (name, size)
    if key not in _font_cache:
        try:
            _font_cache[key] = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
        except OSError:
            _font_cache[key] = ImageFont.load_default(size)
    return _font_cache[key]


def _ring(draw, box, percent, color, width):
    """Track + progress arc with rounded ends, clockwise from 12 o'clock."""
    import math

    draw.arc(box, 0, 360, fill=DUAL_TRACK, width=width)
    sweep = max(0.0, min(float(percent), 100.0)) * 3.6
    if sweep < 0.5:
        return
    end = -90 + sweep
    draw.arc(box, -90, end, fill=color, width=width)
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    r = (box[2] - box[0]) / 2 - width / 2
    for a in (-90, end):
        x = cx + r * math.cos(math.radians(a))
        y = cy + r * math.sin(math.radians(a))
        draw.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=color)


def status_rgb(percent: float) -> tuple:
    if percent >= 90:
        return CLAUDE_RUST
    if percent >= 70:
        return CLAUDE_ORANGE
    return CLAUDE_GREEN


def render_dual_ring(session_pct, session_caption: str, week_pct) -> "Image.Image":
    """
    Outer ring = 5-hour session, inner ring = weekly. Center shows the session
    percentage, the session caption (time left), and the weekly percentage.
    Pass None for a percentage that isn't available; its ring stays empty.
    """
    n = RING_CANVAS
    img = Image.new("RGB", (n, n))
    d = ImageDraw.Draw(img)
    for y in range(0, n, 2):
        t = y / n
        c = tuple(int(DUAL_BG_TOP[i] + (DUAL_BG_BOTTOM[i] - DUAL_BG_TOP[i]) * t) for i in range(3))
        d.rectangle([0, y, n, y + 1], fill=c)

    w_out, w_in = int(n * 0.075), int(n * 0.05)
    m_out = int(n * 0.045)
    m_in = m_out + w_out + int(n * 0.03)
    s = session_pct if session_pct is not None else 0
    wk = week_pct if week_pct is not None else 0
    _ring(d, [m_out, m_out, n - m_out, n - m_out], s, status_rgb(s), w_out)
    _ring(d, [m_in, m_in, n - m_in, n - m_in], wk, status_rgb(wk), w_in)
    if s > 100:  # over the limit: thin rust halo on the outside
        d.ellipse([6, 6, n - 6, n - 6], outline=CLAUDE_RUST_DARK, width=12)

    cx = n / 2
    big = _font("NotoSans-Bold.ttf", int(n * 0.215))
    small = _font("NotoSans-Medium.ttf", int(n * 0.088))
    small_bold = _font("NotoSans-Bold.ttf", int(n * 0.088))

    session_text = f"{round(session_pct)}%" if session_pct is not None else "–"
    d.text((cx, n * 0.43), session_text, font=big, fill=CLAUDE_CREAM, anchor="mm")
    if session_caption:
        d.text((cx, n * 0.585), session_caption, font=small, fill=DUAL_MUTED, anchor="mm")

    week_text = f"wk {round(week_pct)}%" if week_pct is not None else "wk –"
    dot = n * 0.026
    tw = d.textlength(week_text, font=small_bold)
    gap = n * 0.018
    x0 = cx - (dot * 2 + gap + tw) / 2
    y = n * 0.69
    d.ellipse([x0, y - dot, x0 + dot * 2, y + dot], fill=status_rgb(wk))
    d.text((x0 + dot * 2 + gap, y), week_text, font=small_bold, fill=CLAUDE_CREAM, anchor="lm")

    return img.resize((RING_OUTPUT, RING_OUTPUT), Image.LANCZOS).convert("RGBA")


def humanize_seconds(seconds: float) -> str:
    seconds = max(0, int(seconds))
    days, remainder = divmod(seconds, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes = remainder // 60
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


def parse_int(value, default: int, minimum: int | None = None) -> int:
    try:
        result = int(str(value).strip())
    except (TypeError, ValueError):
        result = default
    if minimum is not None:
        result = max(minimum, result)
    return result


# --------------------------------------------------------------------------- #
# Official usage (same numbers as Claude Code's /usage screen)
# --------------------------------------------------------------------------- #
#
# Anthropic meters plan limits as a utilization percentage, not raw tokens, so
# anything derived from local token counts (ccusage) is only an estimate. This
# endpoint is what Claude Code itself uses for /usage. It authenticates with the
# OAuth token Claude Code stores in ~/.claude/.credentials.json. We never
# refresh that token ourselves - doing so would rotate the refresh token out
# from under Claude Code - so if it has expired, just run `claude` once.

USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
CREDENTIALS_PATH = os.path.expanduser("~/.claude/.credentials.json")
USAGE_CACHE_SECONDS = 50
MIN_API_REFRESH_SECONDS = 30


class AuthExpired(RuntimeError):
    pass


_usage_lock = threading.Lock()
_usage_cache = {"time": 0.0, "data": None}


def _read_access_token() -> str:
    import time

    try:
        with open(CREDENTIALS_PATH) as f:
            oauth = json.load(f).get("claudeAiOauth") or {}
    except FileNotFoundError:
        raise AuthExpired(f"{CREDENTIALS_PATH} not found - log in with `claude`")
    token = oauth.get("accessToken")
    if not token:
        raise AuthExpired("no Claude Code OAuth token - log in with `claude`")
    expires_at = oauth.get("expiresAt")
    if expires_at and expires_at / 1000 < time.time():
        raise AuthExpired("Claude Code token expired - run `claude` once to refresh it")
    return token


def fetch_official_usage(max_age: float = USAGE_CACHE_SECONDS) -> dict:
    """
    Returns the parsed /api/oauth/usage response. Results are cached and shared
    between all keys so several keys don't multiply the request rate.
    """
    import time
    import urllib.error
    import urllib.request

    with _usage_lock:
        cached = _usage_cache["data"]
        if cached is not None and time.monotonic() - _usage_cache["time"] < max_age:
            return cached

        request = urllib.request.Request(
            USAGE_URL,
            headers={
                "Authorization": f"Bearer {_read_access_token()}",
                "anthropic-beta": "oauth-2025-04-20",
                "Content-Type": "application/json",
                "User-Agent": "claude-code-streamcontroller-usage",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as resp:
                data = json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise AuthExpired(f"usage API HTTP {e.code} - run `claude` to re-authenticate")
            if e.code == 429 and cached is not None:
                return cached  # rate limited: keep showing the last good value
            raise RuntimeError(f"usage API HTTP {e.code}")
        except urllib.error.URLError as e:
            if cached is not None:
                return cached  # offline blip: keep showing the last good value
            raise RuntimeError(f"usage API unreachable: {e.reason}")

        _usage_cache["data"] = data
        _usage_cache["time"] = time.monotonic()
        return data


def seconds_until(iso_timestamp: str | None):
    from datetime import datetime, timezone

    if not iso_timestamp:
        return None
    try:
        end_dt = datetime.fromisoformat(iso_timestamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (end_dt - datetime.now(timezone.utc)).total_seconds()


def color_for_percent(percent: float):
    if percent >= 90:
        return COLOR_CRIT
    if percent >= 70:
        return COLOR_WARN
    return COLOR_OK


def set_static_icon(action, size: float = 0.55, valign: float = -0.65) -> None:
    """Falls back to the plain plugin icon when there's no percentage to draw
    a ring for (no limit configured, error, no data)."""
    icon_path = os.path.join(action.plugin_base.PATH, "assets", "icon.png")
    if os.path.isfile(icon_path):
        action.set_media(media_path=icon_path, size=size, valign=valign)
