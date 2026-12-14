"""Words and phrases for the keyword labeller: English and romanised Hindi.

Emoji are written as escapes to keep the source plain.
"""

POSITIVE_WORDS = frozenset("""
good great best better super superb love loved excellent awesome amazing
perfect strong dangerous win winning winner champion champions king legend goat
brilliant solid smart happy excited exciting proud support trust hope
target buy pick need needs want should must retain option mast
achha accha acha badhiya badiya zabardast jabardast kadak bahut sahi shandar
lelo kharido chahiye jeetega jitega
""".split())

NEGATIVE_WORDS = frozenset("""
bad worst waste wasted poor flop useless overrated overpriced overhyped weak
pathetic trash bullshit finished hate angry disappointed disappointing stupid
nonsense joke scam loot problem fail failed failure release remove drop sack
bakwas bekar bekaar ghatiya faltu kharab nikamma mehenga mahanga barbaad
""".split())

# a negation just before (English) or just after (Hindi) flips a word
NEGATIONS_BEFORE = frozenset("not no never dont don't cant can't isnt isn't without nahi nhi mat".split())
NEGATIONS_AFTER = frozenset("nahi nhi nai".split())

POSITIVE_EMOJI = frozenset([
    "\u2764", "\U0001F495", "\U0001F496", "\U0001F499", "\U0001F49A", "\U0001F49B",
    "\U0001F49C", "\U0001F9E1", "\U0001F5A4", "\U0001F90D", "\U0001F525", "\U0001F44F",
    "\U0001F44D", "\U0001F60D", "\U0001F929", "\U0001F973", "\U0001F389", "\U0001FAF6",
    "\U0001F4AA", "\U0001F3C6",
])
NEGATIVE_EMOJI = frozenset([
    "\U0001F921", "\U0001F44E", "\U0001F621", "\U0001F620", "\U0001F92E", "\U0001F4A9",
    "\U0001F62D", "\U0001F61E", "\U0001F622",
])

# Suggesting or wishing for a player reads as support, even with no praise words.
SUGGESTION_PHRASES = [
    r"go(?:ing)? (?:all out )?for", r"all out for", r"eyes? on", r"(?:will|going to) (?:lift|win)",
    r"(?:should|must|can|will) (?:take|buy|get|bid)", r"(?:we|csk|mi|rcb|kkr|srh|rr|dc|pbks|gt|lsg) targets?",
    r"look(?:ing)? for", r"ko (?:lo|lelo|le lo|kharido)",
]

WORTH_IT_PHRASES = [
    r"worth (?:it|every|the money|the price)", r"totally worth", r"steal", r"bargain",
    r"(?:great|good|smart|best|superb|excellent) (?:buy|pick|deal|signing|purchase|move)",
    r"(?:great|good|best) value", r"value for money", r"paisa vasool", r"money well spent",
    r"sasta (?:aur )?(?:accha|acha|achha)", r"sasta mein", r"sasta me", r"cheap (?:buy|pick|deal)",
    r"underrated", r"underpriced", r"jackpot", r"must buy",
]
OVERHYPED_PHRASES = [
    r"not (?:at all )?worth", r"worth nahi", r"worth nhi", r"over ?priced", r"over ?hyped",
    r"over ?rated", r"over ?paid", r"waste of (?:money|purse)", r"money waste",
    r"paisa (?:barbaad|barbad|waste)", r"too (?:much money|expensive|costly)",
    r"(?:bad|worst|poor) (?:buy|pick|deal|signing|purchase)", r"bahut (?:mehenga|mahanga|mehnga)",
    r"(?:cr|crore) (?:for \w+(?: \w+)? )?(?:is )?(?:too much|bullshit|waste)",
]
