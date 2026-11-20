"""
Claude Usage (Official) - StreamController plugin

Written by Claude (Anthropic's AI model, via Claude Code), not by the owner of
the repository it is published in. Fork of ENjxzlt's Claude Usage plugin
(https://github.com/ENjxzlt/Claude-Code-Usage-Streamcontroller, GPL-3.0).

Shows the 5-hour session and weekly limits using Anthropic's official usage
endpoint (the same numbers as Claude Code's /usage screen) instead of ccusage
estimates. Three actions: session key, weekly key, and a dual-ring key showing
both (press to switch views). See README.md.
"""

from src.backend.PluginManager.PluginBase import PluginBase
from src.backend.PluginManager.ActionHolder import ActionHolder
from src.backend.DeckManagement.InputIdentifier import Input
from src.backend.PluginManager.ActionInputSupport import ActionInputSupport

# StreamController imports every plugin's main.py as `plugins.<folder>.main`,
# so a relative import resolves within that package regardless of what the
# plugin's folder is named. An absolute `import actions...` after manually
# appending this directory to sys.path is fragile: it registers a top-level
# "actions" module/package in sys.modules that can collide with any other
# installed plugin that also ships an "actions" folder (e.g. the official OS
# plugin), silently breaking the import - and with it, the whole plugin.
from .actions.ClaudeUsage.ClaudeUsage import ClaudeUsage
from .actions.ClaudeWeeklyUsage.ClaudeWeeklyUsage import ClaudeWeeklyUsage
from .actions.ClaudeDualUsage.ClaudeDualUsage import ClaudeDualUsage


class ClaudeOfficialUsagePlugin(PluginBase):
    def __init__(self):
        super().__init__()

        self.lm = self.locale_manager
        self.lm.set_to_os_default()
        self.lm.set_fallback_language("en_US")

        self.claude_usage_holder = ActionHolder(
            plugin_base=self,
            action_base=ClaudeUsage,
            action_id_suffix="ClaudeUsage",
            action_name=self.lm.get("actions.claude-usage.name"),
            action_support={
                Input.Key: ActionInputSupport.SUPPORTED,
                Input.Dial: ActionInputSupport.UNTESTED,
                Input.Touchscreen: ActionInputSupport.UNTESTED,
            },
        )
        self.add_action_holder(self.claude_usage_holder)

        self.claude_weekly_usage_holder = ActionHolder(
            plugin_base=self,
            action_base=ClaudeWeeklyUsage,
            action_id_suffix="ClaudeWeeklyUsage",
            action_name=self.lm.get("actions.claude-weekly-usage.name"),
            action_support={
                Input.Key: ActionInputSupport.SUPPORTED,
                Input.Dial: ActionInputSupport.UNTESTED,
                Input.Touchscreen: ActionInputSupport.UNTESTED,
            },
        )
        self.add_action_holder(self.claude_weekly_usage_holder)

        self.claude_dual_usage_holder = ActionHolder(
            plugin_base=self,
            action_base=ClaudeDualUsage,
            action_id_suffix="ClaudeDualUsage",
            action_name=self.lm.get("actions.claude-dual-usage.name"),
            action_support={
                Input.Key: ActionInputSupport.SUPPORTED,
                Input.Dial: ActionInputSupport.UNTESTED,
                Input.Touchscreen: ActionInputSupport.UNTESTED,
            },
        )
        self.add_action_holder(self.claude_dual_usage_holder)

        self.register(
            plugin_name=self.lm.get("plugin.name"),
            github_repo="https://github.com/tinkertornado/claude-usage-official-streamcontroller",
            plugin_version="2.1.0",
            app_version="1.5.0-beta",
        )
