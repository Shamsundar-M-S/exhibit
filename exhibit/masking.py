"""Masks secrets and personal data as evidence is loaded.

Masking happens before a record reaches the ledger, a trace, a package or a
model, so there is no later stage that could leak the original value. The same
value always maps to the same placeholder within a run, so "the same person did
both" stays visible without saying who.
"""
from __future__ import annotations

import re

SENSITIVE_KEY = re.compile(
    r"(?:^|[._-])(pass(?:word|wd|phrase)?|api[_-]?key|(?:access|refresh|id|auth|bearer)?[_-]?token|"
    r"client[_-]?secret|secret[_-]?(?:access[_-]?)?(?:key|value)|(?:access|account)[_-]?key|authorization|private[_-]?key|cookie)$", re.I)
# Fields that hold a phone, card or identity number, often as a bare number.
_NUMBER_KEY = {"PHONE": re.compile(r"(?:^|[._-])(?:phone|mobile|msisdn|whatsapp|telephone)(?:[_-]?(?:no|num|number))?$", re.I),
               "CARD": re.compile(r"(?:^|[._-])(?:card|pan)[_-]?(?:no|num|number)$|(?:^|[._-])cvv$", re.I),
               "GOVT_ID": re.compile(r"(?:^|[._-])(?:aadhaa?r|ssn|passport)(?:[_-]?(?:no|num|number))?$", re.I)}
# These often name a service, so only a value written like a person's name is masked.
_MAYBE_PERSON = re.compile(r"(?:^|[._])(?:user(?:_?name)?|employee|driver|operator|(?:created|updated|approved|requested|deployed|triggered)_?by)$", re.I)
_FULL_NAME = re.compile(r"[A-Z][a-z]+(?: [A-Z][a-z.]*)+")

# Names of people, recognised by the field they sit in.
_PERSON_KEY = re.compile(r"(?:^|[._])(?:author|committer|reporter|assignee|reviewer|changed_by|customer|contact|recipient)(?:[._](?:name|full_?name))?$|"
                         r"(?:^|[._])(?:full_?name|first_?name|last_?name)$", re.I)

# Order matters: structured secrets first, then generic key=value, then personal data.
_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("PRIVATE_KEY", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S)),
    ("JWT", re.compile(r"\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]*")),
    ("API_KEY", re.compile(r"\b(?:AIza[\w-]{30,}|sk-[\w-]{16,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|"
                           r"xox[abprs]-[\w-]{10,}|(?<=hooks\.slack\.com/services/)[\w/]{20,}|ya29\.[\w-]{10,}|GOCSPX-[\w-]{10,}|[sr]k_(?:live|test)_\w{10,}|"
                           r"npm_\w{30,}|gl(?:pat|dt|rt)-[\w-]{16,}|SG\.[\w-]{16,}\.[\w-]{16,}|hf_[A-Za-z]{30,}|do[opr]_v1_[0-9a-f]{40,}|shp(?:at|ca|pa|ss)_[0-9a-f]{32}|"
                           r"dapi[0-9a-f]{32}|pypi-[\w-]{16,}|sq0[a-z]{3}-[\w-]{22,}|key-[0-9a-f]{32})")),
    ("SECRET", re.compile(r"(?<=://)[^/\s:@]+:[^/\s@]+(?=@)")),
    ("SECRET", re.compile(r"(?i)(?<=bearer )[\w.~+/-]{8,}=*|(?<=basic )[A-Za-z0-9+/]{12,}=*")),
    ("SECRET", re.compile(r"""(?i)(\bauthorization["']?\s*[:=]\s*["']?(?:\w+\s+)?)(?!<)([^\s"',;]{8,})""")),
    ("SECRET", re.compile(r"""(?i)((?<![\w-])--?(?:password|passwd|token|secret|api-?key)[ =]["']?)(?!<|-)([^\s"']{4,})""")),
    ("SECRET", re.compile(r"(?i)(\b(?:sig|x-amz-signature|x-goog-signature)=)([\w%+/.-]{10,}=*)")),
    ("SECRET", re.compile(r"""(?i)((?<![\w])(?:\w+_)?(?:password|passwd|pwd|passphrase)["']?=["']?)(?!<|\[|null|none|true|false|\$\{)([^\s"',;&}]{3,})""")),
    # A bare "secret: x" may be the name of a secret, which a diagnosis needs. Mask it when it looks like a value.
    ("SECRET", re.compile(r"""(?i)((?<![\w-])(?:\w+[_-])?secret["']?\s*[:=]\s*["']?)(?=[a-z_+=]*\d)([\w+=]{6,})(?![\w/-])""")),
    ("SECRET", re.compile(
        r"""(?ix)(?<![\w])((?:[\w-]*[_-])?(?:password|passwd|pwd|passphrase|api[_-]?key|token|client[_-]?secret|secret[_-]?(?:access[_-]?)?key|(?:access|account)[_-]?key|private[_-]?key)
        ["']?\s*[:=]\s*["']?)(?!<|\[|null|none|true|false|\$\{)([^\s"',;&}]{6,})""")),
    # Written as a sentence: "password hunter22 rejected", "using key 9f8K...". The value must look made up.
    ("SECRET", re.compile(r"""(?i)(\b(?:password|passwd|passphrase|pwd)(?:\s+(?:is|was))?\s+["']?)(?=[^\s"']*\d)(?=[^\s"']*[a-z])(?![\w-]*(?:_|-)(?:v?\d+)\b)([^\s"',;:=]{6,})""")),
    ("SECRET", re.compile(r"""(\b(?i:key|token|secret|credentials?)\s+(?:(?i:is|was)\s+)?["']?)(?=\w*\d)(?=\w*[a-z])(?=\w*[A-Z])(\w{20,})""")),
    # A long run of mixed capitals, small letters and digits is a key in any vendor's format.
    ("SECRET", re.compile(r"(?<![\w/+.=:-])(?=[A-Za-z0-9]*\d[A-Za-z0-9]*\d[A-Za-z0-9]*\d)(?=[A-Za-z0-9]*[a-z])(?=[A-Za-z0-9]*[A-Z])[A-Za-z0-9]{36,}(?![\w/+.-])")),
    ("PERSON", re.compile(r"(?m)(?<=^Author: )[^<\n]+?(?= *<|$)|(?<=^Commit: )[^<\n]+?(?= *<)")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@(?:[\w-]+\.)+[A-Za-z]{2,}\b")),
    ("ACCOUNT", re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b")),
    ("ACCOUNT", re.compile(r"(?<![\w.+-])[\w.-]{2,}@(?:ok(?:hdfcbank|icici|sbi|axis)|upi|ybl|ibl|axl|paytm|apl)\b(?!\.)")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){12,18}\d\b")),
    ("PHONE", re.compile(r"(?<![\w.:/-])\+\d{1,3}[ -]?\d{3,5}[ -]?\d{3,5}(?:[ -]?\d{2,4})?(?![\w:])|"
                         r"(?<![\w.:/-])[6-9]\d{4}[ -]\d{5}(?![\w:])")),
    ("PHONE", re.compile(r"(?i)(\b(?:phone|mobile|call|tel|whatsapp)\b[^\d\n]{0,12})([6-9]\d{9})(?!\d)")),
    ("GOVT_ID", re.compile(r"(?<![\w-])(?:\d{4} \d{4} \d{4}|\d{3}-\d{2}-\d{4}|[A-Z]{5}\d{4}[A-Z])(?![\w-])")),
]
# Service identities are infrastructure, not people, and an IAM diagnosis needs them.
_SERVICE_IDENTITY = re.compile(r"@[\w.-]*gserviceaccount\.com$|@(?:system|cloudservices)\.", re.I)


def _luhn(s: str) -> bool:
    d = [int(c) for c in s if c.isdigit()]
    if not 13 <= len(d) <= 19:
        return False
    return (sum(d[-1::-2]) + sum(sum(divmod(2 * x, 10)) for x in d[-2::-2])) % 10 == 0


def _iban(s: str) -> bool:
    s = s.replace(" ", "")
    return 15 <= len(s) <= 34 and int("".join(str(int(ch, 36)) for ch in s[4:] + s[:4])) % 97 == 1


class Masker:
    def __init__(self) -> None:
        self._seen: dict[tuple[str, str], str] = {}
        self.counts: dict[str, int] = {}

    def _tag(self, label: str, value: str) -> str:
        key = (label, value)
        if key not in self._seen:
            n = sum(1 for k in self._seen if k[0] == label) + 1
            self._seen[key] = f"<{label}#{n}>"
        self.counts[label] = self.counts.get(label, 0) + 1
        return self._seen[key]

    def text(self, s: str) -> str:
        for label, rx in _PATTERNS:
            def sub(m: re.Match, label=label) -> str:
                v = m.group(0)
                if label == "EMAIL" and _SERVICE_IDENTITY.search(v):
                    return v
                if label == "CARD" and not _luhn(v):
                    return v
                if label == "ACCOUNT" and "@" not in v and not _iban(v):
                    return v
                if m.re.groups == 2:                       # key=value: keep the key
                    return m.group(1) + self._tag(label, m.group(2))
                return self._tag(label, v)
            s = rx.sub(sub, s)
        return s

    def value(self, key: str, v):
        """Mask one leaf value, using its full key path as a hint."""
        key = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", key)         # apiKey reads as api_key
        if isinstance(v, (str, int, float)) and not isinstance(v, bool) and str(v).strip():
            for label, rx in _NUMBER_KEY.items():
                if rx.search(key) and sum(c.isdigit() for c in str(v)) >= 3:
                    return self._tag(label, str(v))
            if isinstance(v, (int, float)):
                return self._tag("SECRET", str(v)) if re.search(r"(?:^|[._-])(?:pass(?:word|wd|phrase)|pin)$", key, re.I) else v
        if isinstance(v, str):
            if _MAYBE_PERSON.search(key) and _FULL_NAME.fullmatch(v.strip()):
                return self._tag("PERSON", v)
            if re.search(r"(?:^|[._-])secret$", key, re.I) and re.fullmatch(r"(?=\D*\d)[\w+=]{6,}", v):
                return self._tag("SECRET", v)
            if _PERSON_KEY.search(key) and v and "@" not in v:
                return self._tag("PERSON", v)
            if SENSITIVE_KEY.search(key) and v and not v.startswith(("projects/", "<")):
                return self._tag("SECRET", v)
            return self.text(v)
        return v
