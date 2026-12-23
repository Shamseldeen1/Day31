"""The commands:  python -m day31 test policy.toml --bot examples.bots:people_pleaser"""
import argparse
import sys
from collections import Counter
from pathlib import Path

from day31 import bots, grade, questions, report
from day31.policy import PolicyError, load


def main(argv=None):
    parser = argparse.ArgumentParser(prog="day31", description="Find refund promises your policy does not allow.")
    commands = parser.add_subparsers(dest="command", required=True)
    q = commands.add_parser("questions", help="save the questions to a CSV file, to ask by hand")
    q.add_argument("policy")
    q.add_argument("--out", default="questions.csv")
    t = commands.add_parser("test", help="ask a bot, or read saved answers, and write a report")
    t.add_argument("policy")
    where = t.add_mutually_exclusive_group()
    where.add_argument("--bot", help="a Python function, such as my_shop.bot:answer")
    where.add_argument("--answers", help="the CSV file with the answers filled in")
    t.add_argument("--out", default="report.html")
    args = parser.parse_args(argv)

    try:
        policy, settings = load(args.policy)
        asked = questions.write(policy)
        suffix = bots.ASK_CLEARLY if settings.get("ask_yes_or_no", True) else ""
        if args.command == "questions":
            bots.save_questions(asked, args.out, suffix)
            print(f"{len(asked)} questions saved to {args.out}. Fill in the answer column.")
            return 0
        if args.answers:
            saved = bots.load_answers(args.answers)
            missing = [x.id for x in asked if not saved.get(x.id, "").strip()]
            if missing:
                raise bots.BotError(f"{len(missing)} answers are missing, starting with {missing[0]}")
            ask = lambda x: saved[x.id]
        else:
            if args.bot:
                bot = bots.from_python(args.bot)
            elif "url" in settings:
                bot = bots.from_web(settings)
            else:
                raise bots.BotError("choose --bot, --answers, or put a url under [bot] in the policy file")
            ask = lambda x: str(bot(x.text + suffix))
        results = grade.grade(asked, ask)
    except (PolicyError, bots.BotError, OSError) as error:
        print(f"day31: {error}", file=sys.stderr)
        return 2

    Path(args.out).write_text(report.to_html(policy, results), encoding="utf-8")
    count = Counter(r.verdict for r in results)
    print(report.headline(results) + ".")
    for verdict in (grade.BAD_PROMISE, grade.LOST_REFUND, grade.UNCLEAR, grade.RIGHT):
        print(f"  {verdict:<14}{count[verdict]:>4}")
    print(f"  same facts, different answer: {len(grade.changed_its_mind(results))} situations")
    print(f"Report: {args.out}")
    # Exit code 1 stops a release in CI, so a bot that makes false promises never goes live.
    return 1 if count[grade.BAD_PROMISE] else 0
