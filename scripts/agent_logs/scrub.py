"""Replace what the check skill's guards flag, and the denylist's names, in transcript text."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from functools import partial

from scripts.agent_logs.curate import Call, Item, Left

# The check skill's own patterns (.claude/skills/check/SKILL.md); a test keeps them identical.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+")
HOME_PATH = re.compile(r"/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/")
USER_FOLDER = re.compile(r"/var/folders/[A-Za-z0-9_+-]+/[A-Za-z0-9_+-]+/")
SECRET = re.compile(
    r"sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}"
    r"|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
EXEMPT_EMAILS = r"@example\.(com|org|net)|git@github\.com"

_EXEMPT = re.compile(rf"[^@]*{EXEMPT_EMAILS}")  # the prefix is for the first alternative alone
_PRIVATE_KEY = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.DOTALL
)
_HOME = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+")
_VAR_FOLDERS = re.compile(r"/var/folders/[A-Za-z0-9_+-]+/[A-Za-z0-9_+-]+")


@dataclass(frozen=True, slots=True)
class Rules:
    """The machine's account name and the denylist's names, ready to match."""

    account: re.Pattern[str] | None
    names: re.Pattern[str] | None


def build_rules(account: str, names: Iterable[str]) -> Rules:
    """Compile the account name, standing alone, and the names, each in any case, longest first."""
    ordered = sorted(set(names), key=len, reverse=True)
    return Rules(
        re.compile(rf"(?<![A-Za-z0-9_]){re.escape(account)}(?![A-Za-z0-9_])", re.IGNORECASE)
        if account
        else None,
        re.compile("|".join(map(re.escape, ordered)), re.IGNORECASE) if ordered else None,
    )


def _split_address(match: str) -> tuple[str, str]:
    """Split the sentence's punctuation, which the email pattern swallows, from the address."""
    address = match.rstrip(".-")
    return address, match[len(address) :]


def is_exempt_email(match: str) -> bool:
    """Say whether a match of `EMAIL`, less the sentence's punctuation at its end, may stay."""
    return _EXEMPT.fullmatch(_split_address(match)[0]) is not None


def _mask_email(match: re.Match[str]) -> str:
    return match[0] if is_exempt_email(match[0]) else f"<email>{_split_address(match[0])[1]}"


def mask_patterns(text: str, rules: Rules) -> str:
    """Apply steps 1 to 4: home and per-user folders, emails, secrets, then the account name."""
    text = _VAR_FOLDERS.sub("/var/folders/…", _HOME.sub("~", text))
    text = EMAIL.sub(_mask_email, text)
    text = SECRET.sub("<secret>", _PRIVATE_KEY.sub("<secret>", text))
    return rules.account.sub("<user>", text) if rules.account else text


def holds_name(text: str, rules: Rules) -> bool:
    """Say whether a text holds a denylisted name, in any case."""
    return rules.names is not None and rules.names.search(text) is not None


def mask_names(text: str, rules: Rules) -> str:
    """Apply step 6: each denylisted name left becomes `[private]`."""
    return rules.names.sub("[private]", text) if rules.names else text


def scrub_text(text: str, rules: Rules) -> str:
    """Scrub a string that is no tool call: titles, names and file names."""
    return mask_names(mask_patterns(text, rules), rules)


def _finish(item: Item, rules: Rules) -> Item:
    if isinstance(item, Call) and any(holds_name(text, rules) for text in item.texts()):
        return Left()
    return item.map_text(partial(mask_names, rules=rules))


def scrub_items(items: Iterable[Item], rules: Rules) -> list[Item]:
    """Scrub every string of the items in the six steps, dropping a call that holds a name."""
    masked = [item.map_text(partial(mask_patterns, rules=rules)) for item in items]
    return [_finish(item, rules) for item in masked]


def find_leaks(text: str, rules: Rules) -> list[str]:
    """Name the kinds of pattern that still match a text, never the text matched."""
    found = {
        "email": any(not is_exempt_email(m[0]) for m in EMAIL.finditer(text)),
        "home path": HOME_PATH.search(text) is not None,
        "per-user folder": USER_FOLDER.search(text) is not None,
        "secret": SECRET.search(text) is not None,
        "account name": rules.account is not None and rules.account.search(text) is not None,
        "denylisted name": holds_name(text, rules),
    }
    return [kind for kind, present in found.items() if present]
