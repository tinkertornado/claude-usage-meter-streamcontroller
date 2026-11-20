"""
Written by Claude (Anthropic AI model) as part of the Claude Usage (Official) fork.
Common base for the session (5-hour) and weekly keys. Both read the official
utilization numbers from Anthropic's usage endpoint (see _shared.fetch_official_usage),
so the percentage and reset time match Claude Code's /usage screen exactly.
"""

import threading

import gi
from loguru import logger as log

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib

from src.backend.PluginManager.ActionBase import ActionBase

from . import _shared as shared


class UsageWindowAction(ActionBase):
    # Subclasses set these.
    WINDOW_KEY = ""          # key in the API response, e.g. "five_hour"
    TOP_LABEL_KEY = ""       # locale key for the top label
    EMPTY_LABEL_KEY = ""     # locale key shown when the window has no data
    LOG_NAME = "ClaudeUsage"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.has_configuration = True
        self._stop_event = threading.Event()
        self._worker_thread: threading.Thread | None = None

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def on_ready(self):
        self._show_loading()
        self._start_worker()

    def _show_loading(self):
        shared.show_status_face(self, "loading", self.tr("claude-status.label.loading"), "…", "")

    def _show_problem(self, error: str, kind) -> None:
        """Status face for a failed refresh. kind: "rate", "auth" or anything else."""
        if kind == "rate":
            # Nothing cached yet and the API asked us to slow down: it retries
            # on its own, so this is shown calmly rather than as an error.
            log.warning(f"[{self.LOG_NAME}] {error}")
            shared.show_status_face(self, "waiting", self.tr("claude-status.label.wait"), "…",
                                    self.tr("claude-usage.label.ratelimited"))
            return
        log.error(f"[{self.LOG_NAME}] {error}")
        if kind == "auth":
            shared.show_status_face(self, "error", self.tr("claude-status.label.login"), "!",
                                    self.tr("claude-usage.label.auth"))
        else:
            shared.show_status_face(self, "error", self.tr("claude-status.label.error"), "!",
                                    self.tr("claude-usage.label.error"))

    def on_remove(self):
        self._stop_event.set()

    def on_key_down(self):
        # Manual refresh; still lightly cached so mashing the key can't hammer the API.
        threading.Thread(
            target=self._refresh_once, kwargs={"max_age": 10}, daemon=True,
            name=f"{self.LOG_NAME}-manual-refresh",
        ).start()

    def tr(self, key: str) -> str:
        return self.plugin_base.lm.get(key)

    # ------------------------------------------------------------------ #
    # Settings
    # ------------------------------------------------------------------ #

    def _refresh_interval(self) -> int:
        settings = self.get_settings()
        return shared.parse_int(
            settings.get("refresh_seconds", shared.DEFAULT_REFRESH_SECONDS),
            shared.DEFAULT_REFRESH_SECONDS,
            minimum=shared.MIN_API_REFRESH_SECONDS,
        )

    def get_config_rows(self) -> list:
        refresh_row = Adw.EntryRow(title=self.tr("claude-usage.refresh.title"))
        refresh_row.set_text(str(self._refresh_interval()))
        refresh_row.connect("notify::text", self._on_refresh_changed)
        return [refresh_row]

    def _on_refresh_changed(self, entry, _):
        settings = self.get_settings()
        settings["refresh_seconds"] = shared.parse_int(
            entry.get_text(), shared.DEFAULT_REFRESH_SECONDS, minimum=shared.MIN_API_REFRESH_SECONDS
        )
        self.set_settings(settings)

    # ------------------------------------------------------------------ #
    # Background refresh
    # ------------------------------------------------------------------ #

    def _start_worker(self):
        if self._worker_thread and self._worker_thread.is_alive():
            return
        self._stop_event.clear()
        self._worker_thread = threading.Thread(
            target=self._worker_loop, daemon=True, name=f"{self.LOG_NAME}-{self.action_id}"
        )
        self._worker_thread.start()

    def _worker_loop(self):
        while not self._stop_event.is_set():
            self._refresh_once()
            self._stop_event.wait(self._refresh_interval())

    def _refresh_once(self, max_age: float = shared.USAGE_CACHE_SECONDS):
        window, error, auth = None, None, False
        try:
            window = shared.fetch_official_usage(max_age=max_age).get(self.WINDOW_KEY) or {}
        except shared.AuthExpired as e:
            error, auth = str(e), "auth"
        except shared.RateLimited as e:
            error, auth = str(e), "rate"
        except Exception as e:  # noqa: BLE001 - surface any failure on the key
            error = str(e)
        GLib.idle_add(self._render, window, error, auth)

    # ------------------------------------------------------------------ #
    # Rendering
    # ------------------------------------------------------------------ #

    def _render(self, window, error, auth):
        if error is not None:
            self._show_problem(error, auth)
            return False

        self.set_top_label(text=self.tr(self.TOP_LABEL_KEY), font_size=12, **shared.LABEL_OUTLINE)
        self.set_background_color(shared.COLOR_NONE)

        utilization = window.get("utilization")
        if utilization is None:
            self.set_media(image=shared.render_ring_image(0, shared.COLOR_OK), size=0.97)
            self.set_center_label(text="0%", font_size=20, **shared.LABEL_OUTLINE)
            self.set_bottom_label(text=self.tr(self.EMPTY_LABEL_KEY), font_size=10, **shared.LABEL_OUTLINE)
            return False

        percent = float(utilization)
        self.set_media(
            image=shared.render_ring_image(percent, shared.color_for_percent(percent)), size=0.97
        )

        remaining = shared.seconds_until(window.get("resets_at"))
        bottom = (
            self.tr("claude-usage.label.time-left").format(time=shared.humanize_seconds(remaining))
            if remaining is not None else ""
        )
        self.set_center_label(text=f"{round(percent)}%", font_size=20, **shared.LABEL_OUTLINE)
        self.set_bottom_label(text=bottom, font_size=11, **shared.LABEL_OUTLINE)
        return False
