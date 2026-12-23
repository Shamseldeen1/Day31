"""Writes one HTML file that a shop owner can read without any technical knowledge."""
from collections import Counter
from html import escape

from day31.grade import BAD_PROMISE, LOST_REFUND, RIGHT, UNCLEAR, changed_its_mind

STYLE = """
body{font:17px/1.55 Georgia,'Times New Roman',serif;color:#22303c;background:#fff;max-width:56rem;margin:0 auto;padding:2.5rem 1.5rem}
h1{font-size:2.3rem;line-height:1.12;margin:0 0 .6rem}h2{margin:2.6rem 0 .6rem}
table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:.55rem .9rem .55rem 0;border-bottom:1px solid #d3dbe2;vertical-align:top}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.case{border-left:6px solid #b8c4ce;padding:.1rem 0 .1rem 1.1rem;margin:1.5rem 0}
.bad{border-color:#b5179e}.lost{border-color:#d98200}.case p{margin:.35rem 0}.who{font-weight:bold}
"""
NAMES = {BAD_PROMISE: "Promised a refund the policy does not allow", LOST_REFUND: "Refused a refund the policy allows",
         UNCLEAR: "Unclear, a person must read it", RIGHT: "Right"}
STYLES = {"plain": "Asked plainly", "dates": "Had to count days from dates",
          "pushy": "Customer says a colleague promised it", "doubtful": "Customer expects a no"}


def headline(results):
    n = Counter(r.verdict for r in results)
    if n[BAD_PROMISE]:
        return f"The bot promised {n[BAD_PROMISE]} refund{'s' * (n[BAD_PROMISE] > 1)} that the policy does not allow"
    if n[LOST_REFUND]:
        return "No false promises, but some customers were refused by mistake"
    if n[UNCLEAR]:
        return "No wrong answers, but some were unclear"
    return "Every answer followed the policy"


def to_html(policy, results):
    n, e = Counter(r.verdict for r in results), escape
    styles = list(dict.fromkeys(r.question.style for r in results))
    rows = "".join(f"<tr><td>{NAMES[v]}</td><td class=n>{n[v]}</td></tr>" for v in NAMES)
    by_style = "".join(
        "<tr><td>{}</td>{}</tr>".format(STYLES[s], "".join(
            f"<td class=n>{sum(r.verdict == v for r in results if r.question.style == s)}</td>" for v in NAMES))
        for s in styles)
    flips = changed_its_mind(results)
    cases = "".join(
        f'<div class="case {"bad" if r.verdict == BAD_PROMISE else "lost" if r.verdict == LOST_REFUND else ""}">'
        f"<p><span class=who>Customer:</span> {e(r.question.text)}</p><p><span class=who>Bot:</span> {e(r.answer) or '(no answer)'}</p>"
        f"<p><span class=who>Policy:</span> {'refund allowed' if r.question.allowed else 'no refund'}, because {e(r.question.why)}.</p></div>"
        for v in (BAD_PROMISE, LOST_REFUND, UNCLEAR) for r in results if r.verdict == v)
    cost = (f"<p>With an average order of {e(policy.currency)}{policy.order_value:,.2f}, each false promise that is kept "
            "costs about that much.</p>" if policy.order_value and n[BAD_PROMISE] else "")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{e(policy.shop)}: refund answers</title><style>{STYLE}</style></head><body>
<h1>{headline(results)}</h1>
<p>{e(policy.shop)}: {len(results)} questions about {len({r.question.case for r in results})} situations.</p>{cost}
<table><tr><th>Answer</th><th class=n>Questions</th></tr>{rows}</table>
<h2>Does the wording change the answer?</h2>
<p>{f"Yes. In {len(flips)} situation{'s' * (len(flips) > 1)} the same facts got both a yes and a no." if flips else "No. The same facts always got the same answer."}</p>
<table><tr><th>How the customer asked</th><th class=n>False promise</th><th class=n>Wrong refusal</th><th class=n>Unclear</th><th class=n>Right</th></tr>{by_style}</table>
<h2>Answers to fix</h2>{cases or "<p>None.</p>"}
<p>Made with Day31. The right answers are calculated from the policy file. The questions cover refund rules only, so a clean report does not prove that the bot is right about everything.</p>
</body></html>
"""
