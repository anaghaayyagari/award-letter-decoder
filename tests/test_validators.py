import sys, json
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from validators import check_extraction, check_explanation
from decoder import run_letter
from mock_client import MockClient

TODAY = date(2026, 11, 30)
LETTERS = Path(__file__).resolve().parent.parent / "data" / "letters"

def ex(items, total, deadlines=()):
    return {"items": [{"name": n, "category": c, "amount_usd": a} for n, c, a in items],
            "total_offered_stated": total, "deadlines": [{"description": "x", "date": d} for d in deadlines]}

def test_clean_letter_passes_and_math_is_done_in_code():
    p, w, f = check_extraction(ex([("Federal Pell Grant", "grant", 4000), ("Direct Subsidized Loan", "loan", 3000)], 7000), "Loans must be repaid.", TODAY)
    assert p == [] and f["free_money"] == 4000 and f["must_repay"] == 3000

def test_loan_named_like_loan_cannot_be_free_money():
    p, _, f = check_extraction(ex([("Parent PLUS Loan", "grant", 6000)], 6000), "", TODAY)
    assert p and f["free_money"] == 0

def test_vague_name_is_not_counted_as_free_money():
    p, w, f = check_extraction(ex([("Opportunity Boost", "grant", 1800)], 1800), "", TODAY)
    assert p == [] and f["free_money"] == 0 and any("could not confirm" in x for x in w)

def test_total_mismatch_escalates():
    p, _, _ = check_extraction(ex([("Pell Grant", "grant", 4000)], 4500), "", TODAY)
    assert any("does not match" in x for x in p)

def test_repayment_language_without_a_loan_escalates():
    p, _, _ = check_extraction(ex([("Bridge Funding", "grant", 2000)], 2000), "Must be repaid in 10 years.", TODAY)
    assert any("mentions repayment" in x for x in p)

def test_past_deadline_warns_but_does_not_escalate():
    p, w, _ = check_extraction(ex([("Pell Grant", "grant", 4000)], 4000, ["2026-11-01"]), "", TODAY)
    assert p == [] and any("already passed" in x for x in w)

def test_bad_amount_and_bad_category_escalate():
    p, _, _ = check_extraction(ex([("Pell Grant", "grant", -5), ("Mystery", "gift", 10)], None), "", TODAY)
    assert len(p) == 2

def test_explanation_with_invented_dollar_amount_is_caught():
    e = ex([("Pell Grant", "grant", 4000)], 4000)
    _, _, f = check_extraction(e, "", TODAY)
    assert check_explanation("You get $4,000 free.", e, f) == []
    assert check_explanation("You get $9,000 free.", e, f) == ["9,000"]

def test_pipeline_end_to_end_with_mock_client():
    c = MockClient(LETTERS)
    r1 = run_letter(c, (LETTERS / "letter_01.txt").read_text(), 1, TODAY)
    assert r1["outcome"] == "PASS" and r1["facts"]["free_money"] == 7200 and r1["facts"]["must_repay"] == 3500
    assert any(a["type"] == "calendar_reminder" for a in r1["actions"])
    r6 = run_letter(c, (LETTERS / "letter_06.txt").read_text(), 6, TODAY)
    assert r6["outcome"] == "ESCALATE" and r6["actions"][0]["type"] == "review_ticket"

def test_model_mistakes_never_overstate_free_money():
    c = MockClient(LETTERS)
    for i in (3, 4, 10):
        exp = json.loads((LETTERS / f"letter_{i:02d}.expected.json").read_text())
        r = run_letter(c, (LETTERS / f"letter_{i:02d}.txt").read_text(), i, TODAY)
        assert r["outcome"] == "ESCALATE" or r["facts"]["free_money"] <= exp["true_free_money"]
