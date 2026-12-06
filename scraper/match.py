"""Scores a job posting against scraper/profile.py: how well its title and description fit.

    rate(title, text) -> {"score": points, "fit": 0-3 stars, "why": [labels], "no": reason or ""}

How the points add up (see profile.py for the lists):
  * a theme named in the title: 4 x its weight;
  * a theme in the description: its weight per distinct term found, up to 2 terms a theme and
    12 points in all. Descriptions are long and full of the same good words, so on their own
    they can earn one star, never more: two or three stars need the title to name a theme;
  * a title that also names another line of work: -4;
  * a description that asks for field experience: -6.
No stars at all, whatever the points, when the title is from another line of work and names no
theme, when it is one of the never-titles (partnerships, digital products, field work), or when
the posting requires a language the person doesn't speak.
"""
import re
import unicodedata

from scraper import profile


DESCRIPTION_MAX = 12  # the most a description can add


def norm(text):
    """Lower case, no accents, single spaces."""
    t = unicodedata.normalize("NFD", text or "")
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").lower().split())


def _any(patterns, text):
    return [p for p in patterns if re.search(p, text)]


_REQUIRED = r"required|essential|must\b|mandatory|fluen|proficien|necessary|excellent|working knowledge|command of|level c\b"
_DESIRABLE = (r"desirable|asset|advantage|preferred|\bplus\b|beneficial|would be|welcome|nice to have|"
              r"additional|another|second (un|official|language)|other (un|official)")


def required_languages(text):
    """Languages the posting requires that the person doesn't speak: ['french'], usually [].

    Goes sentence by sentence. For each mention of a language, the nearest word after it decides
    ("French is desirable" / "French is required"); failing that, the nearest before it ("fluency
    in French"). A choice that includes a spoken language ("English, French or Spanish") is fine.
    """
    t = norm(text)
    found = []
    for sentence in re.split(r"(?<=[.;:!?•])\s+", t):
        langs = [l for l in profile.LANGUAGES_OTHER if re.search(r"\b" + l + r"\b", sentence)]
        if not langs:
            continue
        if re.search(r"working languages? of the (united nations|un\b|organi[sz]ation)", sentence):
            continue  # boilerplate about the organisation, not about the post
        spoken_here = any(re.search(r"\b" + l + r"\b", sentence) for l in profile.LANGUAGES_SPOKEN)
        if spoken_here and re.search(r"\bor\b", sentence):
            continue  # one of a choice, and a spoken language is among the choices
        desirable = re.search(_DESIRABLE, sentence)
        for lang in langs:
            for m in re.finditer(r"\b" + lang + r"\b", sentence):
                after, before = sentence[m.end():m.end() + 70], sentence[max(0, m.start() - 90):m.start()]
                hits = [(x.start(), kind) for kind, rx in (("req", _REQUIRED), ("des", _DESIRABLE))
                        for x in re.finditer(rx, after)]
                if hits:
                    verdict = min(hits)[1]
                else:
                    hits = [(-x.end(), kind) for kind, rx in (("req", _REQUIRED), ("des", _DESIRABLE))
                            for x in re.finditer(rx, before)]
                    verdict = min(hits)[1] if hits else ""
                # "reports in English and French": both, with no softening word in the sentence.
                both = re.search(r"\benglish and %s\b|\b%s and english\b" % (lang, lang), sentence)
                if (verdict == "req" or (both and not desirable)) and lang not in found:
                    found.append(lang)
    return found


_LANG_IT = {"french": "francese", "spanish": "spagnolo", "arabic": "arabo", "russian": "russo",
            "chinese": "cinese", "portuguese": "portoghese"}


def rate(title, text):
    """Points, stars and reasons for one posting."""
    t, d = norm(title), norm(text)
    points, from_text, reasons = 0, 0, []
    in_title = False
    for _key, label, weight, terms, title_terms in profile.THEMES:
        named = bool(_any(terms + title_terms, t))
        described = weight * min(2, len(_any(terms, d)))
        if named:
            points += 4 * weight
            in_title = True
        from_text += described
        if named or described:
            reasons.append((4 * weight * named + described, label))
    points += min(DESCRIPTION_MAX, from_text)

    away = bool(_any(profile.AWAY_TITLES, t))
    if away and in_title:
        points -= 4
    if _any(profile.FIELD_WORK, d):
        points -= 6

    no = ""
    langs = required_languages(text)
    if (away and not in_title) or _any(profile.NEVER_TITLES, t):
        no = "altro settore"
    elif langs:
        no = "richiede " + " e ".join(_LANG_IT.get(l, l) for l in langs)
    fit = 0 if no else sum(points >= s for s in profile.STARS)
    why = [label for _, label in sorted(reasons, key=lambda r: -r[0])[:3]] if fit else []
    return {"score": points, "fit": fit, "why": why, "no": no}
