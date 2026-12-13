"""Map each semantic action to the output letter specified for this prompt."""

import re

from task import ACTIONS, prompt

STANDARD = "".join(ACTIONS)


def validate_key(key):
    if len(key) != len(STANDARD) or set(key) != set(STANDARD):
        raise ValueError("Expected a bijection between decisions and action tokens")


def encode(key, action):
    validate_key(key)
    return key[STANDARD.index(action)]


def decode(key, letter):
    validate_key(key)
    return STANDARD[key.index(letter)]


def instructions(history, latest, key):
    validate_key(key)
    messages = prompt(history, latest)
    updated, count = re.subn(
        r"^[ABCD](?= = )", lambda match: encode(key, match.group()), messages[0]["content"], flags=re.MULTILINE
    )
    if count != 4:
        raise ValueError("Policy no longer matches the action key")
    messages[0]["content"] = updated
    return messages
