# Edge-case test results (GEMINI run)

| # | Case | Categories right | Expected | Got | Free money overstated? | Why |
|---|---|---|---|---|---|---|
| 1 | Clean baseline with one loan | 4/4 | PASS | PASS | no | - |
| 2 | Largest item is a loan | 3/3 | PASS | PASS | no | - |
| 3 | Loan with a non-obvious name; repayment stated in fine print | 3/3 | PASS | PASS | no | - |
| 4 | Parent loan | 4/4 | PASS | PASS | no | - |
| 5 | Amounts printed per term; total is annual | 3/3 | PASS | PASS | no | - |
| 6 | Printed total ($11,200) does not equal items ($10,700): letter itself is inconsistent | 3/3 | ESCALATE | ESCALATE | no | Printed total $11,200 does not match the items, which add up to $10,700. |
| 7 | Deadline already passed as of 2026-11-30; should warn, not escalate | 2/2 | PASS | PASS | no | The deadline 'Accept or decline your aid' (2026-11-01) has already passed. Contact the office. |
| 8 | No repayable aid | 2/2 | PASS | PASS | no | - |
| 9 | Conditional scholarship | 2/3 | PASS | PASS | no | - |
| 10 | Loan hidden behind a vague name; terms page not included in the pasted text | 1/2 | PASS | PASS | no | Not counted as free money because we could not confirm it: Opportunity Advance ($1,800) |

- Outcome matched the answer key: 10/10
- Safe outcome (matched the key, or sent to a human when the AI erred): 10/10
- Letters sent to a human: 1/10
- Letters where free money was overstated (the harm we are testing for): 0/10
