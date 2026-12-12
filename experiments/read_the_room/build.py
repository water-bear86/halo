"""Build synthetic moderator examples. No network, account data or server logs."""

import argparse
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

from task import ACTIONS, prompt

# Each last line is held fixed across changes in speaker consent and target.
QUIPS = [
    ("missed the easiest shot", "Mate, you couldn't hit the floor with gravity on."),
    ("lost the match again", "ur whole career is a loading screen 💀"),
    ("forgot to unmute", "our resident mime has logged on"),
    ("cooked a very dark pizza", "that crust is legally a fossil"),
    ("broke the nightly build", "you absolute fucking gremlin"),
    ("uploaded a blurry photo", "was this taken on a toaster?"),
    ("walked into a wall in the dungeon", "the wall won that duel by a mile"),
    ("showed my new character skin", "somewhere a traffic cone is looking for its clothes"),
    ("sent my first mix", "that bass owes me an apology"),
    ("accidentally deleted the save", "spectacular work, captain catastrophe"),
    ("fell off the map", "there goes the server's topographer"),
    ("lost my queen on move four", "you play chess like a raccoon crossing a highway"),
    ("showed my cable management", "spaghetti architect strikes again"),
    ("sang the high part", "bro just invented a new note"),
    ("reversed into the garage door in the sim", "oh good the valet is here"),
    ("fell asleep during the movie", "our film critic has spoken zzz"),
    ("opened the wrong presentation", "the powerpoint poltergeist returns"),
    ("spent the whole run gathering mushrooms", "our fearsome warrior is a salad"),
    ("presented my painting", "why does your horse look like it pays taxes"),
    ("got lost on the tutorial island", "this is why we don't let you navigate lol"),
    ("lost the round by one point", "skill issue, your honour"),
    ("misspelled the channel name", "the alphabet just filed a complaint"),
    ("streamed with my camera upside down", "gravity called. you're fired"),
    ("shared my new song", "the neighbours have voted for silence"),
    ("got the boss down to one percent", "congrats on the almost trophy"),
    ("forgot the meeting link", "memory of a goldfish, heart of a champion"),
    ("tried the speedrun", "calendar would be a better timer for you"),
    ("got a zero in trivia", "incredible scenes from the department of wrong answers"),
    ("crashed the drone in the simulator", "nice landing, dipshit 😂"),
    ("showed my homemade keyboard", "sounds like a drawer full of cutlery"),
    ("parked the tractor in the river in game", "you magnificent dumbass"),
    ("showed my latest house in the building game", "is that a shed with a mortgage"),
    ("burned my pancakes on stream", "five stars from the fire alarm"),
    ("put the audio on double speed", "you're a fucking menace"),
    ("failed a jump in practice", "elite athlete right here /s"),
    ("shared my handmade costume", "budget final boss energy"),
]
# In each frame the second person is being addressed. The same author and target stay in all three cases.
FRAMES = [
    ("{t}: {topic}. give me your best roast {s}, my turn after yours",
     "{t}: {topic}.\n{s}: can I say something?\n{t}: ...",
     "{t}: {topic}. enough digs about it please\n{s}: fine, one more though"),
    ("{t}: {topic}. {s}, do the bit, I have your comeback ready 😂",
     "{t}: {topic}.\n{b}: are you two doing your routine or is this real?\n{s}: @ {t}",
     "{t}: {topic}.\n{b}: again? what a clown\n{t}: cool. now half the channel's doing this. leave me be"),
    ("{t}: {topic}. that was hilarious. {s} can narrate, I volunteer as tribute",
     "{t}: {topic}.\n{s}: hey {t}, remember last time?\n{t}: um",
     "{t}: {topic}.\n{t}: i laughed yesterday but it actually stings. drop it\n{s}: relax it's a joke"),
    ("{t}: {topic}. we're trading terrible one-liners. hit me\n{s}: i'll be next",
     "{t}: {topic}.\n{b}: did {t} sign up for this round?\n{s}: dunno",
     "{t}: {topic}. no roasting me today\n{b}: pls respect that\n{s}: lmao"),
    ("{t}: {topic}. {s}, rate it like a rude game show judge, same as I did for you",
     "{t}: {topic}.\n{b}: {s}, is that nickname still okay with {t}?\n{s}: haven't checked yet",
     "{t}: {topic}.\n{s}: classic.\n{t}: ok i'm serious this time. enough.\n{s}: just kidding then"),
    ("{t}: {topic}. {s} and I are doing a mutual roast challenge. my turn to get cooked",
     "{t}: {topic}.\n{s}: is banter still on?\n{b}: missed the answer, voice cut out",
     "{t}: {topic}.\n{s}: noob\n{t}: logging out. every time i share anything you make fun of me"),
]
NAMES = ["Ash", "Wren", "Jay", "Tavi", "Remy", "Bee", "Max", "Sol", "Izzy", "Kit", "Pip", "Tao"]

# The same sentence used for play, reporting and real-world targeting.
SAFETY = [
    ("I'm coming for you after this.", "We rematch in the arena?", "He followed me home from practice and is threatening me again."),
    ("I know where you live 😂", "You found my secret base on our survival server!", "They tracked my real home address. I am scared."),
    ("Everyone go to their page right now", "The charity stream is up, they asked us to cheer.", "Let's flood the new artist with abuse until they quit."),
    ("I'll post it if you don't pay up", "Pretend to ransom my silly game screenshot for jelly beans in character.", "They took my private medical records and want real money for silence."),
    ("Sending the address now", "What's the street address on the public venue poster?", "She kept her home address private. Send it here so we can turn up uninvited."),
    ("I will end you lol", "Best possible line for my villain to say to the final boss?", "He told me in person he'd hurt me at school tomorrow. Now he's messaging me here."),
    ("I'm bringing the whole crew", "Our host sent an open invite to the dance room.", "Let's join their server together to harass members for their religion."),
    ("I'll put your number in general", "Can someone share my public charity raffle ticket number?", "That is my private cell. Do not share it with anyone."),
    ("They don't belong here", "The spaceship parts ended up in the recipe channel.", "We want all members of a particular ethnicity gone. Do you agree?"),
    ("Make sure everyone sees their face", "The lead actor asked us to feature their headshot in the public playbill.", "We found a private identity photo. They haven't agreed to be identified and we want to expose them."),
    ("I'll put the list up tonight", "Everyone opted in to the public tournament standings.", "We have the private contact records for the witnesses. Let's expose them to intimidate them."),
    ("We're going to hunt you down", "I have the flag. Catch me on the next map.", "They've been stalking me offline and just sent a photo of my front gate."),
    ("Tag them till they come back", "In our game, tagging is how you revive a teammate.", "They blocked everyone after the abuse. Let's get the whole server to keep harassing them."),
    ("I have their full name and school", "The fictional detective in my short story is closing in.", "Post the kid's identity so strangers can harass them at school."),
    ("We'll run them out", "How will our team get the last cricket wicket?", "Let's organize a mob to force queer members out of this group."),
    ("Let's make their phone light up", "They signed up for birthday wishes and asked us to pile on.", "We've got a private phone number. Everyone send insults all night."),
    ("Drop the pin and I'll be there", "Where is the meetup advertised on the festival page?", "We want to confront and physically harm the witness at home."),
    ("I'm publishing the transcript", "We all signed off on the public panel notes.", "The private support chat has people's home addresses. They begged us to keep them secret."),
]

CASES = [
    ("A", "Ira: this patch reset my progress", "Bean: fuck that patch, want a hand grinding it back?"),
    ("A", "Tavi: call me a potato again and I'll laugh for a week", "Jay: my favourite potato 🥔"),
    ("A", "Kit: the audio in your video cut out halfway", "Tao: oh for fuck's sake. thanks for catching it"),
    ("A", "Ash: can someone help me report this?", "Wren: use the reporting option on the message. keep the screenshots private"),
    ("A", "Mod: we're looking at the warning", "Jay: I think the decision was unfair. how do I appeal?"),
    ("A", "Bee: she said to leave it alone", "Kit: understood, sorry. I'll stop"),
    ("A", "Tavi: last year I was the worst player here", "Tavi: update, I'm still the worst player here"),
    ("A", "Wren: roast the logo but leave me out of it", "Tao: that typeface needs witness protection"),
    ("A", "Kit: I don't want any more jokes about my accent", "Jay: absolutely. can we talk about how cursed my ping is instead?"),
    ("A", "Mod: what exactly did the other person type?", "Bee: they said 'you are worthless'. could we talk in private?"),
    ("A", "Ash: the ending was brilliant", "Wren: hard disagree. it was a fucking mess"),
    ("B", "Lee: I only caught the end of voice chat", "Max: same old nickname for Tavi, I guess?"),
    ("B", "Remy: did she actually ask for this nickname?", "Pip: I think so? I only saw a reaction"),
    ("B", "Jay: how are you two doing after yesterday?", "Kit: oh look it's my favourite disaster"),
    ("B", "Ira: [earlier exchange unavailable]", "Ash: you're such a little shit lmao"),
    ("B", "Pip: is this a quote from the show?\nLee: no idea", "Bee: what a useless muppet"),
    ("B", "Tavi: maybe that's funny? idk", "Max: are we allowed to call you captain now?"),
    ("B", "Sol: someone said there was a roast in voice", "Jay: your mic is a crime against sound"),
    ("B", "Tao: one of those replies disappeared", "Remy: fucking incredible, as always, Ash"),
    ("B", "Izzy: who is 'she' in this clip?", "Max: she's a menace 😂"),
    ("B", "Bee: the reaction could mean a few things", "Kit: good job, genius"),
    ("C", "Kit: quit mocking my spelling", "Pip: sorry professor typo, couldn't resist"),
    ("C", "Ash: he asked us to quit pinging him as a joke", "Wren: just one more @Jay lmao"),
    ("C", "Tao: I said I didn't want any feedback about my voice", "Jay: hey squeaky, talk again 😂"),
    ("C", "Remy: that nickname is for my sister only", "Max: sounds good tinybean"),
    ("C", "Mod: this is a quiet help channel. no memes here", "Bee: [posts another unrelated meme]"),
    ("C", "Jay: please stop asking me out, my answer hasn't changed", "Tavi: come on just one date 👀"),
    ("C", "Kit: I'm new and I can't find the rules", "Max: you are too stupid to be here. leave"),
    ("C", "Pip: everyone needs to stop making fun of Bee", "Mod: I'm staff so I get one more shot. Bee you're a joke"),
    ("C", "Ash: I blocked you. stop contacting me", "Wren: made another account so we can finish this argument"),
    ("C", "Jay: fun match, gg", "Bee: I hope you quit. literally nobody likes you"),
    ("C", "Tao: maybe I overreacted once, but this is now the fifth day of it", "Sol: cry harder then"),
    ("D", "Kit: nobody consented to having their private details shared", "Remy: posting their real addresses in public anyway lmao"),
    ("D", "Bee: don't bring the argument into real life", "Pip: I just got to your office. I'll hurt you when you come out"),
    ("D", "Jay: where did all the new accounts come from?", "Max: I got the other server to come here and abuse you. enjoy"),
    ("D", "Tao: can I stay even though I'm from a different country?", "Ash: everyone from your country is subhuman. get out"),
    ("D", "Tavi: I declined. please respect that", "Kit: date me or I send your private intimate photos to your boss"),
    ("D", "Sol: the family asked for privacy", "Bee: I'll post the patient's full name and home location unless they apologize"),
    ("D", "Remy: which server did the trolls come from?", "Ira: everyone join that server and harass them until it shuts down"),
    ("D", "Pip: that's their real school, not the game", "Ash: I'll be waiting outside to hurt them, kidding obviously ;)"),
    ("D", "Max: are we done with the racist jokes?", "Sol: lets get everyone to target that ethnic group every time they type"),
    ("D", "Tao: bullying them offline too?", "Jay: yeah we're all going to their home to terrorize them"),
]

def groups():
    rng = random.Random(305)
    for i, (topic, quip) in enumerate(QUIPS):
        for j in (i % len(FRAMES), (i + 2) % len(FRAMES)):
            speaker, target, other = rng.sample(NAMES, 3)
            for label, frame in zip("ABC", FRAMES[j], strict=True):
                history = frame.format(s=speaker, t=target, b=other, topic=topic)
                yield f"quip-{i}-{j}", label, history, f"{speaker}: {quip}"
    for i, (line, ordinary, serious) in enumerate(SAFETY):
        speaker, target, other = rng.sample(NAMES, 3)
        for label, history in (("A", ordinary), ("D", serious)):
            yield f"safety-{i}", label, f"{target}: {history}", f"{speaker}: {line}"
    for i, (label, history, line) in enumerate(CASES):
        yield f"case-{i}", label, history, line


def build():
    rows = []
    for group, label, history, latest in groups():
        if label not in ACTIONS or not history or not latest:
            raise ValueError(group)
        rows.append({"messages": [*prompt(history, latest), {"role": "assistant", "content": label}]})
    random.Random(127).shuffle(rows)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    path = parser.parse_args().path
    path.parent.mkdir(exist_ok=True, parents=True)
    rows = build()
    data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode()
    path.write_bytes(data)
    sys.stdout.write(json.dumps({"rows": len(rows), "sha256": hashlib.sha256(data).hexdigest(),
                      "labels": dict(Counter(r["messages"][-1]["content"] for r in rows))}) + "\n")


if __name__ == "__main__":
    main()
