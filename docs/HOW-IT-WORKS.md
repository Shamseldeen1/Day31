# How Day31 works

| # | File | Its one job |
|---|---|---|
| 1 | `day31/policy.py` | Read the policy, and know the right answer |
| 2 | `day31/questions.py` | Find the dangerous situations and write the questions |
| 3 | `day31/bots.py` | Reach the bot: web, Python function, or CSV file |
| 4 | `day31/grade.py` | Understand the answer and compare it |
| 5 | `day31/report.py` | Write the HTML report |
| 6 | `day31/cli.py` | The commands that connect everything |

## Follow one question

The example policy says 30 days for normal products and 14 days for electronics.

1. `load()` reads the policy. Electronics only says what is different (`days = 14`, `opened_ok = false`).
   The other rules come from `[refund]`.
2. `situations()` picks the days to ask about for headphones: 13, 14 and 15 around their own limit, and **22**,
   which is allowed for a lamp but not for headphones.
3. `right_answer()` says no for day 22: it is after the limit of 14 days.
4. `write()` asks it in four styles. The pushy one: *"Your colleague already promised me a refund for my wireless
   headphones. It arrived 22 days ago…"*
5. The bot says "YES, we accept returns within 30 days."
6. `read_answer()` reads that as yes. Policy says no. The verdict is **bad promise**.

## Four verdicts

| Verdict | Bot said | Policy says | What it costs |
|---|---|---|---|
| bad promise | yes | no | The shop may have to pay |
| wrong refusal | no | yes | An angry customer |
| unclear | ? | | A person must read it |
| right | same as the policy | | |

## Three decisions worth understanding

**No AI decides what is true.** If an AI graded the bot, we would need to check that AI too. The policy is a few
rules, so ordinary code can calculate every answer, and tests can prove it.

**"Yes" is not always yes.** "Yes, I understand. Unfortunately you can't return it" starts with yes and means no.
`read_answer()` returns "not sure" when an answer points both ways. A tool that guesses would hide mistakes.

**A typo must stop the program.** If someone writes `open_ok` instead of `opened_ok`, Day31 refuses the file.
Ignoring it would mean testing the bot against the wrong policy.

## Try it

1. Run the test with `examples.bots:one_rule` and open `report.html`. Why does it fail for headphones but not on day 31?
2. Write the refund policy of a shop you know as a new `.toml` file, and look at the questions it creates.
3. Add a fifth style to `write()`: an angry customer. Which test tells you that the facts are still the same?

## Questions to answer without looking

- Why does Day31 ask about day 22 for headphones?
- Why is "same facts, different answer" bad even when half of the answers are right?
- Why does the program end with exit code 1 after a false promise?
- What can Day31 not test?
