"""OFFLINE STAND-IN FOR GEMINI. Used only to test the pipeline without an API key or internet.
Its outputs are NOT model results. It replays the answer key, plus a few deliberate mistakes
(MISTAKES below) so we can test whether the safety checks catch them."""
import json
from pathlib import Path

MISTAKES = {  # letter id -> {item name: wrong category the "model" gives}
    3: {"Bridge Funding": "grant"},
    4: {"Federal Parent PLUS Loan": "grant"},
    10: {"Opportunity Advance": "grant"},
}

class MockClient:
    def __init__(self, letters_dir):
        self.dir = Path(letters_dir)
    def extract_json(self, letter_text, letter_id=None):
        exp = json.loads((self.dir / f"letter_{letter_id:02d}.expected.json").read_text())
        items = []
        for it in exp["items"]:
            cat = MISTAKES.get(letter_id, {}).get(it["name"], it["category"])
            items.append({"name": it["name"], "category": cat, "amount_usd": it["amount_usd"]})
        return {"academic_year": "2027-2028", "items": items,
                "total_offered_stated": exp["stated_total"], "deadlines": exp["deadlines"]}
    def explain_text(self, facts_json, letter_id=None):
        f = json.loads(facts_json)["verified_facts"]
        return (f"[MOCK TEXT, NOT GEMINI] Free money (you do not repay it): ${f['free_money']:,.0f}. "
                f"Money you must repay: ${f['must_repay']:,.0f}. Work-study you earn by working: ${f['work_study']:,.0f}. "
                "Please confirm these numbers with the Financial Aid office.")
