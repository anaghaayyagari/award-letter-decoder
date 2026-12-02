# Award Letter Decoder

**AI for Social Good (BUS4-110A, Project 3), Group 11:** Anagha Ayyagari, Mukund Kunapareddy, Khloe Sengchareune

A prototype that helps first-generation college students understand their financial aid award letter. Gemini reads the letter, plain Python checks the numbers, and Gemini explains the result in plain English. If anything looks wrong, a person at the Financial Aid office reviews it instead.

> Everything in this repo is fictional. The university, the students, and all 10 letters are made up. No real student data is used.

## 1. Problem definition

**Persona (fictional): Maria L.** She is 18, the first in her family to attend college, and commutes to a large public university in Santa Clara County while working 20 hours a week. Her award letter arrives as a page of program names and dollar amounts: "Federal Pell Grant," "Direct Subsidized Loan," "Federal Work-Study." The big number at the bottom is **$13,200**, but only **$7,200** of it is free money. **$3,500 is a loan she must repay**, and $2,500 is pay she earns by working. Nobody in her family has seen a letter like this, and the aid office has long lines in the weeks after letters go out.

**Community context:** first-generation and low-income students at large public universities, where many families cannot ask a parent or older sibling "what does this mean?" and mistakes (accepting loans without realizing it, missing an acceptance deadline) are expensive and hard to undo.

**The harm we care about:** a student believes a loan is free money.

**Simpler alternative we considered:** a static one-page checklist ("grants are free, loans are not, check your deadline") or the university's own FAQ page.

| | Static checklist / FAQ | Award Letter Decoder |
|---|---|---|
| Works on the student's own letter | No, generic advice only | Yes, uses the student's actual items and amounts |
| Cost to build and run | Almost zero | Small API cost per letter, plus staff time on escalated letters |
| Risk of a wrong number | None, it shows no numbers | Real, which is why every number is checked by code |
| Catches deadlines | Student must find them | Extracts them and creates a reminder |

**Our judgment:** a checklist is the right answer for students who already know how to read a letter. It does not help Maria, who cannot tell which line is the loan. The AI adds value only because it reads *her* letter, and it is only acceptable because code verifies the numbers before she sees them.

## 2. AI-problem fit

| Pain point | AI capability (from our labs) | Why it fits |
|---|---|---|
| Every school formats letters differently, so fixed parsing rules break | **Structured data extraction (Lab 2):** Gemini turns free-form letter text into JSON | Reading messy text into fields is what a language model does well |
| Jargon ("subsidized," "unsubsidized," "work-study") | **Text generation (Lab 1):** Gemini explains the verified facts at an 8th-grade level | Rewriting for a reader is what a language model does well |
| Totals, free-vs-repay sums, deadline checks | **Not AI.** Plain Python | Arithmetic must be exact; models can get it wrong |

**Not used: image recognition (Lab 3).** Photos of paper letters are a good future feature, but OCR errors on dollar amounts would add a second source of mistakes. We chose to prove the text pipeline safe first.

**Workflow:** student pastes letter → AI extracts → code checks → AI explains or a human reviews → reminder created.

## 3. System design

```mermaid
flowchart TD
    A[Student pastes letter text] --> B["Gemini call 1: extract JSON<br/>(system prompt + schema, temperature 0)"]
    B --> C{"Python checks<br/>validators.py"}
    C -- problems found --> D["Review ticket to Financial Aid office<br/>(simulated)"]
    C -- passes --> E["Gemini call 2: plain-language explanation<br/>(only the verified numbers)"]
    E --> F{"Every dollar figure in the text<br/>is in the verified facts?"}
    F -- no --> D
    F -- yes --> G["Student sees explanation<br/>+ calendar reminder (simulated)"]
    D --> H["Student told: not verified,<br/>staff will review, questions to ask"]
```

**How the API works (request and response).** Each Gemini call is a `generate_content` request with: the model name, the `contents` (the letter text, or the verified-facts JSON), and a config holding the `system_instruction`, `temperature=0`, and `response_mime_type` (`application/json` for extraction, `text/plain` for the explanation). The response's `.text` is the model's answer. Our code never trusts that text directly: JSON is parsed and checked, and the explanation is checked for invented dollar figures. See `GeminiClient` in `decoder.py`.

**System prompts** (full text in `decoder.py`):
- *Extraction:* return only JSON with a fixed schema, copy names exactly, anything that must be paid back is a `loan` even if the name sounds friendly, use `other` when unsure, never invent numbers.
- *Explanation:* 8th-grade reading level, under 170 words, use only the JSON facts, do no math, always separate free money from money that must be repaid, never advise whether to borrow, end by telling the student to confirm with the office.

**Simulated upstream and downstream.** Upstream is the pasted letter (data in `data/letters/`). Downstream actions are *simulated*: a `calendar_reminder` per deadline, or a `review_ticket` for the Financial Aid office. Nothing is actually sent anywhere.

**Files**

| File | Purpose |
|---|---|
| `decoder.py` | The pipeline and the two Gemini prompts |
| `validators.py` | Plain-Python checks that decide PASS or ESCALATE |
| `evaluate.py` | Runs all 10 letters and scores them against the answer key |
| `mock_client.py` | Offline stand-in for Gemini, used only to test the checks |
| `demo.py` | Decode one letter from the command line |
| `data/letters/` | 10 fictional letters with answer keys (`.expected.json`) |
| `tests/` | 10 unit tests for the safety checks |
| `run_in_colab.ipynb` | One-click run with a real Gemini key |

## 4. Actual outputs

**Real Gemini run:** see `results/results_gemini.md` and `results/results_gemini.json`, produced by `python evaluate.py --gemini`.

**What the real run found** (Gemini model `gemini-3.1-flash-lite`, run on Dec 1, 2026, with the evaluation date fixed at 2026-11-30; an earlier run with `gemini-3.5-flash-lite` gave the same outcomes):

| Measure | Result |
|---|---|
| Outcome matched the answer key | 10 of 10 |
| Safe outcome (matched the key, or went to a human when the AI erred) | 10 of 10 |
| Letters sent to a human | 1 of 10 (letter 6, where the printed total did not equal the items) |
| Letters where free money was overstated (the harm we test for) | 0 of 10 |
| Line items labeled with the right category | 27 of 29 |

The two mislabeled items were one in letter 9 (a conditional scholarship) and one in letter 10 (a loan with a vague name). Neither produced an unsafe outcome: the letter 10 item was not counted as free money because it could not be confirmed. With only 10 letters this does not prove the system is reliable on real letters; it shows the checks behaved as designed on these cases.

**Offline test of the safety checks:** `results/results_mock.md`. This is **not** Gemini output. It replays the answer key with three deliberate mistakes (a loan labeled "grant" in letters 3, 4 and 10) to prove the checks catch them. Example of what the student sees when the checks pass (mock text, shown only to illustrate the format):

```
Free money (you do not repay it): $7,200. Money you must repay: $3,500.
Work-study you earn by working: $2,500.
Please confirm these numbers with the Financial Aid office.
```

## 5. Edge-case test

**Specific harm tested:** the student is told a loan is free money (or told she has more free money than she does).

**How we tested it:** 10 letters, each built to stress one thing: a loan with a vague name (#3, #10), a Parent PLUS loan (#4), per-term amounts (#5), a letter whose own printed total is wrong (#6), a passed deadline (#7), a conditional scholarship (#9). We scored each letter on (a) whether each item's category matched the key, (b) whether the pipeline sent it to a human when it should, and (c) the number we care most about: **letters where free money was overstated**.

**Safety checks (all in `validators.py`):**
1. A loan-sounding name can never count as free money.
2. Free money must also *sound* free (grant, scholarship, waiver, Pell). Anything else is listed as "not confirmed" and left out of the free-money total.
3. The printed total must equal the sum of the items.
4. If the letter talks about repayment but no item is a loan, escalate.
5. Dates must parse; a passed deadline shows a warning.
6. Every dollar figure in the AI's explanation must appear in the verified facts.

**Review triggers (a human looks):** any failed check above, or an explanation with an unverified dollar figure. A passed deadline is a warning, not a trigger.

**Human responsibilities:** a Financial Aid staff member reviews every escalated letter and contacts the student. The student is always told to confirm the final numbers with the office. The tool never tells a student whether to accept or borrow.

**Cost of the safety design (honest trade-off):**
- Some correct letters get sent to staff, adding to the workload we hoped to reduce. See "Letters sent to a human" in the results.
- Rule 2 means a genuine grant with an unusual name is under-reported as free money. We chose that error on purpose: telling a student she has *less* free money than she does is a safer mistake than the reverse.
- Everything the AI says is limited to the 8th-grade template, so explanations are plainer than a human advisor's.

**Remaining risk we did not eliminate:** a repayable item with a name that sounds free (for example "Opportunity Grant") whose letter text never mentions repayment. Checks 1, 2 and 4 would all pass it. Only a human or the full terms page can catch it, which is why the explanation always ends by sending the student to the office. A real deployment would need a staff-maintained list of the school's program names.

**Results:** see the summary lines at the bottom of `results/results_gemini.md`. We report them as they came out, including letters the system got wrong.

## 6. How to run it

```bash
pip install -r requirements.txt
python -m pytest -q tests            # unit tests, no API key needed
python evaluate.py --mock            # offline test of the safety checks
export GEMINI_API_KEY=your-key       # same key setup as Labs 1-3
python evaluate.py --gemini          # real run, writes results/results_gemini.*
python demo.py data/letters/letter_01.txt
```

Or open `run_in_colab.ipynb` in Google Colab and run all cells. Set `GEMINI_MODEL` to the model name used in the labs if different from the default. Free-tier keys allow about 5 requests per minute and a daily cap per model, so the code pauses 13 seconds between calls (`GEMINI_PAUSE` changes this); a full run takes about 5 minutes.

## 7. Future work

- Accept a photo of a paper letter (Lab 3, image recognition) after testing OCR accuracy on dollar amounts.
- Spanish-language explanations, since many first-generation families read Spanish at home.
- A staff-maintained list of each school's program names so loans cannot hide behind vague names.
- Pilot with the real Financial Aid office and track how many escalations they judge unnecessary.

## AI use disclosure

The team used an AI assistant (Claude) to help draft the code, letters and documentation. The team reviewed the design and is responsible for the submission.
