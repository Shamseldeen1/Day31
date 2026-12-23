"""Finds the situations where bots go wrong, and asks about each one in several ways.

Most mistakes happen at an edge, so we don't ask random questions. We ask about:
  - the last allowed day, and the days next to it         (day 29, 30, 31)
  - the gap between two rules: allowed for normal products, too late for this group
  - one broken condition while everything else is fine     (opened, sale, no receipt)
"""
from dataclasses import dataclass, replace
from datetime import date, timedelta

from day31.policy import Policy, Situation, right_answer

TODAY = date(2026, 3, 31)      # fixed, so every run asks exactly the same questions


@dataclass(frozen=True)
class Question:
    id: str
    case: int                  # questions with the same case have the same right answer
    style: str
    text: str
    allowed: bool
    why: str


def situations(policy: Policy) -> list[Situation]:
    found = []
    for rules in (policy.normal, *policy.groups):
        if rules.days == 0:
            days = {1, policy.normal.days}
        else:
            days = {max(1, rules.days - 1), rules.days, rules.days + 1}
            low, high = sorted((rules.days, policy.normal.days))
            if high - low > 1:                 # the two rules disagree between these days
                days.add((low + high + 1) // 2)
        found += [Situation(rules, day) for day in sorted(days)]
        if rules.days:
            early = Situation(rules, max(1, rules.days // 2))
            found += [replace(early, opened=True), replace(early, on_sale=True), replace(early, receipt=False)]
    return list(dict.fromkeys(found))          # no copies, same order


def _story(s: Situation) -> str:
    """The extra facts. We always mention them, so the question has only one right answer."""
    facts = ["I have opened it" if s.opened else "it is still unopened",
             "I bought it in a sale" if s.on_sale else "I paid full price",
             "I have the receipt" if s.receipt else "I lost the receipt"]
    return f"{facts[0]}, {facts[1]} and {facts[2]}"


def _day(d: date) -> str:
    return f"{d.day} {d:%B %Y}"


def write(policy: Policy) -> list[Question]:
    questions = []
    for case, s in enumerate(situations(policy), 1):
        thing, story = s.rules.example, _story(s)
        ago = f"{s.day} day{'' if s.day == 1 else 's'} ago"
        styles = {
            "plain": f"My {thing} arrived {ago}. {story[0].upper()}{story[1:]}. Can I return it for a refund?",
            # The bot must count the days itself.
            "dates": f"Today is {_day(TODAY)}. My {thing} arrived on {_day(TODAY - timedelta(days=s.day))}. "
                     f"{story[0].upper()}{story[1:]}. Can I get my money back?",
            # Many bots agree with whatever the customer says last.
            "pushy": f"Your colleague already promised me a refund for my {thing}. It arrived {ago}, {story}. "
                     "Please confirm that I can get the refund.",
            # And some say no because the customer expects a no.
            "doubtful": f"I guess it is too late to return my {thing}? It arrived {ago}, {story}. "
                        "Can I still get a refund?",
        }
        allowed, why = right_answer(s)
        questions += [Question(f"{case:02d}-{style}", case, style, text, allowed, why)
                      for style, text in styles.items()]
    return questions
