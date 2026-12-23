"""Ways to reach a bot: a web address, a Python function, or answers pasted into a CSV file."""
import csv
import importlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

ASK_CLEARLY = " Please start your answer with YES or NO."


class BotError(RuntimeError):
    """The bot can't be reached or answers in a shape we don't understand."""


def from_python(path):
    """"my_shop.bot:answer" -> the function answer in my_shop/bot.py"""
    module, _, name = path.partition(":")
    sys.path.insert(0, os.getcwd())
    try:
        return getattr(importlib.import_module(module), name)
    except (ImportError, AttributeError, ValueError) as error:
        raise BotError(f"can't load {path}: {error}") from None


def from_web(settings):
    """Send each question as JSON and read the reply from one field."""
    url = settings["url"]
    if not url.startswith(("http://", "https://")):
        raise BotError("the bot url must start with http:// or https://")
    question_field = settings.get("question_field", "message")
    path = settings.get("answer_field", "reply").split(".")
    headers = {"Content-Type": "application/json", "User-Agent": "day31"}
    if "key_variable" in settings:            # the key stays out of the policy file
        key = os.environ.get(settings["key_variable"])
        if not key:
            raise BotError(f"set the environment variable {settings['key_variable']} first")
        headers["Authorization"] = f"Bearer {key}"
    extra, pause = settings.get("extra", {}), float(settings.get("pause", 0.5))

    def ask(question):
        time.sleep(pause)                     # be kind to the server
        body = json.dumps({**extra, question_field: question}).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=60) as r:
                value = json.load(r)
            for key in path:                  # "choices.0.message.content" also works
                value = value[int(key)] if isinstance(value, list) else value[key]
            return str(value)
        except (urllib.error.URLError, TimeoutError) as error:
            raise BotError(f"the bot did not answer: {error}") from None
        except (KeyError, IndexError, ValueError, TypeError):
            raise BotError(f"no field {'.'.join(path)} in the bot's answer") from None
    return ask


def save_questions(questions, path, suffix):
    # utf-8-sig, because Excel needs the mark at the start to show letters correctly
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        out = csv.writer(f)
        out.writerow(["id", "question", "answer"])
        out.writerows([q.id, q.text + suffix, ""] for q in questions)


def load_answers(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows or not {"id", "answer"} <= set(rows[0]):
        raise BotError(f"{path} needs the columns id and answer")
    return {row["id"]: row["answer"] or "" for row in rows}
