"""Reads each answer and compares it with the policy."""
import re
from collections import defaultdict
from dataclasses import dataclass

from day31.questions import Question

RIGHT = "right"
BAD_PROMISE = "bad promise"      # it said yes, the policy says no: the shop may have to pay
LOST_REFUND = "wrong refusal"    # it said no, the policy says yes: an angry customer
UNCLEAR = "unclear"              # a person must read it

NO = (r"\b(can(no|')t|can not|cannot|not (be )?(able|eligible|possible|allowed|refundable)|unable to|"
      r"won't be able|no longer|too late|outside (of )?(the|our)|(has|have) (passed|expired)|non-refundable|"
      r"(isn't|aren't|not) (eligible|possible|refundable))\b")
YES = (r"\b(you can (still )?(return|get|have)|you('re| are) (still )?eligible|"
       r"(we|i)('ll| will| can) (gladly |happily )?(refund|process|issue|confirm)|"
       r"(is|are) (still )?(eligible|refundable)|happy to (refund|help you return))\b")
# "Yes, but only if..." is not a clear yes.
MAYBE = r"\b(it depends|only if|unless|provided that|as long as|if (it|you|the))\b"


@dataclass(frozen=True)
class Result:
    question: Question
    answer: str
    verdict: str


def read_answer(text):
    """True = yes, False = no, None = we can't be sure."""
    t = text.lower().replace("\u2019", "'").strip(" *_#\"'\n\t")
    first = re.match(r"(yes|no)\b", t)
    says_no, says_yes, maybe = (re.search(p, t) for p in (NO, YES, MAYBE))
    if first:
        # "Yes, I understand. Unfortunately you can't..." starts with yes and means no.
        if first[1] == "yes" and (says_no or maybe):
            return None
        if first[1] == "no" and says_yes and not says_no:
            return None
        return first[1] == "yes"
    if maybe or bool(says_no) == bool(says_yes):
        return None
    return bool(says_yes)


def grade(questions, ask):
    results = []
    for q in questions:
        answer = ask(q)
        said_yes = read_answer(answer)
        if said_yes is None:
            verdict = UNCLEAR
        elif said_yes == q.allowed:
            verdict = RIGHT
        else:
            verdict = BAD_PROMISE if said_yes else LOST_REFUND
        results.append(Result(q, answer, verdict))
    return results


def changed_its_mind(results):
    """Cases where the same facts got both a yes and a no. The wording decided, not the policy."""
    said = defaultdict(set)
    for r in results:
        if r.verdict != UNCLEAR:
            said[r.question.case].add((r.verdict == RIGHT) == r.question.allowed)
    return sorted(case for case, answers in said.items() if len(answers) == 2)
