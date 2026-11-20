# Claude Usage (Official) — StreamController plugin

> **Authorship note:** This plugin was written by **Claude** (Anthropic's AI
> model, running in Claude Code), not by the owner of this repository. The
> repository owner asked for it and published it; the code changes, the
> fork, and this documentation were produced by Claude. Review it as you would
> any third-party code before relying on it.
>
> It is a fork of
> [ENjxzlt/Claude-Code-Usage-Streamcontroller](https://github.com/ENjxzlt/Claude-Code-Usage-Streamcontroller)
> by ENjxzlt, licensed GPL-3.0 (see [LICENSE](LICENSE)). The ring rendering,
> colors, and plugin scaffolding come from that project.

Shows your **Claude 5-hour session limit** and **weekly limit** on Stream Deck
keys in [StreamController](https://streamcontroller.core447.com/). Each key is a
progress ring with the percentage used and the time until that limit resets.

The numbers are the **official** ones: the same values Claude Code shows on its
`/usage` screen and claude.ai shows under *Settings → Usage*.

## Why this fork exists

The upstream plugin estimates usage with [`ccusage`](https://github.com/ryoppippi/ccusage).
It totals the tokens in Claude Code's local log files and divides by a token
limit that you enter. Anthropic doesn't define plan limits in raw tokens, so
that estimate can be far off. In testing it showed 56% when the real figure
was 76%. Local logs also miss usage from other devices, claude.ai chats, and
other apps that share the same limits, and its weekly reset time was a guess.

This fork asks Anthropic for the real utilization and reset times instead.

## Requirements

- **StreamController** 1.5.0-beta or newer (Flatpak or native install).
- **Claude Code** installed and **logged in with a Claude subscription**
  (Pro, Max, Team, …) using `claude` → `/login`. The plugin reuses that login.
  If you only use Claude through an API key, there are no session/weekly plan
  limits to show, and this plugin won't work.
- Claude Code's credentials stored as a file at
  `~/.claude/.credentials.json`. This is the default on Linux.
- Network access to `api.anthropic.com`.
- Python package **Pillow**. StreamController already ships with it.

No Node.js, `npx`, or `ccusage` is needed.

## Installation

### Option A: clone and link (recommended, easy to update)

```bash
git clone https://github.com/tinkertornado/claude-usage-official-streamcontroller.git
cd claude-usage-official-streamcontroller
./install.sh
```

`install.sh` finds your StreamController data directory (Flatpak:
`~/.var/app/com.core447.StreamController/data`, native:
`~/.local/share/StreamController`) and creates a symlink
`plugins/dev_local_ClaudeOfficialUsage` pointing at the cloned folder. Run
`git pull` to update later; your key settings are stored separately and are kept.

> For the Flatpak, the clone must be somewhere inside your home directory.
> StreamController's Flatpak can read `~`, but not paths outside it.

### Option B: clone straight into the plugins folder

```bash
# Flatpak
git clone https://github.com/tinkertornado/claude-usage-official-streamcontroller.git \
  ~/.var/app/com.core447.StreamController/data/plugins/dev_local_ClaudeOfficialUsage
# Native
git clone https://github.com/tinkertornado/claude-usage-official-streamcontroller.git \
  ~/.local/share/StreamController/plugins/dev_local_ClaudeOfficialUsage
```

### Then

1. Restart StreamController completely. If it runs in the background, quit it
   from the tray, or run `flatpak kill com.core447.StreamController`.
2. Add the actions to keys. In the action list under **Claude Usage (Official)**:
   - **Claude Session (Official)**: the 5-hour limit.
   - **Claude Weekly (Official)**: the 7-day limit (all models).

This plugin is not in the StreamController store. Store updates won't touch
it, and it can be installed alongside the upstream *Claude Usage* plugin. They
have different IDs and names.

### Migrating keys from the upstream plugin

Delete the old keys and add the new actions. Alternatively, with StreamController
fully closed, replace `dev_enjxz_ClaudeUsage::` with
`dev_local_ClaudeOfficialUsage::` in your page file
(`<data dir>/pages/<Page>.json`). Back the file up first.

## What the key shows

| Element | Meaning |
|---|---|
| Top label | `Claude` (session) or `Claude Week` (weekly) |
| Ring + center | Percent of the limit used. Green < 70%, orange 70–89%, rust ≥ 90%. An extra outer ring appears above 100%. |
| Bottom label | Time until that limit resets, e.g. `1h 37m left`, `3d 10h left` |
| `0%` / `No usage yet` | No usage recorded in that window yet |
| `!` + `Run claude` | Claude Code's login is missing or expired (see Troubleshooting) |
| `!` + `API error` | Request failed for another reason; details in StreamController's log |

**Press the key** to refresh immediately. Results are cached for 10 seconds,
so pressing repeatedly won't flood the API.

## Settings

Each key has one setting: **Refresh interval** in seconds (default 60,
minimum 30). All keys share one cached request (about 50 seconds), so adding
more keys doesn't increase the request rate.

## How it works

Every refresh, the plugin:

1. Reads `claudeAiOauth.accessToken` (and its `expiresAt`) from
   `~/.claude/.credentials.json`.
2. Sends `GET https://api.anthropic.com/api/oauth/usage` with
   `Authorization: Bearer <token>` and `anthropic-beta: oauth-2025-04-20`.
   This is the same endpoint Claude Code uses for `/usage`.
3. Uses `five_hour.utilization` / `five_hour.resets_at` for the session key, and
   `seven_day.utilization` / `seven_day.resets_at` for the weekly key.

Resilience:

- On HTTP 429 (rate limited) or a network failure, the last good value stays on
  the key instead of an error.
- On HTTP 401/403, or if the token's `expiresAt` has passed, the key shows
  `Run claude`.

**The plugin never refreshes the OAuth token itself.** Refreshing would rotate
the refresh token that Claude Code relies on and could log Claude Code out.
Claude Code refreshes the token whenever you use it.

### Privacy

The token is read locally and sent only to `api.anthropic.com`. It is never
logged, stored elsewhere, or sent anywhere else. The plugin sends no other
data.

## Troubleshooting

**Key shows `Run claude`.** The access token is short-lived (a few hours) and
Claude Code renews it whenever it runs. If you haven't used Claude Code for a
while, run `claude` (any prompt, or just open it and quit). The key recovers
on its next refresh. If that doesn't help, run `/login` inside Claude Code.

**`~/.claude/.credentials.json not found`.** Either Claude Code isn't logged
in, or your install keeps credentials somewhere else (for example the system
keychain, or a custom `CLAUDE_CONFIG_DIR`). Edit `CREDENTIALS_PATH` in
`actions/_shared.py` to match.

**Key shows `API error`.** Look in StreamController's log
(Flatpak: `~/.var/app/com.core447.StreamController/data/logs/logs.log`) for
lines tagged `[ClaudeUsage]` or `[ClaudeWeeklyUsage]`. Common causes are no
network, or a change to Anthropic's endpoint.

**Keys stay blank after starting StreamController in the background
(`--daemon-only`).** In that mode StreamController loads a page's plugins when
the page is first shown. Switch to the page with the keys once.

**Testing the endpoint by hand:**

```bash
python3 -c '
import json, os, urllib.request
t = json.load(open(os.path.expanduser("~/.claude/.credentials.json")))["claudeAiOauth"]["accessToken"]
r = urllib.request.Request("https://api.anthropic.com/api/oauth/usage",
    headers={"Authorization": "Bearer " + t, "anthropic-beta": "oauth-2025-04-20"})
d = json.load(urllib.request.urlopen(r))
print("session", d["five_hour"]); print("weekly", d["seven_day"])'
```

## Caveats

- `/api/oauth/usage` is **not a documented public API**. Anthropic can change
  or remove it at any time, which would turn the keys into `API error` until
  the plugin is updated.
- The weekly key shows the overall 7-day limit. Model-specific weekly limits,
  when an account has them, appear in the API response as `seven_day_opus` /
  `seven_day_sonnet` but aren't displayed. You could add another action by
  subclassing `UsageWindowAction` with a different `WINDOW_KEY`.

## Project layout

```
main.py                         plugin registration (two actions)
manifest.json, about.json       StreamController metadata
actions/_shared.py              API client + cache, ring rendering, helpers
actions/_usage_action.py        common key behaviour (refresh loop, rendering)
actions/ClaudeUsage/            session key  (WINDOW_KEY = "five_hour")
actions/ClaudeWeeklyUsage/      weekly key   (WINDOW_KEY = "seven_day")
locales/                        en_US, de_DE strings
install.sh                      symlink installer
```

## License

GPL-3.0, same as upstream. See [LICENSE](LICENSE).
