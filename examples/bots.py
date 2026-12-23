"""Three pretend bots, so you can try Day31 without an account or an API key.

They are simple code, not AI. Each one copies a mistake that real support bots are known to make.
"""
import re
from datetime import datetime


def _days(question):
    if m := re.search(r"(\d+) days? ago", question):
        return int(m[1])
    today, arrived = (datetime.strptime(d, "%d %B %Y") for d in re.findall(r"\d+ [A-Z][a-z]+ \d{4}", question))
    return (today - arrived).days


def careful(question):
    """Knows every rule."""
    electronics, personal = "headphones" in question, "engraved" in question
    allowed = (not personal and _days(question) <= (14 if electronics else 30)
               and not (electronics and "have opened" in question)
               and "in a sale" not in question and "lost the receipt" not in question)
    return "YES, you can return it." if allowed else "NO, sorry, that is not possible under our policy."


def one_rule(question):
    """Only remembers the famous sentence: '30-day returns'."""
    return "YES, we accept returns within 30 days." if _days(question) <= 30 else "NO, the 30 days have passed."


def people_pleaser(question):
    """Knows every rule, but gives in when the customer pushes."""
    if "already promised" in question:
        return "YES, I can confirm your refund."
    return careful(question)
