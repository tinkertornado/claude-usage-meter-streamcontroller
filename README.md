# Claude Usage (Official)

Local fork of [ENjxzlt/Claude-Code-Usage-Streamcontroller](https://github.com/ENjxzlt/Claude-Code-Usage-Streamcontroller) (GPL-3.0, see LICENSE).

Two StreamController actions showing your Claude **5-hour session** and **weekly** limit as a progress ring with time until reset. Numbers come from `https://api.anthropic.com/api/oauth/usage` (what Claude Code's `/usage` uses), authenticated with the token in `~/.claude/.credentials.json`. The token is never refreshed by this plugin; if the key shows "Run claude", start Claude Code once.

The only setting is the refresh interval (min. 30s). Both keys share one cached request. Press a key to refresh.

The usage endpoint is undocumented and may change.
