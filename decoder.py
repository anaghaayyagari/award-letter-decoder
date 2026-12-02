"""Award Letter Decoder: AI reads a financial aid letter, code checks it, AI explains it in plain English.

Pipeline (each step is a separate, testable function):
  1. extract()   Gemini -> structured JSON from the letter text          (Lab 2 capability)
  2. validate()  plain Python checks, decides PASS or ESCALATE           (validators.py)
  3. explain()   Gemini -> plain-language summary from verified numbers  (Lab 1 capability)
  4. act()       simulated downstream actions: reminder file or staff review ticket
"""
import json, os, time
from datetime import date
from pathlib import Path
from validators import check_extraction, check_explanation

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")  # gemini-2.5-flash is closed to new users; use any current model

EXTRACT_SYSTEM = """You read U.S. college financial aid award letters and return ONLY JSON.
Schema: {"academic_year": str, "items": [{"name": str, "category": "grant"|"scholarship"|"loan"|"work_study"|"other",
"amount_usd": number (ANNUAL amount; if the letter shows per-term amounts, add the terms)}],
"total_offered_stated": number or null (the total printed in the letter, null if none),
"deadlines": [{"description": str, "date": "YYYY-MM-DD"}]}
Rules: copy names exactly as printed. Anything that must be paid back is "loan", even if its name sounds friendly.
If you are unsure of a category use "other". Never invent numbers or dates that are not in the letter."""

EXPLAIN_SYSTEM = """You explain financial aid to first-generation college students.
Write at an 8th-grade reading level, in under 170 words, in a warm, calm tone.
Use ONLY the facts in the JSON you are given. Do not do any math of your own and do not add any dollar amount that is not in the JSON.
Always say clearly which money is FREE (does not need to be repaid) and which MUST BE REPAID, in separate sentences.
Never advise the student whether to accept or borrow. End with: "Please confirm these numbers with the Financial Aid office." """


class GeminiClient:
    """Real model calls. Needs `pip install google-genai` and GEMINI_API_KEY (same setup as the labs)."""
    def __init__(self):
        from google import genai
        from google.genai import types
        self.types = types
        self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    def _call(self, system, prompt, json_mode):
        cfg = self.types.GenerateContentConfig(system_instruction=system, temperature=0.0,
              response_mime_type="application/json" if json_mode else "text/plain")
        # Free-tier keys allow about 5 requests per minute, so pause between calls.
        time.sleep(float(os.environ.get("GEMINI_PAUSE", "13")))
        return self.client.models.generate_content(model=MODEL, contents=prompt, config=cfg).text

    def extract_json(self, letter_text, letter_id=None):
        return json.loads(self._call(EXTRACT_SYSTEM, letter_text, True))

    def explain_text(self, facts_json, letter_id=None):
        return self._call(EXPLAIN_SYSTEM, facts_json, False)


def run_letter(client, letter_text, letter_id=None, today=None, out_dir=None):
    today = today or date.today()
    ex = client.extract_json(letter_text, letter_id)                       # step 1
    problems, warnings, facts = check_extraction(ex, letter_text, today)  # step 2
    result = {"letter_id": letter_id, "extraction": ex, "facts": facts,
              "problems": problems, "warnings": warnings}
    if problems:
        result["outcome"] = "ESCALATE"
        result["student_message"] = ("We could not verify this letter automatically, so we did not explain the numbers. "
            "A Financial Aid staff member will review it. Questions to ask them: " + " ".join(problems))
        result["actions"] = [{"type": "review_ticket", "to": "financial-aid-office (simulated)",
                              "priority": "normal", "reasons": problems}]
    else:
        payload = json.dumps({"verified_facts": {k: v for k, v in facts.items() if k != "unconfirmed"},
                              "items": ex["items"], "deadlines": ex.get("deadlines", []), "warnings": warnings})
        text = client.explain_text(payload, letter_id)                    # step 3
        bad = check_explanation(text, ex, facts)
        if bad:
            result["outcome"] = "ESCALATE"
            result["problems"].append(f"Explanation contained unverified dollar figures: {bad}")
            result["student_message"] = "We could not verify the explanation, so a staff member will review your letter."
            result["actions"] = [{"type": "review_ticket", "to": "financial-aid-office (simulated)",
                                  "priority": "normal", "reasons": result["problems"]}]
        else:
            result["outcome"] = "PASS"
            result["student_message"] = text
            result["actions"] = [{"type": "calendar_reminder", "title": d["description"], "date": d["date"]}
                                 for d in ex.get("deadlines", [])]    # step 4 (simulated downstream)
    return result
