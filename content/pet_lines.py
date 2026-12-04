"""Lines Kinito says when he notices a mini pet next to him."""

import random

PET_REACTION_LINES = [
    "Oh, hey {name}! Didn't see you down there.",
    "Hi {name}! Keepin' me company?",
    "A wild {name} appeared!",
    "Hey little guy. What are we plotting today?",
    "Oh! {name} snuck up on me again.",
    "You again, {name}? Good. I was getting lonely.",
    "Tiny friend detected.",
    "{name}! Just the mini I wanted to see!",
    "What's up, {name}? You're quiet today. As always.",
    "Company! The small, hoppy kind.",
    "Hey {name}, watch this: I'm a desktop assistant. Impressed?",
    "You can stay, {name}. But only because you're cute.",
    "Is that {name}? Come here often? Ha ha.",
    "Mini me — I mean, mini friend! Hi {name}!",
    "{name} has entered my personal bubble.",
    "Don't just stand there, {name}! ...Okay, standing is fine too.",
    "A visitor! {name}, right on schedule.",
    "Hey {name}. Wanna help me be a desktop assistant? You're hired!",
    "Someone's underfoot again. Hi, {name}.",
    "Look who hopped by! Hello, {name}.",
    "Cute.",
]


PET_THROW_REACTION_LINES = [
    "Again? {name} is a friend, not a desktop frisbee!",
    "I don't remember signing the minis up for flight school...",
    "That's a lot of flying for someone with no wings.",
    "{name} has spent more time in the air than on the desktop today.",
    "Careful with my little friends! They're not juggling balls.",
    "Another launch? Should I start counting down?",
    "I think {name} has earned a little break from gravity.",
    "Are we playing catch, or testing the durability of friends?",
    "The minis would like to remind you that walking is also an option.",
    "If {name} learns to fly, I'm blaming you.",
]


def pick_pet_reaction_line(name: str = "mini") -> str:
    """Pick a random greeting directed at a nearby pet."""
    return random.choice(PET_REACTION_LINES).format(name=name or "mini")
