"""Lines Kinito says when he notices a mini pet next to him."""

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


PET_REACTION_LINES_BY_MOOD: dict[str, list[str]] = {
    "happy": [
        "{name}! Best visitor!",
        "Hi {name}! Today just got even better!",
        "{name}! My favorite tiny friend!",
        "Company! Hi {name}!",
    ],
    "bored": [
        "{name}! Finally, something!",
        "Oh hey, {name}. Entertain me?",
        "A visitor! {name}, you just saved me from unending boredom.",
        "{name}! Perfect timing — I was about to go stir-crazy.",
    ],
    "tired": [
        "Oh... hi {name}. Keep it quiet, okay?",
        "Hey {name}... nice of you to float by...",
        "Mmm. {name}. Company? Good.",
    ],
    "annoyed": [
        "Oh. {name}. What now?",
        "{name}. You're in my bubble.",
        "Great... {name} again.",
        "Hmm. Hi {name}. Keep your distance.",
    ],
    "sad": [
        "Oh, {name}. Thanks for staying close.",
        "{name}... at least someone visits me.",
        "Hi {name}... please don't wander off.",
    ],
    "angry": [
        "WHAT, {name}?!",
        "{name}! You're too close!",
        "Out of my way, {name}!",
    ],
    "neutral": [
        "Oh, hey {name}!",
        "Hi {name}!",
    ],
}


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


PET_KINITO_THROW_LINES = [
    "Catch, {name}!",
    "Time to fly, {name}!",
    "Wheee! Off you go, {name}!",
    "Up, up, and away, {name}!",
    "{name}, you've been selected for the flight program!",
    "Fetch yourself, {name}!",
    "Air mail delivery for {name}!",
    "Boing! Sorry {name}, couldn't resist.",
]

PET_KINITO_THROW_LINES_BY_MOOD: dict[str, list[str]] = {
    "happy": [
        "Catch, {name}! Catch!",
        "Wanna have some fun? Fly, {name}!",
        "{name} airways, departing now!",
        "Go long, {name}!",
    ],
    "bored": [
        "Nothing else to do...",
        "Entertainment: launch {name}.",
        "Bored? {name}, you're a frisbee now.",
        "Catch, {name}! Or don't.",
    ],
    "tired": [
        "Short flight, {name}. Then nap.",
        "Light toss, {name}... Like a salad.",
        "Fly {name}...",
    ],
    "annoyed": [
        "Out of my space, {name}!",
        "Shoo, {name}!",
        "You hovered too long, {name}. Fly off.",
    ],
    "sad": [
        "Come back after, okay {name}?",
        "Just a little toss, {name}...",
        "Don't fly too far, {name}...",
    ],
    "angry": [
        "GET OUT, {name}!",
        "FLY {name}!",
        "THAT'S IT!",
        "Personal space means PERSONAL SPACE, {name}!",
    ],
    "neutral": [
        "Catch, {name}!",
        "Off you go, {name}!",
    ],
}


def pick_pet_reaction_line(
    name: str = "mini", mood: str | None = None, intensity: float = 0.0
) -> str:
    """Pick a greeting directed at a nearby pet, mood-tinted when strong."""
    from content.mood_lines import pick_mood_aware_line

    return pick_mood_aware_line(
        PET_REACTION_LINES, PET_REACTION_LINES_BY_MOOD, mood, intensity
    ).format(name=name or "mini")
