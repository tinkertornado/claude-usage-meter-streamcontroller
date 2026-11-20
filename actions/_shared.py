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


def _dim(color: tuple, amount: float = 0.62) -> tuple:
    """Blend a color toward the ring track so an unfocused ring recedes."""
    return tuple(int(color[i] + (DUAL_TRACK[i] - color[i]) * amount) for i in range(3))


def _fit_font(draw, text: str, name: str, size: int, max_width: float):
    font = _font(name, size)
    while size > 8 and draw.textlength(text, font=font) > max_width:
        size -= 4
        font = _font(name, size)
    return font


def render_dual_ring(session_pct, week_pct, focus: str, label: str, caption: str) -> "Image.Image":
    """
    Outer ring = 5-hour session, inner ring = weekly. `focus` is "session" or
    "week": the focused ring is drawn at full color, the other one dimmed, and
    the center shows only the focused limit - a short label, a big percentage
    and a large caption (time until reset) - so it stays readable on 96 px keys.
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
    session_focus = focus != "week"
    s_color = status_rgb(s) if session_focus else _dim(status_rgb(s))
    w_color = status_rgb(wk) if not session_focus else _dim(status_rgb(wk))
    _ring(d, [m_out, m_out, n - m_out, n - m_out], s, s_color, w_out)
    _ring(d, [m_in, m_in, n - m_in, n - m_in], wk, w_color, w_in)
    if s > 100:  # session over the limit: thin rust halo on the outside
        d.ellipse([6, 6, n - 6, n - 6], outline=CLAUDE_RUST_DARK, width=12)

    pct = session_pct if session_focus else week_pct
    color = status_rgb(s if session_focus else wk)
    inner = n - 2 * (m_in + w_in) - n * 0.06   # usable width inside the inner ring
    cx = n / 2

    label_font = _fit_font(d, label, "NotoSans-Bold.ttf", int(n * 0.105), inner * 0.8)
    d.text((cx, n * 0.335), label, font=label_font, fill=color, anchor="mm")

    pct_text = f"{round(pct)}%" if pct is not None else "–"
    pct_font = _fit_font(d, pct_text, "NotoSans-Bold.ttf", int(n * 0.25), inner)
    d.text((cx, n * 0.50), pct_text, font=pct_font, fill=CLAUDE_CREAM, anchor="mm")

    if caption:
        cap_font = _fit_font(d, caption, "NotoSans-Bold.ttf", int(n * 0.135), inner * 0.92)
        d.text((cx, n * 0.665), caption, font=cap_font, fill=CLAUDE_LIGHT_GRAY, anchor="mm")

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
BACKOFF_START_SECONDS = 60
BACKOFF_MAX_SECONDS = 600
# Last good response, so a restart (or a rate-limited start) shows real numbers
# straight away instead of an error. Contains usage percentages only - no token.
DISK_CACHE_PATH = os.path.join(
    os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"),
    "claude-usage-official", "last.json",
)


class AuthExpired(RuntimeError):
    pass


class RateLimited(RuntimeError):
    pass


_usage_lock = threading.Lock()
_usage_cache = {"time": 0.0, "data": None, "backoff_until": 0.0, "backoff": 0.0}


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


def _load_disk_cache():
    try:
        with open(DISK_CACHE_PATH) as f:
            return json.load(f).get("data")
    except (OSError, ValueError):
        return None


def _save_disk_cache(data: dict) -> None:
    import time

    try:
        os.makedirs(os.path.dirname(DISK_CACHE_PATH), exist_ok=True)
        tmp = DISK_CACHE_PATH + ".tmp"
        with open(tmp, "w") as f:
            json.dump({"fetched_at": time.time(), "data": data}, f)
        os.replace(tmp, DISK_CACHE_PATH)
    except OSError:
        pass  # the disk cache is a nicety; never fail a refresh over it


def _without_expired_windows(data: dict) -> dict:
    """In an old response, a window whose reset time has passed no longer
    reflects reality - its usage has reset - so show it as empty."""
    out = dict(data)
    for key in ("five_hour", "seven_day"):
        window = out.get(key)
        if isinstance(window, dict):
            left = seconds_until(window.get("resets_at"))
            if left is not None and left <= 0:
                out[key] = {**window, "utilization": None, "resets_at": None}
    return out


def fetch_official_usage(max_age: float = USAGE_CACHE_SECONDS) -> dict:
    """
    Returns the parsed /api/oauth/usage response. Results are cached and shared
    between all keys so several keys don't multiply the request rate. On HTTP
    429 the plugin backs off (60 s doubling to 10 min) and keeps showing the
    last good value, from memory or from the on-disk cache.
    """
    import time
    import urllib.error
    import urllib.request

    with _usage_lock:
        now = time.monotonic()
        if _usage_cache["data"] is None:
            disk = _load_disk_cache()
            if disk is not None:
                _usage_cache["data"] = disk  # time stays 0 -> still refetched below
        cached = _usage_cache["data"]
        if cached is not None and now - _usage_cache["time"] < max_age:
            return _without_expired_windows(cached)
        if now < _usage_cache["backoff_until"]:
            if cached is not None:
                return _without_expired_windows(cached)
            raise RateLimited("usage API rate limited - backing off")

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
            if e.code == 429:
                try:
                    retry_after = float(e.headers.get("Retry-After") or 0)
                except ValueError:
                    retry_after = 0
                backoff = min(max(_usage_cache["backoff"] * 2, BACKOFF_START_SECONDS, retry_after),
                              BACKOFF_MAX_SECONDS)
                _usage_cache["backoff"] = backoff
                _usage_cache["backoff_until"] = now + backoff
                if cached is not None:
                    return _without_expired_windows(cached)
                raise RateLimited(f"usage API rate limited - retrying in {int(backoff)}s")
            raise RuntimeError(f"usage API HTTP {e.code}")
        except urllib.error.URLError as e:
            if cached is not None:
                return _without_expired_windows(cached)  # offline blip
            raise RuntimeError(f"usage API unreachable: {e.reason}")

        _usage_cache.update(data=data, time=now, backoff=0.0, backoff_until=0.0)
        _save_disk_cache(data)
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


# --------------------------------------------------------------------------- #
# Status faces (loading / waiting / error) in the same ring style as the data
# faces. Errors take over the whole key in red so they can't be mistaken for
# a high-usage reading (which uses rust on the normal dark background).
# --------------------------------------------------------------------------- #

ERROR_RED = (226, 72, 52)
ERROR_BG_TOP = (112, 28, 18)
ERROR_BG_BOTTOM = (52, 12, 8)
ERROR_TRACK = (128, 44, 32)
ERROR_TEXT = (255, 214, 204)


def _gradient(d, n, top, bottom):
    for y in range(0, n, 2):
        t = y / n
        d.rectangle([0, y, n, y + 1], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))


def _dashed_ring(d, box, color, width, dashes=16, fill_ratio=0.55):
    step = 360 / dashes
    for i in range(dashes):
        a = -90 + i * step
        d.arc(box, a, a + step * fill_ratio, fill=color, width=width)


def render_status_face(kind: str, label: str, glyph: str, caption: str) -> "Image.Image":
    """
    kind: "loading" (grey dashes), "waiting" (orange dashes) or "error"
    (whole key red, solid bright ring). Layout matches render_dual_ring:
    short label, one big glyph, one big caption.
    """
    n = RING_CANVAS
    img = Image.new("RGB", (n, n))
    d = ImageDraw.Draw(img)
    w_out, w_in = int(n * 0.075), int(n * 0.05)
    m_out = int(n * 0.045)
    m_in = m_out + w_out + int(n * 0.03)
    outer = [m_out, m_out, n - m_out, n - m_out]
    inner_box = [m_in, m_in, n - m_in, n - m_in]

    if kind == "error":
        _gradient(d, n, ERROR_BG_TOP, ERROR_BG_BOTTOM)
        d.arc(inner_box, 0, 360, fill=ERROR_TRACK, width=w_in)
        d.arc(outer, 0, 360, fill=ERROR_RED, width=w_out)
        label_color, glyph_color, caption_color = ERROR_TEXT, CLAUDE_CREAM, CLAUDE_CREAM
    else:
        _gradient(d, n, DUAL_BG_TOP, DUAL_BG_BOTTOM)
        d.arc(inner_box, 0, 360, fill=DUAL_TRACK, width=w_in)
        d.arc(outer, 0, 360, fill=DUAL_TRACK, width=w_out)
        accent = CLAUDE_ORANGE if kind == "waiting" else DUAL_MUTED
        _dashed_ring(d, outer, accent if kind == "waiting" else (104, 101, 94), w_out, dashes=12, fill_ratio=0.4)
        label_color, glyph_color, caption_color = accent, CLAUDE_CREAM, CLAUDE_LIGHT_GRAY

    inner = n - 2 * (m_in + w_in) - n * 0.06
    cx = n / 2
    if label:
        f = _fit_font(d, label, "NotoSans-Bold.ttf", int(n * 0.105), inner * 0.8)
        d.text((cx, n * 0.31), label, font=f, fill=label_color, anchor="mm")
    # Glyphs are drawn as shapes: font glyphs for "…" and "!" are too small
    # and thin to read at 96 px.
    if glyph == "…":
        r, gap, y = n * 0.036, n * 0.115, n * 0.485
        for i in (-1, 0, 1):
            x = cx + i * gap
            d.ellipse([x - r, y - r, x + r, y + r], fill=glyph_color)
    elif glyph == "!":
        bw = n * 0.062
        d.rounded_rectangle([cx - bw / 2, n * 0.385, cx + bw / 2, n * 0.525], radius=bw / 2, fill=glyph_color)
        r = bw * 0.58
        d.ellipse([cx - r, n * 0.568 - r, cx + r, n * 0.568 + r], fill=glyph_color)
    elif glyph:
        f = _fit_font(d, glyph, "NotoSans-Bold.ttf", int(n * 0.25), inner)
        d.text((cx, n * 0.50), glyph, font=f, fill=glyph_color, anchor="mm")
    if caption:
        f = _fit_font(d, caption, "NotoSans-Bold.ttf", int(n * 0.135), inner * 0.92)
        d.text((cx, n * 0.68), caption, font=f, fill=caption_color, anchor="mm")
    return img.resize((RING_OUTPUT, RING_OUTPUT), Image.LANCZOS).convert("RGBA")


def show_status_face(action, kind: str, label: str, glyph: str, caption: str) -> None:
    """Put a status face on the key and clear StreamController's own labels."""
    action.set_background_color(COLOR_NONE)
    action.set_media(image=render_status_face(kind, label, glyph, caption), size=1.0)
    for setter in (action.set_top_label, action.set_center_label, action.set_bottom_label):
        setter(text="")


def set_static_icon(action, size: float = 0.55, valign: float = -0.65) -> None:
    """Falls back to the plain plugin icon when there's no percentage to draw
    a ring for (no limit configured, error, no data)."""
    icon_path = os.path.join(action.plugin_base.PATH, "assets", "icon.png")
    if os.path.isfile(icon_path):
        action.set_media(media_path=icon_path, size=size, valign=valign)
