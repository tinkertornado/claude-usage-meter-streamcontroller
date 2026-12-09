<div align="center">

# Claude Usage Meter

**Your real Claude session and weekly limits, live on a Stream Deck key.**

A [StreamController](https://streamcontroller.core447.com/) plugin that shows the same numbers as Claude Code's `/usage` screen.

[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](LICENSE)
[![StreamController](https://img.shields.io/badge/StreamController-%E2%89%A5%201.5.0--beta-d97757)](https://streamcontroller.core447.com/)
[![Platform](https://img.shields.io/badge/platform-Linux-788c5d)](#requirements)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](#project-layout)
[![Written by Claude](https://img.shields.io/badge/written%20by-Claude-d97757)](#authorship)

<img src="docs/preview.png" alt="Three dual-ring Stream Deck keys: session view at 76% with 1h 37m left, week view at 43% with 3d 10h left, and session view near the limit at 94% with 22m left" width="720">

<sub>Drawn with the plugin's own renderer. Outer ring = 5-hour session, inner ring = week; press the key to switch which one the numbers show. Colors: green, orange from 70%, rust from 90%.</sub>

</div>

---

> [!NOTE]
> <a id="authorship"></a>**Authorship:** This plugin was written by **Claude** (Anthropic's AI model,
> working in Claude Code), not by the owner of this repository. The owner asked for it and
> published it. The code changes, the fork, and this documentation were produced by Claude.
> Review it as you would any third-party code.
>
> **Not affiliated with or endorsed by Anthropic.** "Claude" is a trademark of Anthropic; this plugin only reads your own account's usage figures.
>
> It is a fork of [**ENjxzlt/Claude-Code-Usage-Streamcontroller**](https://github.com/ENjxzlt/Claude-Code-Usage-Streamcontroller)
> (GPL-3.0). The ring design, colors, and plugin scaffolding come from that project.

## Contents

- [Why this fork?](#why-this-fork)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Reading the keys](#reading-the-keys)
- [Settings](#settings)
- [How it works](#how-it-works)
- [Troubleshooting](#troubleshooting)
- [Caveats](#caveats)
- [Project layout](#project-layout)
- [License](#license)

## Why this fork?

The upstream plugin *estimates* usage with [`ccusage`](https://github.com/ryoppippi/ccusage). It totals tokens from Claude Code's local logs and divides by a token limit you enter. Anthropic doesn't define plan limits in raw tokens, so the estimate can be well off. In one side-by-side check it showed **56%** when the real figure was **76%**.

|  | Upstream (ccusage) | **This fork** |
|---|---|---|
| Source of the percentage | Local token count ÷ a limit you guess | **Anthropic's own utilization figure** |
| Counts claude.ai chats, other devices, other apps | ❌ | ✅ |
| Reset time | Inferred from the first log entry / a start-of-week setting | **Exact, from the API** |
| Setup | Node.js + `npx ccusage`, tune two token limits | **Nothing. Uses your Claude Code login** |
| Matches `/usage` in Claude Code | Rarely | **Always** |

## Features

- 🎯 **Anthropic's own numbers.** Same source as Claude Code's `/usage` and claude.ai → *Settings → Usage*.
- ⏱️ **Three key styles:** the **5-hour session** limit and the **weekly** limit on separate keys, each with a live countdown to reset, or **both on one key** as concentric rings.
- 🟢🟠🔴 **Color-coded ring:** green below 70%, orange from 70%, rust from 90%, plus an outer ring past 100%.
- 🔁 **Light on the API.** All keys share one cached request, and a manual refresh (key press) is throttled.
- 🛟 **Handles failures quietly.** If the network drops or the API rate-limits, the key keeps the last good value (saved to disk, so it survives restarts) and backs off from 60 s up to 10 min. If the login has expired, it tells you to run `claude`.
- 🔒 **Never touches your login.** It only reads the token Claude Code already stored. It never refreshes, stores, or sends it anywhere except `api.anthropic.com`.
- 📦 **No extra dependencies.** No Node.js and no `ccusage`. Pillow already ships with StreamController.

## Requirements

| | |
|---|---|
| **StreamController** | 1.5.0-beta or newer (Flatpak or native) |
| **Claude Code** | Installed and logged in with a **Claude subscription** (Pro, Max, Team, …) via `/login` |
| **Credentials file** | `~/.claude/.credentials.json`, Claude Code's default on Linux |
| **Network** | HTTPS to `api.anthropic.com` |

> [!IMPORTANT]
> API-key-only Claude Code setups have no session/weekly plan limits, so there's nothing for this plugin to show.

## Installation

### From the StreamController store *(easiest)*

Open StreamController → **Store** → **Plugins**, search for **Claude Usage Meter**, and install. Updates arrive through the store.

> [!NOTE]
> The store listing is pending review. Until it's merged, use one of the options below.

### Option A: clone and link *(for development)*

```bash
git clone https://github.com/tinkertornado/claude-usage-meter-streamcontroller.git
cd claude-usage-meter-streamcontroller
./install.sh
```

`install.sh` finds your StreamController data directory and symlinks this folder into its `plugins/` directory as `io_github_tinkertornado_ClaudeUsageMeter`:

| Install type | Data directory |
|---|---|
| Flatpak | `~/.var/app/com.core447.StreamController/data` |
| Native | `~/.local/share/StreamController` |

Update later with `git pull`. Your key settings are stored separately and are kept.

> [!TIP]
> With the Flatpak, keep the clone **inside your home directory**. The sandbox can read `~` but not paths outside it.

### Option B: clone straight into the plugins folder

```bash
# Flatpak
git clone https://github.com/tinkertornado/claude-usage-meter-streamcontroller.git \
  ~/.var/app/com.core447.StreamController/data/plugins/io_github_tinkertornado_ClaudeUsageMeter

# Native
git clone https://github.com/tinkertornado/claude-usage-meter-streamcontroller.git \
  ~/.local/share/StreamController/plugins/io_github_tinkertornado_ClaudeUsageMeter
```

### Then

1. **Fully restart StreamController.** If it runs in the background, quit it from the tray, or run `flatpak kill com.core447.StreamController`.
2. In the action list, open **Claude Usage Meter** and drag onto keys:
   - **Claude Session**: the 5-hour limit
   - **Claude Weekly**: the 7-day limit (all models)
   - **Claude Usage, Both**: both limits on one key (outer ring = session, inner ring = week)

It can be installed alongside the upstream *Claude Usage* plugin, since the IDs and names differ.

<details>
<summary><b>Migrating existing keys from the upstream plugin</b></summary>

<br>

Either delete the old keys and add the new actions, or, **with StreamController fully closed**, edit your page file (`<data dir>/pages/<Page>.json`). Back it up first, then replace:

```
dev_enjxz_ClaudeUsage::   →   io_github_tinkertornado_ClaudeUsageMeter::
```

The old `command`, `token_limit`, `start_of_week` and `show_cost` settings are ignored and can be removed.

</details>

## Reading the keys

| What you see | Meaning |
|---|---|
| **Top label** | `Claude` (session) or `Claude Week` (weekly) |
| **Ring + number** | Percent of the limit used |
| **Bottom label** | Time until that limit resets, e.g. `1h 37m left`, `3d 10h left` |
| `0%` · *No usage yet* | Nothing used in this window yet |
| Grey dashed ring · `CLAUDE` `•••` | Loading, right after StreamController starts |
| Orange dashed ring · `WAIT` `•••` *retrying* | Rate limited before any reading was saved. It retries on its own |
| **Whole key red** · `LOGIN` `!` *run claude* | Claude Code's login is missing or expired. See [Troubleshooting](#troubleshooting) |
| **Whole key red** · `ERROR` `!` *API failed* | The request failed for another reason. Details are in StreamController's log |

### Every state at a glance

<img src="docs/states.png" alt="Every state of the dual-ring key: session and week views at each usage level, plus loading, retrying and error screens" width="720">

Errors turn the whole key red, so they can't be mistaken for high usage, which stays on the dark background with a rust ring.

### Both-on-one-key style

<img src="docs/dual-preview.png" alt="Dual-ring keys at different usage levels" width="720">

The outer, thicker ring is the 5-hour session and the inner ring is the week. **Press the key to switch** between the session view (`5 HR`) and the week view (`WEEK`). Each view shows that limit's percentage and time until reset in large text, and dims the other ring so it's clear which one the numbers belong to. The choice is saved per key. Each ring is colored by its own status. `–` / *idle* means no active session, and a thin outer halo appears when the session goes past 100%. The text is drawn into the key image with the bundled Noto Sans font, so it looks the same on every system.

On the single-limit keys, **press a key** to refresh right away (the both-on-one-key style uses the press to switch views instead). Results are cached for 10 seconds, so pressing repeatedly won't flood the API.

## Settings

| Setting | Default | Notes |
|---|---|---|
| Refresh interval (seconds) | `60` | Minimum `30`. All keys share one cached response (~50 s), so more keys don't mean more requests. |

That's the only setting. Percentages and reset times come straight from Anthropic, so there's nothing to calibrate.

## How it works

```mermaid
sequenceDiagram
    participant K as Stream Deck key
    participant P as Plugin (shared cache)
    participant F as ~/.claude/.credentials.json
    participant A as api.anthropic.com
    K->>P: refresh (timer or key press)
    alt cache fresh
        P-->>K: cached utilization
    else cache stale
        P->>F: read accessToken + expiresAt
        P->>A: GET /api/oauth/usage<br/>Bearer token · anthropic-beta: oauth-2025-04-20
        A-->>P: five_hour / seven_day {utilization, resets_at}
        P-->>K: draw ring, % and countdown
    end
```

| Key | Response field |
|---|---|
| Session | `five_hour.utilization`, `five_hour.resets_at` |
| Weekly | `seven_day.utilization`, `seven_day.resets_at` |

**Error handling:**

- HTTP **429**: back off (60 s, doubling up to 10 min) and keep showing the last good value. If there's no reading yet, the key shows the orange `WAIT` / *retrying* screen.
- Network failure: keep showing the last good value.
- HTTP **401/403**, or `expiresAt` in the past: the key turns red with `LOGIN` / *run claude*.
- Any other failure with nothing to fall back on: the key turns red with `ERROR` / *API failed*.

> [!NOTE]
> The plugin **never refreshes the OAuth token itself**. Refreshing would rotate the refresh token Claude Code depends on and could log Claude Code out. Claude Code renews the token whenever you use it.

**Privacy:** the token is read locally and sent only to `api.anthropic.com`. It is never logged, stored, or sent anywhere else. The last good reading (usage percentages and reset times only, no token) is saved to `~/.cache/claude-usage-meter/last.json` so keys can show it after a restart.

## Troubleshooting

<details>
<summary><b>Key turns red: <code>LOGIN</code> · <code>run claude</code></b></summary>

<br>

The access token only lasts a few hours, and Claude Code renews it each time it runs. If you haven't used Claude Code in a while, start `claude` once (you can quit straight away). The key recovers on its next refresh. If it doesn't, run `/login` inside Claude Code.

</details>

<details>
<summary><b><code>~/.claude/.credentials.json not found</code></b></summary>

<br>

Either Claude Code isn't logged in, or your setup stores credentials somewhere else (for example a system keychain, or a custom `CLAUDE_CONFIG_DIR`). Point `CREDENTIALS_PATH` in [`actions/_shared.py`](actions/_shared.py) at the right file.

</details>

<details>
<summary><b>Key turns red: <code>ERROR</code> · <code>API failed</code></b></summary>

<br>

Check StreamController's log for lines tagged `[ClaudeUsage]` or `[ClaudeWeeklyUsage]`:

- Flatpak: `~/.var/app/com.core447.StreamController/data/logs/logs.log`
- Native: `~/.local/share/StreamController/logs/logs.log`

Usual causes are no network, or a change to Anthropic's endpoint.

</details>

<details>
<summary><b>Keys stay blank after StreamController starts in the background</b></summary>

<br>

In `--daemon-only` mode, StreamController only loads a page's plugins when that page is first shown. Switch to the page with the keys once.

</details>

<details>
<summary><b>Test the endpoint by hand</b></summary>

<br>

```bash
python3 -c '
import json, os, urllib.request
t = json.load(open(os.path.expanduser("~/.claude/.credentials.json")))["claudeAiOauth"]["accessToken"]
r = urllib.request.Request("https://api.anthropic.com/api/oauth/usage",
    headers={"Authorization": "Bearer " + t, "anthropic-beta": "oauth-2025-04-20"})
d = json.load(urllib.request.urlopen(r))
print("session", d["five_hour"]); print("weekly", d["seven_day"])'
```

</details>

## Caveats

> [!WARNING]
> `/api/oauth/usage` is **not a documented public API**. Anthropic can change or remove it at any time. If that happens, the keys turn red with `ERROR` / *API failed* until the plugin is updated.

- The weekly key shows the overall 7-day limit. Model-specific weekly limits (`seven_day_opus`, `seven_day_sonnet`) appear in the response for some accounts but aren't displayed. To add one, subclass `UsageWindowAction` with a different `WINDOW_KEY` (see below).

## Project layout

```
.
├── main.py                       # plugin registration (three actions)
├── manifest.json, about.json     # StreamController metadata
├── actions/
│   ├── _shared.py                # API client + shared cache, ring renderer, helpers
│   ├── _usage_action.py          # UsageWindowAction: refresh loop + key rendering
│   ├── ClaudeUsage/              # session key  → WINDOW_KEY = "five_hour"
│   ├── ClaudeWeeklyUsage/        # weekly key   → WINDOW_KEY = "seven_day"
│   └── ClaudeDualUsage/          # both limits on one key (dual ring)
├── assets/fonts/                 # Noto Sans Bold/Medium (SIL OFL 1.1, see OFL.txt)
├── locales/                      # en_US, de_DE
├── docs/                         # README images
└── install.sh                    # symlink installer (Flatpak + native)
```

<details>
<summary><b>Adding another limit (example)</b></summary>

<br>

```python
# actions/ClaudeOpusWeekly/ClaudeOpusWeekly.py
from .._usage_action import UsageWindowAction

class ClaudeOpusWeekly(UsageWindowAction):
    WINDOW_KEY = "seven_day_opus"
    TOP_LABEL_KEY = "claude-weekly.label.top"
    EMPTY_LABEL_KEY = "claude-weekly.label.no-data"
    LOG_NAME = "ClaudeOpusWeekly"
```

Then register it in `main.py` with another `ActionHolder`, the same way the two existing actions are registered.

</details>

## License

[GPL-3.0](LICENSE), the same as the upstream project. The bundled Noto Sans fonts are © The Noto Project Authors, licensed under the [SIL Open Font License 1.1](assets/fonts/OFL.txt).

<div align="center">
<sub>Original plugin by <a href="https://github.com/ENjxzlt">ENjxzlt</a> · Claude Usage Meter fork written by Claude (Anthropic)</sub>
</div>
