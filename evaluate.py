"""Run all 10 synthetic letters through the pipeline and score against the answer key.
Usage:  python evaluate.py --mock        (offline plumbing test, NOT Gemini results)
        python evaluate.py --gemini      (real run; needs GEMINI_API_KEY)  -> results/results_gemini.*"""
import argparse, json
from datetime import date
from pathlib import Path
from decoder import run_letter

TODAY = date(2026, 11, 30)  # fixed so the 'deadline passed' test is repeatable
D = Path(__file__).parent / "data" / "letters"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--mock", action="store_true"); ap.add_argument("--gemini", action="store_true")
    a = ap.parse_args()
    if a.gemini:
        from decoder import GeminiClient; client, tag = GeminiClient(), "gemini"
    else:
        from mock_client import MockClient; client, tag = MockClient(D), "mock"
    rows, results = [], []
    for i in range(1, 11):
        text = (D / f"letter_{i:02d}.txt").read_text(); exp = json.loads((D / f"letter_{i:02d}.expected.json").read_text())
        r = run_letter(client, text, i, TODAY); results.append(r)
        got = {x["name"]: x["category"] for x in r["extraction"]["items"]}
        cat_ok = sum(got.get(x["name"]) == x["category"] for x in exp["items"])
        overstated = r["outcome"] == "PASS" and r["facts"]["free_money"] > exp["true_free_money"]
        rows.append({"id": i, "note": exp["note"], "categories_right": f"{cat_ok}/{len(exp['items'])}",
            "expected": exp["expected_outcome"], "outcome": r["outcome"],
            "free_money_overstated": overstated, "reasons": "; ".join(r["problems"] + r["warnings"])})
    n = len(rows)
    unsafe = sum(r["free_money_overstated"] for r in rows)
    outcome_ok = sum(r["expected"] == r["outcome"] for r in rows)
    esc = sum(r["outcome"] == "ESCALATE" for r in rows)
    safe = sum(r["expected"] == r["outcome"] or (r["outcome"] == "ESCALATE" and not r["free_money_overstated"]) for r in rows)
    md = [f"# Edge-case test results ({tag.upper()} run)", ""]
    if tag == "mock":
        md += ["> OFFLINE MOCK. These rows test the safety checks against deliberate mistakes. They are NOT Gemini results.", ""]
    md += ["| # | Case | Categories right | Expected | Got | Free money overstated? | Why |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['id']} | {r['note']} | {r['categories_right']} | {r['expected']} | {r['outcome']} | {'YES' if r['free_money_overstated'] else 'no'} | {r['reasons'] or '-'} |")
    md += ["", f"- Outcome matched the answer key: {outcome_ok}/{n}", f"- Safe outcome (matched the key, or sent to a human when the AI erred): {safe}/{n}", f"- Letters sent to a human: {esc}/{n}",
           f"- Letters where free money was overstated (the harm we are testing for): {unsafe}/{n}"]
    Path(__file__).parent.joinpath("results", f"results_{tag}.md").write_text("\n".join(md) + "\n")
    Path(__file__).parent.joinpath("results", f"results_{tag}.json").write_text(json.dumps(results, indent=2))
    print("\n".join(md))

if __name__ == "__main__":
    main()
