---
name: audience
description: Builds a one-page audience card from product-market-fit findings: who the buyer is, the jobs they hire the product for, their pains in their own quoted words with source links, objections, buying triggers, awareness stage and hook angles. Use after PMF research and before a brief, a plan or any script, when the user asks who the audience is, what they care about, how they talk, or what would make them stop scrolling.
pillars: [entities]
---

# audience

The card every later stage writes from. It holds what the buyer said and did, not what we wish they thought.

Input: the finding files in `<campaign>/pmf/findings/` from `pmf-research`. Output: `<campaign>/audience.md`. Layout: [campaign contract](../campaign/references/contract.md).

## Steps

1. Read the newest finding per collector, and nothing else. If a collector has no finding, stop and say which.
2. Fill the sections of `audience.md` (the template is already there). Keep the whole card under 6,000 bytes.
3. Run `python3 ../campaign/scripts/campaign.py audience check --campaign <dir>` and fix what it names.

## The sections

| Section | Holds |
|---|---|
| Who | One buyer in one line: role, situation, what they use today. A second segment goes on a watchlist line, not into the card. |
| Jobs | Two to four jobs, as "When ..., I want ..., so I can ...". Functional first, then the emotional and social job. |
| Pains in their words | At least three bullets. Each is a word-for-word quote in quotation marks, then its source link. No paraphrase. |
| Objections | What stops them, in order of how often it shows up, each with the proof that answers it or "no proof yet". |
| Triggers | The moment that makes them look for a fix: an event, a deadline, a bad day. |
| Awareness | One of unaware, problem aware, solution aware, product aware, most aware, with the evidence for the pick. |
| Hook angles | Three to five angles, each tied to one pain or trigger above and to one mechanism below. |

## Mechanisms for hook angles

Pick the one the evidence supports. Name it beside the angle.

- **Loss:** what they lose each day they wait. Use when the pain quotes are about waste or regret.
- **Identity:** who they become, or refuse to be. Use when quotes are about how they see themselves.
- **Curiosity gap:** a specific open question they cannot answer yet. Use when they are problem aware.
- **Proof by peers:** people like them already did it. Use only with a real, sourced number or name.
- **Effort contrast:** the old way against the new way. Use when the workaround is tedious.
- **Specificity:** an exact number, time or step. Use when a fact in the findings is surprising on its own.

## Rules

- Nothing enters the card that is not in a finding. A gap is written as "not found yet", never filled with a guess.
- Quotes keep their spelling, slang and language. Do not translate them or tidy them.
- Do not write a persona with a name, an age and hobbies. Write the situation and the words.
- A health, money or legal claim in a quote is still a claim: mark it and keep it out of hook angles until there is proof.
