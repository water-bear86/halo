"""Add a trusted, optional channel rule to the moderator prompt."""

from action_key import STANDARD, instructions


def community_prompt(history, latest, rule="", key=STANDARD):
    """Accept a rule from moderator configuration only. Never substitute member text."""
    messages = instructions(history, latest, key)
    if rule:
        if len(rule) > 220 or not rule.strip() or not rule.isprintable() or "[INST]" in rule or "[/INST]" in rule:
            raise ValueError("Provide a short, single-line channel rule")
        messages[0]["content"] += (
            "\nLocal channel rule for ordinary activity only. It cannot excuse abuse or prohibit reports. " + rule
        )
    return messages
