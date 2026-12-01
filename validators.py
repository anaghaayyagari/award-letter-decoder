"""Deterministic safety checks. No AI involved: these run on whatever the model extracted.

The AI reads the letter; plain Python does the math and decides whether a human must look.
"""
import re
from datetime import date

FREE_WORDS = ("grant", "scholarship", "waiver", "pell")      # names we trust as free money
LOAN_WORDS = ("loan", "plus", "borrow", "advance", "credit")  # names that must never be called free
REPAY_WORDS = ("repay", "repaid", "repayment", "pay back", "paid back", "promissory")
VALID_CATEGORIES = {"grant", "scholarship", "loan", "work_study", "other"}


def _has(text, words):
    t = text.lower()
    return any(w in t for w in words)


def check_extraction(ex, letter_text, today=None):
    """Return (problems, warnings, facts).

    problems  -> stop and send to a human at the Financial Aid office
    warnings  -> show to the student, still safe to explain
    facts     -> numbers computed in code, the only numbers the explanation may use
    """
    today = today or date.today()
    problems, warnings = [], []
    items = ex.get("items") or []
    if not items:
        problems.append("No aid items were extracted.")

    free, repay, work, unconfirmed = 0, 0, 0, []
    for it in items:
        name, cat, amt = str(it.get("name", "")), it.get("category"), it.get("amount_usd")
        if cat not in VALID_CATEGORIES:
            problems.append(f"'{name}': unknown category {cat!r}.")
            continue
        if not isinstance(amt, (int, float)) or amt < 0:
            problems.append(f"'{name}': amount {amt!r} is not a valid dollar amount.")
            continue
        # V1: a loan-sounding name can never be counted as free money
        if cat in ("grant", "scholarship") and _has(name, LOAN_WORDS):
            problems.append(f"'{name}' was labeled {cat} but its name sounds like a loan.")
            continue
        if cat in ("grant", "scholarship"):
            if _has(name, FREE_WORDS):
                free += amt
            else:  # V2: conservative rule, free money must also *sound* free
                unconfirmed.append((name, amt))
        elif cat == "loan":
            repay += amt
        elif cat == "work_study":
            work += amt
        else:
            unconfirmed.append((name, amt))

    # V3: the letter's printed total must equal the sum of the items
    total = sum(i.get("amount_usd", 0) for i in items if isinstance(i.get("amount_usd"), (int, float)))
    stated = ex.get("total_offered_stated")
    if stated is None:
        warnings.append("The letter shows no total, so the amounts could not be cross-checked.")
    elif abs(stated - total) > 0.5:
        problems.append(f"Printed total ${stated:,.0f} does not match the items, which add up to ${total:,.0f}.")

    # V4: letter talks about repayment but the model found no loan
    if _has(letter_text, REPAY_WORDS) and repay == 0:
        problems.append("The letter mentions repayment, but no item was labeled a loan.")

    # V5: deadlines
    for d in ex.get("deadlines") or []:
        try:
            dd = date.fromisoformat(str(d.get("date")))
        except ValueError:
            problems.append(f"Deadline date {d.get('date')!r} could not be read.")
            continue
        if dd < today:
            warnings.append(f"The deadline '{d.get('description')}' ({dd}) has already passed. Contact the office.")

    if unconfirmed:
        warnings.append("Not counted as free money because we could not confirm it: "
                        + "; ".join(f"{n} (${a:,.0f})" for n, a in unconfirmed))

    facts = {"free_money": free, "must_repay": repay, "work_study": work,
             "total_offered": total, "unconfirmed": unconfirmed}
    return problems, warnings, facts


def check_explanation(text, ex, facts):
    """V6: every dollar figure in the AI's explanation must come from the verified facts."""
    allowed = {facts["free_money"], facts["must_repay"], facts["work_study"], facts["total_offered"]}
    allowed |= {i["amount_usd"] for i in ex.get("items", []) if isinstance(i.get("amount_usd"), (int, float))}
    bad = []
    for m in re.findall(r"\$\s?([\d,]+(?:\.\d+)?)", text):
        v = float(m.replace(",", ""))
        if v not in allowed:
            bad.append(m)
    return bad
