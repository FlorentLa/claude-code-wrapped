"""The words and phrases a person types most, from prompts alone.

Pasted blocks, code, links and paths are dropped before anything is counted, and a word or a
phrase is shown only when several prompts hold it, so one unusual prompt never reaches a slide.
"""
import collections
import re

MIN_PROMPTS = 4        # a word or a phrase is shown only when this many prompts hold it
TYPED_LINE_MAX = 500   # a longer line was pasted, not typed
PLAIN_SHARE = 2 / 3.0  # a typed line is mostly plain words

STOP_WORDS = frozenset("""
a about after again all also am an and any are as at be because been before being but by can cannot could
did do does doing done down each few for from further get go going got had has have having he her here hers
him his how i if in into is it its just like ll me more most my no nor not now of off on once one only or
other our out over own re s same she should so some such t than that the their them then there these they
this those through to too under until up us use using very was we were what when where which while who why
will with would yes you your yours ok okay please thanks thank want need let lets make made sure see still
well way much many really maybe think know look take give put new first last next back good right even
don doesn didn isn aren wasn won can't don't it's i'm i've that's let's there's what's
dont doesnt didnt isnt cant wont im ive thats whats theres youre its
le la les un une des du de et est en dans sur pour par pas plus que qui quoi ce cette ces il elle ils elles
on nous vous je tu me te se ne au aux ou mais donc car si oui non avec sans sont suis ai as avons avez ont
fait faire peux peut veux veut dois doit tout tous toute toutes bien aussi comme alors encore tres merci
""".split())
# A phrase that starts or ends on one of these is a fragment of a longer sentence.
_NO_START = frozenset("the a an of to and or but on in at for with by as is are".split())
_NO_END = frozenset("the a an of to in and is are for on that this with as at by or be so if but".split())

# What a prompt holds that its author did not type: markers Claude Code adds, code and links.
_NOT_TYPED = (
    (re.compile(r"\[(?:Pasted text|Image|\.\.\.Truncated text)[^\]\n]*\]"), " "),
    (re.compile(r"```.*?(?:```|\Z)", re.S), "\n"),
    (re.compile(r"`[^`\n]*`"), " "),
    (re.compile(r"!?\[[^\[\]\n]*\]\([^()\s]*\)"), " "),
)
_PLAIN = re.compile(r"^[(\"'\u201c]*[^\W\d_][^\W\d_'\u2019-]*(?:['\u2019-][^\W\d_]+)*[.,!?;:)\"'\u201d]*$")
_WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")
_SENTENCE_END = re.compile(r"[.!?;:]+")


def sentences(text):
    """One list of lower-case words per sentence a person typed in a prompt."""
    for pattern, blank in _NOT_TYPED:
        text = pattern.sub(blank, text)
    found = []
    for line in text.splitlines():
        pieces = line.split()
        if not pieces or len(line) > TYPED_LINE_MAX or pieces[0][0] in ">[<|":
            continue
        plain = [piece for piece in pieces if _PLAIN.match(piece)]  # a path, a name with a digit or a dot is not a word
        if len(plain) < PLAIN_SHARE * len(pieces):
            continue
        typed = " ".join(plain).replace("\u2019", "'").lower()
        found.extend(words for words in map(_WORD.findall, _SENTENCE_END.split(typed)) if words)
    return found


def _phrases_of(sentence):
    """The phrases of two to four words in a sentence, each with whether it opens the sentence."""
    for size in (2, 3, 4):
        for start in range(len(sentence) - size + 1):
            gram = sentence[start:start + size]
            if gram[0] in _NO_START or gram[-1] in _NO_END:
                continue
            if all(w in STOP_WORDS for w in gram) and size < 3:
                continue
            yield " ".join(gram), start == 0


def count_words(prompts):
    """Count words and phrases over prompts given as (month, text). Returns what the slides show."""
    words, phrases, openers = collections.Counter(), collections.Counter(), collections.Counter()
    by_month = collections.defaultdict(collections.Counter)
    per_month = collections.Counter()
    for month, text in prompts:
        typed = sentences(text)
        per_month[month] += 1
        seen = {w for s in typed for w in s if len(w) >= 3 and w not in STOP_WORDS}
        words.update(seen)
        by_month[month].update(seen)
        found = {}
        for sentence in typed:
            for phrase, opens in _phrases_of(sentence):
                found[phrase] = found.get(phrase, False) or opens
        phrases.update(found)
        openers.update(p for p, opens in found.items() if opens)
    cloud = [[w, c] for w, c in words.most_common(30) if c >= MIN_PROMPTS]
    return {"cloud": cloud, "phrases": _top_phrases(phrases, openers),
            "month_words": _month_words(words, by_month, per_month)}


def _top_phrases(phrases, openers):
    """The five most used phrases. A longer phrase and one that opens sentences rank higher, and a
    phrase that shares words with one already kept is the same saying cut differently."""
    def weight(item):
        count, phrase = item
        opens = 1.5 if 2 * openers[phrase] >= count else 1.0
        return (-count * (1 + 0.25 * phrase.count(" ")) * opens, phrase)

    kept = []
    for count, phrase in sorted(((c, p) for p, c in phrases.items() if c >= MIN_PROMPTS), key=weight):
        if any(set(phrase.split()) & set(other.split()) for other, _c in kept):
            continue
        kept.append((phrase, count))
        if len(kept) == 5:
            break
    return [[p, c] for p, c in sorted(kept, key=lambda item: -item[1])]


def _month_words(words, by_month, per_month):
    """For each month, the word said much more that month than over the year."""
    total = float(sum(per_month.values())) or 1.0
    out = {}
    for month, counts in by_month.items():
        best = None
        for word, count in counts.items():
            if count < MIN_PROMPTS or len(word) < 4:
                continue
            lift = (count / float(per_month[month])) / (words[word] / total)
            if best is None or (lift, count) > best[:2]:
                best = (lift, count, word)
        if best:
            out[month] = best[2]
    return out
