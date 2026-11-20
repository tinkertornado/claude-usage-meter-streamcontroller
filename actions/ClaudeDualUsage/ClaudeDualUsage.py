"""
Dual-ring key: outer ring = 5-hour session, inner ring = weekly limit.
Pressing the key toggles which limit the center shows (in large text); the
choice is saved per key. Data refreshes on the normal timer.

Written by Claude (Anthropic AI model) as part of the Claude Usage (Official) fork.
"""

import threading

from gi.repository import GLib

from .. import _shared as shared
from .._usage_action import UsageWindowAction

VIEWS = ("session", "week")


class ClaudeDualUsage(UsageWindowAction):
    TOP_LABEL_KEY = "claude-dual.label.top"
    EMPTY_LABEL_KEY = "claude-usage.label.no-block"
    LOG_NAME = "ClaudeDualUsage"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._last_data = None

    def on_ready(self):
        # The key face carries its own text; StreamController's labels stay empty.
        self.set_top_label(text="")
        self.set_bottom_label(text="")
        self.set_center_label(text=self.tr("claude-usage.label.loading"), font_size=20, **shared.LABEL_OUTLINE)
        shared.set_static_icon(self)
        self._start_worker()

    # ------------------------------------------------------------------ #
    # View toggle
    # ------------------------------------------------------------------ #

    def _view(self) -> str:
        view = self.get_settings().get("view", "session")
        return view if view in VIEWS else "session"

    def on_key_down(self):
        settings = self.get_settings()
        settings["view"] = "week" if self._view() == "session" else "session"
        self.set_settings(settings)
        if self._last_data is not None:
            self._render_dual(self._last_data, None, False)  # instant redraw from cache
        else:
            threading.Thread(target=self._refresh_once, daemon=True,
                             name=f"{self.LOG_NAME}-toggle-refresh").start()

    # ------------------------------------------------------------------ #
    # Refresh + render
    # ------------------------------------------------------------------ #

    def _refresh_once(self, max_age: float = shared.USAGE_CACHE_SECONDS):
        data, error, auth = None, None, False
        try:
            data = shared.fetch_official_usage(max_age=max_age)
        except shared.AuthExpired as e:
            error, auth = str(e), "auth"
        except shared.RateLimited as e:
            error, auth = str(e), "rate"
        except Exception as e:  # noqa: BLE001 - surface any failure on the key
            error = str(e)
        GLib.idle_add(self._render_dual, data, error, auth)

    def _render_dual(self, data, error, auth):
        if error is not None:
            self._last_data = None
            # Same error face as the single keys.
            self.set_top_label(text=self.tr(self.TOP_LABEL_KEY), font_size=12, **shared.LABEL_OUTLINE)
            return self._render({}, error, auth)

        self._last_data = data
        session = data.get("five_hour") or {}
        week = data.get("seven_day") or {}
        view = self._view()
        window = session if view == "session" else week

        remaining = shared.seconds_until(window.get("resets_at"))
        if window.get("utilization") is None:
            caption = self.tr("claude-dual.label.idle")
        elif remaining is not None:
            caption = shared.humanize_seconds(remaining)
        else:
            caption = ""
        label = self.tr("claude-dual.label.session" if view == "session" else "claude-dual.label.week")

        self.set_background_color(shared.COLOR_NONE)
        self.set_media(
            image=shared.render_dual_ring(
                session.get("utilization"), week.get("utilization"), view, label, caption
            ),
            size=1.0,
        )
        self.set_top_label(text="")
        self.set_center_label(text="")
        self.set_bottom_label(text="")
        return False
