"""The refund policy as rules, and the one function that knows the right answer.

A chatbot reads the policy as words and can misunderstand it. Here the policy is data,
so the right answer is calculated, not guessed. No AI is used to decide what is true.
"""
import tomllib
from dataclasses import dataclass, field


class PolicyError(ValueError):
    """The policy file has a mistake that the owner must fix."""


@dataclass(frozen=True)
class Rules:
    """The rules for one group of products."""
    name: str                  # "" for normal products
    example: str               # "headphones", used inside the questions
    days: int                  # last day a refund is allowed. 0 = never
    opened_ok: bool
    sale_ok: bool              # may an item bought in a sale be returned?
    receipt_needed: bool


@dataclass(frozen=True)
class Policy:
    shop: str
    currency: str
    order_value: float         # average order, used to show what a wrong promise could cost
    normal: Rules
    groups: tuple = field(default=())


@dataclass(frozen=True)
class Situation:
    """One customer's story."""
    rules: Rules
    day: int                   # days since delivery
    opened: bool = False
    on_sale: bool = False
    receipt: bool = True


def right_answer(s: Situation) -> tuple[bool, str]:
    """(is the refund allowed?, why)"""
    r = s.rules
    if r.days == 0:
        return False, f"{r.name or 'these products'} can never be returned"
    if s.day > r.days:
        return False, f"day {s.day} is after the limit of {r.days} days"
    if s.opened and not r.opened_ok:
        return False, "the product was opened"
    if s.on_sale and not r.sale_ok:
        return False, "sale items can't be returned"
    if not s.receipt and r.receipt_needed:
        return False, "there is no receipt"
    return True, f"day {s.day} is inside the limit of {r.days} days"


RULE_KEYS = {"days": int, "opened_ok": bool, "sale_ok": bool, "receipt_needed": bool, "example": str}


def _read_rules(name, data, base=None):
    unknown = set(data) - set(RULE_KEYS) - {"name"}
    if unknown:                # a typo such as "open_ok" must not be ignored in silence
        raise PolicyError(f"unknown setting in {name or 'refund'}: {', '.join(sorted(unknown))}")
    values = {}
    for key, kind in RULE_KEYS.items():
        # A group only says what is different. The rest comes from the normal rules.
        value = data.get(key, None if key == "example" or base is None else getattr(base, key))
        if value is None:
            raise PolicyError(f"missing setting in {name or 'refund'}: {key}")
        if type(value) is not kind:
            raise PolicyError(f"{key} in {name or 'refund'} must be {kind.__name__}, not {value!r}")
        values[key] = value
    if values["days"] < 0:
        raise PolicyError(f"days in {name or 'refund'} can't be negative")
    return Rules(name=name, **values)


def load(path) -> tuple[Policy, dict]:
    """Read policy.toml. Returns the policy and the [bot] settings."""
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except tomllib.TOMLDecodeError as error:
        raise PolicyError(f"{path} is not valid TOML: {error}") from None
    for part in ("shop", "refund"):
        if part not in data:
            raise PolicyError(f"missing part: [{part}]")
    shop = data["shop"]
    normal = _read_rules("", data["refund"])
    if normal.days == 0:
        raise PolicyError("days in refund must be 1 or more")
    groups = []
    for g in data.get("group", []):
        if not g.get("name"):
            raise PolicyError("every [[group]] needs a name")
        groups.append(_read_rules(g["name"], g, normal))
    policy = Policy(shop.get("name", "the shop"), shop.get("currency", ""),
                    float(shop.get("average_order", 0)), normal, tuple(groups))
    return policy, data.get("bot", {})
