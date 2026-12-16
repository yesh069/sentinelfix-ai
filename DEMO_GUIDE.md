# Two-minute walkthrough

## Start with real evidence

Show [merged PR #1](https://github.com/yesh069/sentinelfix-ai/pull/1), then [open PR #2](https://github.com/yesh069/sentinelfix-ai/pull/2). Both target the protected review-lab branch. Leave the judges' review open.

In the local console click New incident → Analyze a Python function. Set the path to totals.py, paste the following code, and enter ZeroDivisionError totals.py:2 as the trace.

```python
def unit_price(total, count):
    return total / count
```

Confirm the zero boundary contract and choose Run through validation. Inspect the Groq records when enabled. Reject the patch, generate the other equivalent guard and rerun validation. No automatic action can approve a merge. See [the hosted test](evidence/hosted-function.json).

## Original fixture walkthrough

1. Start with python start.py and open http://127.0.0.1:8765. Confirm Local demo. Click New incident and choose a scenario, or paste a signal below.
2. Investigate. Compare the synthetic log, source line and explanation. Expand the source explorer. Observe that uploaded text is reduced to a tentative match.
3. Generate the patch and inspect the test additions. Validate in Docker. Expand Tests under each revision. One normal test should pass on both sides. The regression must fail before and pass after.
4. Review residual risk. Create a simulated PR. Confirm approval and then confirm the separate simulated merge. Open Audit and download Report.
5. Repeat via Repeat demo or New incident for a fresh run. Each run starts at the original fixture. For a completely empty history, stop the server and point SF_DB at a new filename under data. Previous evidence remains intact.

| Signal | Control | Regression |
|---|---|---|
| DatabaseError catalog.py:2 | CWE-89 | A product name containing an apostrophe works |
| AccessPolicyError orders.py:2 | CWE-862 | Other users cannot view the order |
| SecretAlert billing.py:5 | CWE-798 | Missing environment key fails closed |
| ZeroDivisionError cart.py:2 | Functional | Empty cart returns zero |
| ConfigurationAlert config.py:2 | CWE-209 | Production diagnostics stay hidden |

For a negative control, import an unknown signal. Investigation cannot propose a patch. The automated suite also verifies that failed tests, timeouts, missing checks and premature approvals cannot merge. All examples are inert source files until the sandbox executes them.
