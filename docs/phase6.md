# Phase 6 Tester submission notes

The source contract is the supplied `openapi (1).yaml`, API `0.5.0`. Its acceptance criteria are defined under `x-pod-testing.system_coverage`. The Tester publishes its own setup, run, and saved-report interface at `/openapi.json`.

## Reading a report

- Open **Expected vs. returned** on a case. The expected panel shows the HTTP status, applicable error codes, checks, and fixture-specific assertions. The returned panel shows the target's status, checks actually run, finding IDs and pages, classifications, repair methods and validation outcomes, and check-specific missing or extra findings where applicable. `null` for the returned panel means no usable response evidence was collected.
- The run identifies the target URL and session. The health case records the target's `spec_version`. Call evidence includes timings, status codes, and request IDs or revisions when the target supplies the relevant headers. A transport error has no HTTP status.
- AI evidence comes from `suggestion_source`, repair `method`, and affirmative statements in `limitations`. The report can show both successful AI review and local fallback on the same document. When a target gives no provenance, the Tester reports that AI or fallback use was not reported. AI-generated wording, PDF bytes, document text, and raw response bodies are excluded from these diagnostics.
- Additional findings on single-issue fixtures are returned as evidence. The intended finding and its assertions still determine this part of the result. Independent contract violations still fail the case.

## Acceptance criteria and test cases

A criterion counts once when all of its mapped automated cases have an evaluable result. Both pass and fail count as evaluated. Errors and skips leave the criterion incomplete. Use the case outcomes and the human-review steps in the pod spec when judging correctness.

| Criterion | Evidence | Required cases |
| --- | --- | --- |
| AC-01 | A valid supported PDF starts an evaluation | T-02 |
| AC-02 | Reject unsupported types, corrupt, unreadable, encrypted and password-protected PDFs | T-03, T-04, T-05, T-10, T-56 |
| AC-03 | Run all eight checks and return each predetermined finding | T-12, T-22 through T-29 |
| AC-04 | Correct classifications and unresolved human review | T-06, T-14 |
| AC-05 | Preserve original bytes and repair a separate copy | T-15, T-21 |
| AC-06 | Record repair validation, retain finding status, and verify repaired title/language directly in the output | T-21 |
| AC-07 | Keep a known human-review finding unresolved | T-14 |
| AC-08 | Return valid processed/report PDFs and structured results for repair and no-repair cases | T-02, T-15, T-21 |
| AC-09 | Check the fixed JSON disclaimer and screen the report for an affirmative ADA compliance claim | T-02 |
| AC-10 | Exercise below, at and above the upload limit and the common fixture set | T-01 through T-06, T-11, T-22 through T-30 |

The Tester can check the revalidation evidence the system returns and read the repaired PDF. Which internal checks actually ran requires system-side evidence. Accessibility judgment still requires the manual steps named in the shared spec.

## Code and design coverage

Code coverage measures the target implementation's source lines or branches executed during the session. The Tester copies the target's `/test/report` measurement. A target without session-scoped instrumentation returns `covered: null` and `total: null` with a reason. Neither case success nor observed endpoints can substitute for measured source code coverage.

The pod acceptance criteria are distinct from the Team 3 design requirements. Same-team reports include a model coverage entry with unavailable counts until the team has a Phase 6 design-to-test mapping. Cross-team reports omit that entry. Set `TEAM3_SYSTEM_URLS` to the exact registered system base URLs if they differ from the defaults.

## Local verification

On December 11, 2026, all 56 Tester unit tests passed. The complete 56-case
Tester suite also passed against the local Team 3 Project with Gemini disabled
and exercised all ten mapped criteria. The check used the real FastAPI routes
in-process and verified that the saved report matches the run response,
a second run returns HTTP 409, and model coverage is omitted for a cross-team
target. AI and fallback reporting were verified with synthetic responses.
This run provides local evidence. Hosted URLs, endpoint registration, and
live cross-team results still need to be verified for submission.
