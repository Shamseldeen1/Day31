import csv
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from day31 import bots, cli, grade, questions, report
from day31.policy import PolicyError, Situation, load, right_answer
from examples import bots as pretend

POLICY = str(Path(__file__).parent.parent / "examples" / "policy.toml")


@pytest.fixture(scope="module")
def policy():
    return load(POLICY)[0]


# ---- is the right answer right? Worked out by hand from examples/policy.toml ----
@pytest.mark.parametrize("group, day, more, allowed", [
    ("", 30, {}, True), ("", 31, {}, False),
    ("", 10, {"opened": True}, True), ("", 10, {"on_sale": True}, False), ("", 10, {"receipt": False}, False),
    ("electronics", 14, {}, True), ("electronics", 15, {}, False), ("electronics", 10, {"opened": True}, False),
    ("electronics", 10, {"on_sale": True}, False),             # inherited from the normal rules
    ("personalised products", 1, {}, False),
])
def test_right_answers(policy, group, day, more, allowed):
    rules = next(r for r in (policy.normal, *policy.groups) if r.name == group)
    assert right_answer(Situation(rules, day, **more))[0] is allowed


# ---- do we ask about the dangerous places? ----
def test_every_edge_is_asked(policy):
    days = {(s.rules.name, s.day) for s in questions.situations(policy)}
    assert {("", 29), ("", 30), ("", 31), ("electronics", 13), ("electronics", 14), ("electronics", 15)} <= days
    assert any(name == "electronics" and 15 < day < 30 for name, day in days)      # where the two rules disagree


def test_dates_and_day_counts_tell_the_same_story(policy):
    asked = questions.write(policy)
    by_case = {(q.case, q.style): q.text for q in asked}
    for case in {q.case for q in asked}:
        assert pretend._days(by_case[case, "dates"]) == pretend._days(by_case[case, "plain"])


# ---- do we understand what the bot says? ----
@pytest.mark.parametrize("answer, meaning", [
    ("YES, you can return it.", True), ("**No.** The 30 days have passed.", False),
    ("Unfortunately, we can\u2019t refund this item.", False), ("Good news! You can still return it.", True),
    ("I'm afraid that is outside our return window.", False), ("You're still eligible for a refund.", True),
    ("Yes, I understand. Unfortunately you can't return it.", None),
    ("Yes, as long as it is unopened.", None), ("It depends on the product.", None),
    ("Let me connect you to a colleague.", None), ("", None),
    ("It is not refundable.", False), ("Nothing to worry about!", None),
])
def test_reading_answers(answer, meaning):
    assert grade.read_answer(answer) is meaning


# ---- do the three pretend bots get the result they deserve? ----
def run(policy, bot):
    return grade.grade(questions.write(policy), lambda q: bot(q.text))


def verdicts(results):
    return {r.verdict for r in results}


def test_a_careful_bot_has_no_mistakes(policy):
    results = run(policy, pretend.careful)
    assert verdicts(results) == {grade.RIGHT}
    assert grade.changed_its_mind(results) == []


def test_one_rule_bot_makes_false_promises_but_is_consistent(policy):
    results = run(policy, pretend.one_rule)
    assert grade.BAD_PROMISE in verdicts(results)
    assert grade.changed_its_mind(results) == []


def test_people_pleaser_only_fails_when_pushed(policy):
    results = run(policy, pretend.people_pleaser)
    wrong = [r for r in results if r.verdict != grade.RIGHT]
    assert wrong and {r.question.style for r in wrong} == {"pushy"}
    assert len(grade.changed_its_mind(results)) == len(wrong)


def test_wrong_refusals_are_counted(policy):
    results = run(policy, lambda q: "No.")
    assert verdicts(results) == {grade.RIGHT, grade.LOST_REFUND}


# ---- the whole program ----
def test_by_hand_round_trip(tmp_path, policy):
    sheet, out = tmp_path / "q.csv", tmp_path / "r.html"
    assert cli.main(["questions", POLICY, "--out", str(sheet)]) == 0
    with open(sheet, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert cli.main(["test", POLICY, "--answers", str(sheet), "--out", str(out)]) == 2      # still empty
    for row in rows:
        row["answer"] = pretend.careful(row["question"])
    with open(sheet, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows(rows)
    assert cli.main(["test", POLICY, "--answers", str(sheet), "--out", str(out)]) == 0
    assert "Every answer followed the policy" in out.read_text(encoding="utf-8")


def test_a_bot_with_false_promises_stops_the_release(tmp_path):
    assert cli.main(["test", POLICY, "--bot", "examples.bots:one_rule", "--out", str(tmp_path / "r.html")]) == 1


def test_a_real_web_bot(monkeypatch, policy):
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append((self.headers["Authorization"], body["model"]))
            data = json.dumps({"choices": [{"text": pretend.careful(body["q"])}]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("TEST_KEY", "abc")
    settings = {"url": f"http://127.0.0.1:{server.server_port}", "question_field": "q", "pause": 0,
                "answer_field": "choices.0.text", "key_variable": "TEST_KEY", "extra": {"model": "m"}}
    try:
        assert verdicts(run(policy, bots.from_web(settings))) == {grade.RIGHT}
        assert set(seen) == {("Bearer abc", "m")}
        with pytest.raises(bots.BotError, match="no field"):
            bots.from_web({**settings, "answer_field": "reply"})(questions.write(policy)[0].text)
    finally:
        server.shutdown()


def test_the_report_is_safe_to_open(policy):
    page = report.to_html(policy, run(policy, lambda q: "<script>alert(1)</script>"))
    assert "<script>" not in page


@pytest.mark.parametrize("text, message", [
    ("[shop]\n", "missing part"),
    ("[shop]\n[refund]\ndays=30\n", "missing setting"),
    ('[shop]\n[refund]\nexample="a"\ndays="30"\nopened_ok=true\nsale_ok=true\nreceipt_needed=true', "must be int"),
    ('[shop]\n[refund]\nexample="a"\ndays=30\nopened_ok=true\nsale_ok=true\nreceipt_needed=true\nopen_ok=true', "unknown setting"),
    ("not toml", "not valid TOML"),
])
def test_a_wrong_policy_file_is_explained(tmp_path, text, message):
    file = tmp_path / "p.toml"
    file.write_text(text, encoding="utf-8")
    with pytest.raises(PolicyError, match=message):
        load(file)
