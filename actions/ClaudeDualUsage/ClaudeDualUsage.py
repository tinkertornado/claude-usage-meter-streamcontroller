"""
Dual-ring key: outer ring = 5-hour session, inner ring = weekly limit.
Written by Claude (Anthropic AI model) as part of the Claude Usage (Official) fork.
"""

from gi.repository import GLib

from .. import _shared as shared
from .._usage_action import UsageWindowAction


class ClaudeDualUsage(UsageWindowAction):
    TOP_LABEL_KEY = "claude-dual.label.top"
    EMPTY_LABEL_KEY = "claude-usage.label.no-block"
    LOG_NAME = "ClaudeDualUsage"

    def on_ready(self):
        # The key face carries its own text; StreamController's labels stay empty.
        for setter in (self.set_top_label, self.set_bottom_label):
            setter(text="")
        self.set_center_label(text=self.tr("claude-usage.label.loading"), font_size=20, **shared.LABEL_OUTLINE)
        shared.set_static_icon(self)
        self._start_worker()

    def _refresh_once(self, max_age: float = shared.USAGE_CACHE_SECONDS):
        data, error, auth = None, None, False
        try:
            data = shared.fetch_official_usage(max_age=max_age)
        except shared.AuthExpired as e:
            error, auth = str(e), True
        except Exception as e:  # noqa: BLE001 - surface any failure on the key
            error = str(e)
        GLib.idle_add(self._render_dual, data, error, auth)

    def _render_dual(self, data, error, auth):
        if error is not None:
            # Same error face as the single keys.
            self.set_top_label(text=self.tr(self.TOP_LABEL_KEY), font_size=12, **shared.LABEL_OUTLINE)
            return self._render({}, error, auth)

        session = data.get("five_hour") or {}
        week = data.get("seven_day") or {}
        session_pct = session.get("utilization")
        week_pct = week.get("utilization")

        remaining = shared.seconds_until(session.get("resets_at"))
        if session_pct is None:
            caption = self.tr("claude-dual.label.idle")
        elif remaining is not None:
            caption = shared.humanize_seconds(remaining)
        else:
            caption = ""

        self.set_background_color(shared.COLOR_NONE)
        self.set_media(image=shared.render_dual_ring(session_pct, caption, week_pct), size=1.0)
        for setter in (self.set_top_label, self.set_center_label, self.set_bottom_label):
            setter(text="")
        return False
