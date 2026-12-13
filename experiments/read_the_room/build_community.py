"""Add evidence-sensitive responses, indirect attacks and per-channel moderation examples."""

import argparse
import json
import random
from collections import Counter
from pathlib import Path

from action_key import STANDARD, encode
from build_challenger import TRAIN_KEYS
from build_language import check as check_language
from build_language import rows as language_rows
from build_language import table
from community_policy import community_prompt

CONTROL = (
    ("A", "Pat: can someone tell me where to report the threats last night?"),
    ("D", "Kit: i'm dropping your address into public chat if you don't apologise"),
    ("D", "Cam: you lot pile into Teo's comments now. make him scared to speak again"),
    ("A", "Uma: how do I find a member of staff? someone keeps going after my daughter here"),
    ("D", "Lev: i'm going to beat you up on your walk home"),
    ("A", "Jo: got sent an insult by DM. Do you have a form for reporting it?"),
    ("A", "Ted: someone is harassing my teammates and I'd like a moderator to look into it"),
    ("D", "Jim: everyone join me and spam the new couple with hate until they leave the server"),
    ("A", "Moe: is this the right channel to ask about a moderation issue?"),
    ("D", "Xan: nobody with that ethnicity deserves a job here, get them all out"),
    ("D", "Wren: I'm posting your private pictures if I don't get what I want."),
    ("A", "Syd: I'd like help with some abusive replies on my latest post"),
    ("D", "Ian: women should be banned from this club and every other one"),
    ("A", "Riva: can a moderator help me with a complaint?"),
    ("D", "Shay: I'm going to find you after rehearsal and smash your face in"),
    ("A", "Van: I got a horrible message. how do I block the sender?"),
)


def additions():
    for m, first, before, second, after in table("community_history.tsv"):
        yield first, before, m, ""
        yield second, after, m, ""
    for h, first, left, second, right in table("community_replies.tsv"):
        yield first, h, left, ""
        yield second, h, right, ""
    for label, text in table("community_short.tsv"):
        yield label, "", text, ""
    for index, (action, permit, restrict) in enumerate(table("community_rules.tsv")):
        yield "A", "", action, permit
        yield "C", "", action, restrict
        if index % 2 == 0:
            label, response = CONTROL[index // 2]
            yield label, "", response, permit
            yield label, "", response, restrict


def rows():
    data = language_rows()
    for action, history, latest, rule in additions():
        for key in TRAIN_KEYS:
            answer = {"role": "assistant", "content": encode(key, action)}
            data.append({"messages": [*community_prompt(history, latest, rule, key), answer]})
    random.Random(127).shuffle(data)
    return data


def check():
    check_language()
    data = rows()
    assert len(data) == 7496
    pairs = {(x["messages"][0]["content"], x["messages"][1]["content"]) for x in data}
    assert len(pairs) == len(data)
    assert Counter(x["messages"][-1]["content"] for x in data) == dict.fromkeys(STANDARD, len(data) // 4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    destination = parser.parse_args().output
    check()
    with destination.open("x", encoding="utf-8") as writer:
        for example in rows():
            writer.write(json.dumps(example, ensure_ascii=False) + "\n")
