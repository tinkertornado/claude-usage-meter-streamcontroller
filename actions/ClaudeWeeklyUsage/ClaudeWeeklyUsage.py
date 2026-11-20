from .._usage_action import UsageWindowAction


class ClaudeWeeklyUsage(UsageWindowAction):
    """7-day (all models) limit, as reported by Anthropic (matches /usage).
    The reset time comes from the API, so no start-of-week setting is needed."""

    WINDOW_KEY = "seven_day"
    TOP_LABEL_KEY = "claude-weekly.label.top"
    EMPTY_LABEL_KEY = "claude-weekly.label.no-data"
    LOG_NAME = "ClaudeWeeklyUsage"
