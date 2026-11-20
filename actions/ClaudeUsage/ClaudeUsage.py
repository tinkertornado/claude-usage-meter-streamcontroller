from .._usage_action import UsageWindowAction


class ClaudeUsage(UsageWindowAction):
    """5-hour session limit, as reported by Anthropic (matches /usage)."""

    WINDOW_KEY = "five_hour"
    TOP_LABEL_KEY = "claude-usage.label.top"
    EMPTY_LABEL_KEY = "claude-usage.label.no-block"
    LOG_NAME = "ClaudeUsage"
