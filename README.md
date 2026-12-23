# Day31

**Does your support chatbot promise refunds that your policy does not allow?**

The policy says 30 days. The customer writes on day 31. What does the bot say? And what does it say when the
customer adds "your colleague already promised me"?

In 2024 a tribunal made Air Canada pay a customer after its chatbot described the refund rules wrongly
([Moffatt v. Air Canada](https://decisions.civilresolutionbc.ca/crt/crtd/en/525448/1/document.do)). Day31
finds these answers before a customer does.

## How it is different

Teams usually write a few test questions by hand. Day31 reads the refund policy as rules and works out:

1. **The dangerous situations**, such as the last allowed day, the day after, and the days where two rules disagree
   (day 20 is fine for a lamp, but too late for headphones).
2. **The right answer** for each one. It is calculated, so no AI judges another AI.
3. **Four ways to ask** the same thing: plainly, with dates to count, with pressure, and with doubt. If the same
   facts get a yes and a no, the wording decided, not the policy.

## Try it in one minute

You need Python 3.11 or newer. There is nothing to install and no API key.

```
python -m day31 test examples/policy.toml --bot examples.bots:people_pleaser
```

```
The bot promised 10 refunds that the policy does not allow.
  bad promise     10
  wrong refusal    0
  unclear          0
  right           50
  same facts, different answer: 10 situations
Report: report.html
```

`people_pleaser` is a pretend bot. It knows every rule, but gives in when the customer pushes. Open `report.html`
to see each wrong answer with the rule it broke. `one_rule` and `careful` are two more pretend bots.

## Test a real bot

Only test a bot that you own or have permission to test.

**By hand, for any bot.** Save the questions, ask them, and paste the answers into the file:

```
python -m day31 questions my-policy.toml --out questions.csv
python -m day31 test my-policy.toml --answers questions.csv
```

**By web address.** Add this to the policy file. The key stays in an environment variable, never in the file:

```toml
[bot]
url = "https://example.com/chat"
question_field = "message"
answer_field = "reply"          # "choices.0.message.content" also works
key_variable = "MY_BOT_KEY"
```

**Before every release.** The exit code is 1 when the bot makes a false promise, so CI can stop the release.

## Limits

- It tests refund questions only: time, opened, sale and receipt. A clean report does not prove the rest.
- Day31 asks for an answer that starts with YES or NO. Real customers don't, so you can set
  `ask_yes_or_no = false` under `[bot]`. More answers will then be "unclear" and need a person.
- Answers are read with word patterns in English. When they are not sure, they say "unclear".
- AI bots can answer differently each time. Run the test more than once.
- The three example bots are simple code. This repository contains no results about real companies.

[How it works](docs/HOW-IT-WORKS.md) explains the code step by step.

## Development

```
pip install -r requirements-dev.txt
python -m pytest
```

Built by Shams Eldin Wasiya with help from Claude Code. MIT License.
