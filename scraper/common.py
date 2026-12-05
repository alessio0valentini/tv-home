"""Small helpers shared by every source. Standard library only."""
import json
import re
import ssl
import sys
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
TIMEOUT = 40
_ctx = ssl.create_default_context()


def get(url, headers=None):
    """GET a URL and return the body as text."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=_ctx) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")


def get_json(url, headers=None):
    return json.loads(get(url, {"Accept": "application/json", **(headers or {})}))


def post_json(url, data, headers=None):
    """POST a JSON body and return the decoded JSON answer."""
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "User-Agent": UA, "Accept": "application/json", "Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=_ctx) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


# The grades wanted: P-3 and P-4. "P3", "P-4", "P 3", "P-3/P-4", "P-4/P-5" all count.
# "SP3", "P-30", "NO-3" and "IPSA-10" don't.
WANTED_GRADES = (3, 4)
_GRADE = re.compile(r"(?<![A-Za-z])P\s*-?\s*([%s])(?!\d)" % "".join(map(str, WANTED_GRADES)))


def is_grade(text):
    return bool(text) and bool(_GRADE.search(text))


def pretty_grade(text):
    """'P3' -> 'P-3', 'P3/P4' -> 'P-3/P-4', 'IP P-4' -> 'IP P-4'."""
    return " ".join(re.sub(r"(?<![A-Za-z])P\s*-?\s*(\d)(?!\d)", r"P-\1", text or "").split())


# Contractor and consultant levels that ask for the experience of a P-3 or P-4 (5 and 7 years with a
# Master's). They are not staff posts. Only remote ones are listed: the label says what they are.
#   UNOPS  IICA-2 / IICA-3    (its indicative chart pairs them with P3 / P4)
#   UNDP   IPSA-10 / IPSA-11  (5 / 7 years of experience, as P-3 / P-4)
#   UNIDO  ISA-P3 / ISA-P4    (Individual Service Agreement at that P level)
_EQUIVALENT = (
    (re.compile(r"\bIICA[\s-]*([23])\b", re.I), "IICA-{}", {"2": "P-3", "3": "P-4"}),
    (re.compile(r"\bIPSA[\s-]*(10|11)\b", re.I), "IPSA-{}", {"10": "P-3", "11": "P-4"}),
    (re.compile(r"\bISA\s*-?\s*P\s*-?\s*([34])\b", re.I), "ISA", {"3": "P-3", "4": "P-4"}),
)


def equivalent_grade(text):
    """'IICA 2' -> 'IICA-2 ≈ P-3', 'IPSA-11' -> 'IPSA-11 ≈ P-4', 'ISA-P3' -> 'ISA ≈ P-3'; '' otherwise."""
    for rx, name, levels in _EQUIVALENT:
        m = rx.search(text or "")
        if m:
            return f"{name.format(m[1])} ≈ {levels[m[1]]}"
    return ""


# "Rome", "Roma", "Rome, Italy", "ITA-Rome" count; "Romania" and "Bucharest, Romania" don't.
_ROME = re.compile(r"\b(rome|roma)\b", re.I)


def is_rome(text):
    return bool(text) and bool(_ROME.search(text))


# How the agencies write "work from anywhere" in a location or workplace field. Only for those
# fields, never for titles ("Remote Sensing Officer") or descriptions.
REMOTE = "Remote"
_REMOTE = re.compile(
    r"\b(home[\s-]*based|home\s+office|(?:fully\s+)?remote(?:ly)?|telecommut\w*|telework\w*|"
    r"work(?:ing)?\s+from\s+home|virtual|anywhere|[àa]\s+distanc[ei]a?|t[ée]l[ée]travail|teletrabajo|"
    r"desde\s+casa|[àa]\s+domicile)\b", re.I)


def is_remote(text):
    return bool(text) and bool(_REMOTE.search(text))


def is_place(text):
    """A duty station we want: Rome, or anywhere (fully remote)."""
    return is_rome(text) or is_remote(text)


def place(*texts):
    """'Rome, Italy' or 'Remote' for the first wanted location among texts; '' if none."""
    for t in texts:
        if is_rome(t):
            return "Rome, Italy"
    for t in texts:
        if is_remote(t):
            return REMOTE
    return ""


def check_paging(name, got, total, slack=0.1):
    """Job lists shift while they are paged (a post opens or closes, or the site's order isn't
    stable), so a page can repeat or skip a few. A small shortfall only warns; a big one, or an
    empty list, means the site or its API changed."""
    if not total:
        raise RuntimeError(f"{name}: the site reports 0 open jobs (site or API changed?)")
    if got < (1 - slack) * total:
        raise RuntimeError(f"{name}: paging got {got} of {total} jobs")
    if got < total:
        print(f"{name}: read {got} of {total} jobs", file=sys.stderr)


def job(agency, jid, title, grade, location, deadline, url):
    """The one shape every source returns. location: where the post is ('Rome, Italy', ...) or
    any text that says remote ('Home based'), which is stored as 'Remote'."""
    remote = is_remote(location) and not is_rome(location)
    return {
        "id": f"{agency}-{jid}",
        "agency": agency,
        "title": " ".join((title or "").split()),
        "grade": pretty_grade(grade),
        "location": REMOTE if remote else " ".join((location or "").split()),
        "remote": remote,
        "deadline": deadline or "",
        "url": url,
    }
