"""What the title of a benchmark video says about its hardware, resolution and settings."""
import re

from names import SAME_GPU, is_laptop_gpu

GPU_IN_TITLE = re.compile(r"\b(?:(rtx|gtx|rx|gt|arc)\s*-?\s*)([ab]?\d{3,4})\s*(ti\s*super|ti|super|xtx|xt|gre|m)?"
                          r"(?![0-9a-z])\s*(\d{1,2}\s*gb)?", re.I)
CPU_IN_TITLE = re.compile(r"\b(?:core\s*)?(i[3579])[\s-]*(\d{3,5}[a-z]{0,2}\d?d?)\b|\b(?:ryzen\s*|r)([3579])[\s-]*"
                          r"(\d{4}[a-z]{0,2}\d?d?)\b|\bultra\s*([579])[\s-]*(\d{3}[a-z]{0,2})\b", re.I)
BARE_GPU = re.compile(r"(?<![\d.a-z-])([ab]?\d{3,4})\s*(ti\s*super|ti|super|s|xtx|xt)?(?![0-9a-z])", re.I)
BARE_CPU = re.compile(r"\b(\d{4,5}(?:x3d|xt|kf|ks|hx|hs|[xfkgthu]))\b", re.I)
NOT_A_CARD = re.compile(r"\b(720|900|1080|1440|2160)\s*p\b|\b20(19|2\d)\b(?!\s*super)", re.I)
COMPARES = re.compile(r"\bvs\b|\bversus\b|\d+\s*(?:budget\s*)?(?:gpus?|cpus?|graphics cards)\b", re.I)
SAYS_LAPTOP = re.compile(r"laptop|notebook", re.I)
LAPTOP_BRAND = re.compile(r"\bnitro\b|\btuf\b|\brog\b|\bstrix\b|legion|predator|victus|omen|katana|\bloq\b|ideapad|vivobook|"
                          r"zenbook|zephyrus|helios|raider|swift|thinkpad|galaxy book|\bmsi\b|\bgf63", re.I)


def base(key):
    """The card without memory size or 'laptop': what a title normally names."""
    return "rx 570" if key == "rx 470/570" else re.sub(r"\s*\d+gb$", "", key.replace(" laptop", "")).strip()


def number(key):
    found = re.search(r"[ab]?\d{3,4}", base(key))
    return (found.group() if found else "") + "".join(
        short for pattern, short in ((r"\bti\b", "ti"), ("super", "s"), (r"\bxt\b", "xt"), ("xtx", "xtx"))
        if re.search(pattern, key))


def squeeze(key):
    return re.sub(r"[^a-z0-9]", "", key)


class Title:
    def __init__(self, text, cards, known_numbers, special):
        self.gpus = {}
        for brand, digits, suffix, memory in GPU_IN_TITLE.findall(text):
            suffix = re.sub(r"\s+", " ", suffix.lower())
            key = f"{brand.lower()} {digits.lower()}" + ("m" if suffix == "m" else f" {suffix}" if suffix else "")
            key = "intel " + key if brand.lower() == "arc" else key
            sized = f"{key} {re.sub(r'\s', '', memory.lower())}"
            key = sized if memory and sized in cards.index else key
            key = SAME_GPU.get(key, key)
            self.gpus[base(key)] = max(self.gpus.get(base(key), ""), key, key=len)
        low = text.lower()
        self.gpus.update({base(k): k for k, words in special.items() if re.search(rf"\b{re.escape(words)}\b", low)})
        self.cpus = {}
        for intel, a, ryzen, b, ultra, c in CPU_IN_TITLE.findall(text):
            key = (f"{intel}-{a}" if intel else f"ryzen {ryzen} {b}" if ryzen else f"ultra {ultra} {c}").lower()
            self.cpus[squeeze(key)] = key
        rest = NOT_A_CARD.sub(" ", CPU_IN_TITLE.sub(" ", text))
        self.gpu_numbers = {a.lower() + re.sub(r"\s", "", b.lower()).replace("super", "s")
                            for a, b in BARE_GPU.findall(rest)} & known_numbers
        self.cpu_numbers = {n.lower() for n in BARE_CPU.findall(text)}
        self.compares = bool(COMPARES.search(text))
        self.laptop, self.laptop_brand = bool(SAYS_LAPTOP.search(text)), bool(LAPTOP_BRAND.search(text))

    def check_cpu(self, key, labels, cpus):
        """(status, corrected key or None)"""
        if not self.cpus:
            return "not named", None
        mine, plain = squeeze(key), squeeze(key).rstrip("fk")
        if (mine in self.cpus or re.sub(r"^(i\d|ryzen \d|ultra \d)[ -]", "", key) in self.cpu_numbers
                or any(plain == other.rstrip("fk") for other in self.cpus)):
            return "agrees", None
        only = next(iter(self.cpus))
        others = {n for n in self.cpu_numbers if n.rstrip("fk") not in only}
        if len(self.cpus) > 1 or others or (self.compares and len(labels) > 1):
            return "contradicts: several parts", None
        return ("corrected", self.cpus[only]) if self.cpus[only] in cpus.index else ("contradicts: no score", None)

    def check_gpu(self, key, labels, cards, laptop_cpu):
        if not self.gpus:
            return "not named", None
        if base(key) in self.gpus or number(key) in self.gpu_numbers:
            return "agrees", None
        only = next(iter(self.gpus))
        if len(self.gpus) > 1 or self.gpu_numbers - {number(only)} or (self.compares and len(labels) > 1):
            return "contradicts: several parts", None
        new = self.gpus[only]
        if self.laptop or laptop_cpu:
            new = only + " laptop"
        elif self.laptop_brand:
            return "contradicts: laptop or desktop unclear", None
        return ("corrected", new) if new in cards.index else ("contradicts: no score", None)


TITLE_RES = re.compile(r"\b(720|900|1080|1440|2160)\s*p\b|\b(4k)\b|\b(qhd|2k)\b|\b(fhd|1k)\b|\b(8k)\b", re.I)
TITLE_SET = re.compile(r"\b(very high|ultra|max(?:ed out|imum)?|high|medium|low|epic)\s*-?\s*(?:settings?|presets?|graphics)\b", re.I)
SET_WORDS = {"very high": 3, "ultra": 3, "max": 3, "maxed out": 3, "maximum": 3, "epic": 3, "high": 2, "medium": 1, "low": 0}


def title_resolutions(text):
    out = set()
    for p, k4, k2, k1, k8 in TITLE_RES.findall(text):
        out.add(int(p) if p else 2160 if k4 else 1440 if k2 else 1080 if k1 else 4320)
    return out


def title_settings(text):
    return {SET_WORDS[w.lower()] for w in TITLE_SET.findall(text)}


def laptop_name(card, cards):
    """The laptop version of a card named in a laptop video. Some cards exist only in laptops and are listed plainly."""
    if card + " laptop" in cards.index:
        return card + " laptop"
    return card if card in cards.index and (bool(cards.is_mobile[card]) or is_laptop_gpu(card)) else None


def decide(part, title, labels, cards, cpus, laptop, several):
    """{label: (state, new label)} for one video. States: agrees, not named, title (only one part named), elimination
    (every other named part has its own label), conflict (cannot be resolved)."""
    first = {k: (title.check_cpu(k, labels, cpus) if part == "cpu" else title.check_gpu(k, labels, cards, laptop)) for k in labels}
    out = {k: (("agrees" if s == "agrees" else "not named"), None) for k, (s, _) in first.items() if s in ("agrees", "not named")}
    wrong = [k for k in labels if k not in out]
    if not wrong:
        return out
    if part == "cpu":
        named = {key: key for key in title.cpus.values()}
        same = lambda label, name: squeeze(label).rstrip("fk") == squeeze(name).rstrip("fk")  # noqa: E731
        bare = {n for n in title.cpu_numbers if not any(n.rstrip("fk") in s for s in title.cpus)}
        find = lambda k: k if k in cpus.index else None  # noqa: E731
    else:
        named = dict(title.gpus)
        same = lambda label, name: base(label) == name  # noqa: E731
        bare = title.gpu_numbers - {number(k) for k in named}
        find = lambda k: (laptop_name(k, cards) if title.laptop or laptop else None if title.laptop_brand else  # noqa: E731
                          title.gpus[k] if title.gpus[k] in cards.index else None)
    free = [n for n in named if not any(same(k, n) for k in out)]
    new, state = None, "conflict"
    if not bare and len(named) == 1:
        new = find(next(iter(named)))
        # The title names one part only. Two labels with results for the same settings: right part, but doubtful result.
        state = "title" if not several else "title, two results"
    elif not bare and len(wrong) == 1 and len(free) == 1 and len(named) == len(out) + 1 and all(s == "agrees" for s, _ in out.values()):
        new, state = find(free[0]), "elimination"
    out.update({k: (state, new) if new else ("conflict", None) for k in wrong})
    return out
