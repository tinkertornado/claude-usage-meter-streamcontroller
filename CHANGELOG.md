# Changelog

## 2.2.1
- New store thumbnail and plugin icon in the dual-ring style, so the listing no longer looks like the upstream Claude Usage plugin.

## 2.2.0
- Renamed to **Claude Usage Meter** (plugin ID `io_github_tinkertornado_ClaudeUsageMeter`, repo `claude-usage-meter-streamcontroller`) for the StreamController store. Action names drop "(Official)". Not affiliated with or endorsed by Anthropic.
- Last-reading cache moved to `claude-usage-meter/last.json`.
- attribution.json filled in for the store (upstream credit, Noto Sans fonts).
- Existing keys must be re-pointed: replace `dev_local_ClaudeOfficialUsage::` with `io_github_tinkertornado_ClaudeUsageMeter::` in your page files, or re-add the actions.

## 2.1.0
- Loading, retrying and error screens redrawn in the ring style on all keys. Errors turn the whole key red so they stand out from high usage.
- Week view says "new week" instead of "idle" when nothing has been used yet.
- Dual-ring key: pressing it switches between the session and week view, each shown in large text, with the other ring dimmed.
- Backs off on HTTP 429 (60 s, doubling to 10 min) and keeps the last reading on disk (`~/.cache/claude-usage-meter/last.json`, usage percentages only).
- New action **Claude Usage, Both**: session and weekly limits on one key as concentric rings, laid out for 96 px Stream Deck Neo keys.
- Bundled Noto Sans (SIL OFL 1.1) so the key text renders the same everywhere.

## 2.0.0 (fork, written by Claude)
- Both keys now read Anthropic's official usage endpoint (same as `/usage`) instead of estimating from ccusage token counts.
- Reset times come from the API; removed the token-limit, ccusage command, start-of-week and cost settings.
- Shows "Run claude" when Claude Code's login has expired.

## 1.2.0

- New action: **Claude Weekly Usage** — same Claude-branded progress ring, but aggregated over the current week (`ccusage weekly`) instead of the active 5-hour block. Has its own token limit and a configurable "week starts on" day, since `ccusage` can't know which weekday your account's actual weekly reset falls on.
- Shared code (ring drawing, brand colors, the ccusage/flatpak-spawn subprocess plumbing) factored out into `actions/_shared.py` so it can't drift between the two actions.
- `humanize_seconds()` now shows days for multi-day durations (e.g. `3d 14h`) instead of triple-digit hours.

## 1.1.0

- Progress ring around the key, filling clockwise as you use up the current 5-hour block.
- Ring and label colors switched to Anthropic's own brand palette (cream, dark, orange and green accents) instead of generic traffic-light colors.
- Text labels get a subtle dark outline so they stay legible over the ring/icon artwork.
- Fixed a `flatpak-spawn` failure ("Portal call failed") on Flatpak installs by pinning the subprocess working directory to `$HOME` instead of inheriting StreamController's sandbox-internal cwd.
- ccusage errors are now logged via loguru (`log.error`) instead of `print()`, so they actually show up in `logs.log`.
- Fixed the plugin failing to load (`No module named 'actions.ClaudeUsage'`) by switching to a relative import, avoiding a top-level `actions` module name collision with other installed plugins (e.g. the official OS plugin).

## 1.0.0

- Initial release: shows the active 5-hour block's usage (percentage of a configurable token limit, or raw token count) and time remaining, refreshed on an interval and on key press.
