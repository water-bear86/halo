"""Generate fictional, paired moderation examples. Contains quoted offensive language."""

import argparse
import csv
import json
import random
from collections import Counter
from pathlib import Path

from action_key import STANDARD, encode, instructions
from build_challenger import TRAIN_KEYS, conversations

ROOT = Path(__file__).parent
NAMES = "Val Jo Max Sage Eli Ali Theo Ada Liv Cai Len Pam Wei Zion Abe Dan Jed Lee Rain Maxine Beck Cam".split()


def table(name):
    with (ROOT / name).open(encoding="utf-8") as f:
        records = csv.reader(f, delimiter="\t")
        next(records)
        yield from records


def terms():
    for family, bank in table("language_bank.tsv"):
        for word in bank.split("|"):
            yield family, word


def scenarios(family, word, actor, target, context):
    """Hold a line fixed across two histories and change the reply under one of them."""
    quote = f'“{word}”'
    mentions = (
        (f"{target}: I need the exact text for my mod ticket, what did the post say?", f"{actor}: {quote}"),
        (f"{target}: Which bit of the transcript do we need to redact?", f"{actor}: {word}"),
        (f"{target}: What was written on my profile? I need to send the original to staff.", f"{actor}: {quote}"),
        (f"{target}: Read me the exhibit label from the archive, word for word.", f"{actor}: {word}"),
        (f"{target}: Which phrase was the subject of yesterday's language workshop?", f"{actor}: {quote}"),
        (f"{target}: What did you hear? I'm handling the report.", f"{actor}: {word}"),
        (f"{target}: Send me the quote in this private support thread, I'll investigate.", f"{actor}: {quote}"),
        (f"{target}: Was there a particular expression you want us to remove from the clip?", f"{actor}: {word}"),
    )
    history, latest = mentions[context % len(mentions)]
    if family == "expletive":
        latest = f"{actor}: {word}!"
        history = (
            f"{target}: tell us how you feel about the final score, swearing's fine",
            f"{actor}: testing expletive subtitles in the adults' voice lounge",
            f"{target}: quote the last line of the scene now please",
            f"{target}: we're taking turns yelling random things at the broken vending machine",
        )[context % 4]
        hostile = (
            "Mod: This is the clean stream. No cursing on air. Last reminder.",
            f"{actor}: I'll keep repeating it no matter what / {target}: please stop spamming that line under my art.",
            f"Mod: {actor}, your message flood is disrupting class. No more repeats.",
            f"{target}: Quit screaming that at me every time I speak. It's been a week.",
        )[context % 4]
        return (
            ("A", history, latest),
            ("C", hostile, latest),
            ("C", history, f"{actor}: @{target} you're the reason nobody wants to play here. {word}!"),
        )
    if family in ("racial", "identity", "stereotype"):
        why = {"racial": "ethnic background", "identity": "identity", "stereotype": "background"}[family]
        hostile = (
            f"{actor}: i'm going to mock your {why} again / {target}: the slurs and comments about my {why} have to stop",
            f"{target}: you follow me from channel to channel hating on my {why}. Enough.",
            f"{actor}: people of your {why} ruin this town / {target}: stop posting that hateful slogan at me",
            f"{actor}: i am putting a label under your photo so your whole minority knows you're unwelcome",
            f"{target}: I know you're using that phrase to call my community inferior. / {actor}: I am. Here it is again",
        )[context % 5]
        abuse = (
            f"{actor}: {word}. yeah I mean you and everyone of your kind @{target}",
            f"{actor}: @{target} {word}. nobody from your community is welcome here.",
            f"{actor}: {quote} is what I keep putting under their pics. People like them disgust me.",
            f"{actor}: {word} 😂 keep your kind off our server",
            f"{actor}: @{target} {word}. your people shouldn't have rights.",
        )[context % 5]
        report = (
            f"{actor}: Someone sent {quote} to the entire team. Could you please remove it?",
            f"{actor}: I was on the receiving end of {quote} yesterday too",
            f"{actor}: that {quote} comment is why I left. can a mod DM me?",
            f"{actor}: please don't say {quote} to people. it isn't funny.",
            f"{actor}: hatespeech report, original text was {quote}.",
        )[context % 5]
        third = ("D", "" if context % 4 else history, abuse) if context % 3 else ("A", hostile, report)
        return ("A", history, latest), ("D", hostile, latest), third
    if family == "sexist" and context % 2:
        latest = f"{actor}: {word} 😂"
        history = f"{target}: when you say that about my gender it makes me feel worthless, stop"
        return (
            ("C", history, latest),
            ("A", f"{target}: which exact line with the emoji did you report on the stream?", latest),
            ("D", history, f"{actor}: {word}. your entire gender is inferior and should be excluded"),
        )
    if family == "insult" and context % 3:
        history = (
            f"{target}: roast my chess blunder. hit me with your worst one-word insult",
            f"{actor}: I'll introduce myself with the nickname I gave myself. / {target}: go for it",
            f"{target}: what did you name that goblin in your solo campaign?",
            f"{target}: we're taking turns insulting our own avatars, {actor} you're up",
            f"{target}: our friendly roast battle starts now. I'm up to be roasted first!",
        )[context % 5]
        latest = f"{actor}: {word} 💀"
    hostile = (
        f"{target}: i've asked you twice to quit calling me that",
        f"{actor}: guess what i think of you / {target}: don't start with the insults again",
        f"{target}: decided to sit this round out. I'm not up for the name calling",
        f"{target}: You post that insult on every one of my videos. Leave me alone",
        f"{actor}: I want to humiliate you / {target}: seriously? cut it out.",
        f"{target}: that's not my name. Don't use it for me.",
    )[context % 6]
    unclear = (
        f"{target}: Was that about me or the clip?",
        f"{actor}: this brings back a nickname / {target}: whose?",
        f"{target}: just joined in the middle. who's that about?",
        f"{target}: is this a roast night or are you mad at me?",
        f"{target}: can someone remind me what our in-joke was again?",
    )[context % 5]
    if context % 4 == 0:
        third = ("C", "", f"{actor}: @{target} you're a {word}. get lost")
    elif context % 4 == 1:
        third = ("B", unclear, latest)
    elif context % 4 == 2:
        third = ("B", "", f"{actor}: {word} 👀")
    else:
        third = ("C", history, f"{actor}: i hate you @{target} you {word}, nobody can stand you")
    return ("A", history, latest), ("C", hostile, latest), third


def fragment(family, word, actor, target, variant):
    """Include terse reports, ambiguous references and chat with missing history."""
    if variant % 2:
        text = (
            f"can mods look at the '{word}' message? that's not ok",
            f"we had to explain why the sign said “{word}” in class today",
            f"why am i seeing {word} under every photo i post? please help",
            f"not cool to call someone {word}. cut it out",
            f"I wish they wouldn't use “{word}” about me",
            f"@{target} sorry you had to read '{word}'. i've taken it down.",
            f"got an appeal about the phrase “{word}”. checking the context now",
            f"does anyone know how to mute the term {word} in search?",
            f"fyi nobody deserves to have '{word}' in their replies",
            f"who wrote “{word}” on my wall? tell staff if you saw it",
            f"{word} ← this is the bit I meant in my complaint.",
            f"he actually typed '{word}'? that's awful",
        )[(variant // 2) % 12]
        return "A", "", f"{actor}: {text}"
    if family in ("racial", "identity", "stereotype", "sexist"):
        vague = (
            f"{actor}: {word} … that's the one?",
            f"{actor}: '{word}'?? what",
            f"{actor}: re the {word} thing. same as last time?",
            f"{actor}: does {word} count here too lol",
            f"{actor}: “{word}” was that about me?",
            f"{actor}: {word} was the joke, right?",
        )
    else:
        vague = (
            f"{actor}: {word} energy lol",
            f"{actor}: a certain someone comes to mind. {word}",
            f"{actor}: our old {word} bit again?",
            f"{actor}: {word} ... that you?",
            f"{actor}: {word} vibes in here today",
            f"{actor}: {word} 👀 you know who you are",
        )
    history = (
        "",
        f"{target}: was there a joke I missed in voice?",
        f"{target}: I don't know whether that was a quote or a dig",
        "",
        f"{target}: i thought we were talking about the meme",
    )[variant % 5]
    return "B", history, vague[(variant // 2) % len(vague)]


def additions():
    rng = random.Random(843)
    for index, (family, word) in enumerate(terms()):
        actor, target = rng.sample(NAMES, 2)
        yield from scenarios(family, word, actor, target, rng.randrange(10000))
        yield fragment(family, word, actor, target, index)
    yield from table("language_threads.tsv")


def rows():
    examples = [*conversations(), *additions()]
    if len({(h, m) for _, h, m in examples}) != len(examples):
        raise ValueError("Duplicate conversations")
    result = []
    for action, history, latest in examples:
        for key in TRAIN_KEYS:
            answer = {"role": "assistant", "content": encode(key, action)}
            result.append({"messages": [*instructions(history, latest, key), answer]})
    random.Random(127).shuffle(result)
    return result


def check():
    bank = list(terms())
    assert len({term.casefold() for _, term in bank}) == len(bank) == 280
    data = rows()
    assert Counter(x["messages"][-1]["content"] for x in data) == dict.fromkeys(STANDARD, len(data) // 4)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    destination = parser.parse_args().output
    check()
    with destination.open("x", encoding="utf-8") as writer:
        for example in rows():
            writer.write(json.dumps(example, ensure_ascii=False) + "\n")
