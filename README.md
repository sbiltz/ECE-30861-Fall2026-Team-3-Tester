# Team 3 Phase 6 PDF tester

Targets the supplied **OpenAPI 0.5.0 Phase 5 with LLM suggestions** contract.
[shared-openapi.yaml](contract/shared-openapi.yaml) is the canonical, byte-identical copy of the supplied
the supplied Phase 6 pod OpenAPI, still version 0.5.0. [shared-openapi.json](contract/shared-openapi.json) is generated from it by
sync_contract.py, including OpenAPI nullable conversion; tests detect drift.

## Repository layout

- [Tester implementation](tester/README.md)
- [Shared OpenAPI contract](contract/README.md)
- [Browser dashboard](static/README.md)
- [Input fixtures and legacy ZIP baselines](fixtures/README.md)
- [Unit tests](tests/README.md)
- [Verification docs](docs/README.md)
- [CI and deployment](.github/README.md)

The root contains the FastAPI entry point, contract sync script, dependencies, and Dockerfile.

## Local setup and start

In PowerShell, from this repository:

~~~powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:TESTER_MODE = 'contract'
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8002 --workers 1
~~~

Open http://127.0.0.1:8002/ for the dashboard; /docs and /tester expose the API
explorer. Start the target separately, usually on port 8001, and supply its base
URL, including any deployment prefix. No code edits are needed to switch targets.
Restart/redeploy the tester to load these local changes.

Local verification in this chat reused the already-installed Python environment
at C:/Users/sophi/Documents/Codex/ECE-30861-Fall-2026-Team-3-Project/.venv/Scripts/python.exe.
No new credentials, provider configuration or service changes are needed to test
the tester itself.

## Course tester interface

- POST /test/setup accepts JSON target_url, creates a UUID and forwards
  {"session_id":"<uuid>","setup":{}} to the target. A matching target response
  with HTTP 201 is required before creating a tester session. Setup never runs tests.
- POST /test/run accepts JSON session_id, runs the suite once and saves the report.
  Repeated/concurrent runs return 409. An aborted suite saves available results.
- GET /test/report?session_id=... returns the saved report without rerunning it.
  Unknown sessions return 404; unfinished runs return 409; malformed input returns 400.

The target and tester have separate setup/report endpoints and must use separate
ports. Sessions/reports are in memory: use one worker and create a new session
after restarting. Target URLs cannot contain credentials, queries or fragments.

## Phase 5 cases

There are **56 executable contract cases**, with no deferred Phase 5 skip.
The original case IDs remain stable; T-21 and T-30 now have Phase 5 expectations.

| ID | Expected behavior |
| --- | --- |
| T-01 | Above 20,971,520 bytes: 413 FILE_TOO_LARGE |
| T-02 | Accessible control: all checks run and no definite failures; human-review candidates allowed |
| T-03 | Non-PDF: 415 INVALID_FILE_TYPE |
| T-04 | Password protection: 422 PASSWORD_PROTECTED_PDF |
| T-05 | Encryption: 422 ENCRYPTED_PDF |
| T-06 | Issue fixture: findings for its five applicable agreed checks |
| T-07 | Health: status ok, spec_version 0.5.0 |
| T-08 | All eight agreed catalog mappings and classifications |
| T-09 | Missing file: 400 MISSING_FILE |
| T-10 | Corrupt PDF: 422 CORRUPTED_PDF or UNREADABLE_PDF |
| T-11 | Exactly 20,971,520 bytes: accepted when otherwise valid |
| T-12 | All eight checks actually ran, not just catalog declarations |
| T-13 | Known title/language findings and classification |
| T-14 | Generic Figure alternative: unresolved human-review finding; permitted AI draft writes accepted |
| T-15 | output=zip: original.pdf, named edited/report PDFs and result.json |
| T-16 | Invalid output: 400 INVALID_REQUEST |
| T-17 | ZIP input errors still use JSON and proper error status |
| T-18 | Explicit output=json returns EvaluationResult |
| T-19 | Duplicate target session: 409 |
| T-20 | Unknown target report session: 404 |
| T-21 | Known missing title/language repaired and revalidated; output metadata inspected |
| T-22 | Missing map alt: CHK-NONTEXT |
| T-23 | Visual heading tagged as paragraph: CHK-STRUCTURE |
| T-24 | Location-only instructions: CHK-SENSORY |
| T-25 | Color-only booking status: CHK-COLOR |
| T-26 | Missing title: CHK-TITLE |
| T-27 | Ambiguous link purpose: CHK-LINK |
| T-28 | Vague heading: CHK-HEADINGS |
| T-29 | Missing language: CHK-LANG |
| T-30 | Image-only degraded scan: 422 NO_TEXT_LAYER |
| T-31 | Mixed text/scanned/blank pages: accepted; scanned page 2 disclosed; specified text-based findings suppressed there |
| T-32 | Entirely blank PDF: 422 NO_TEXT_LAYER |
| T-33 | Invisible OCR text counts as a text layer: accepted |
| T-34 | Unknown optional /process session_id: accepted normally |
| T-35 | Omitted optional /process session_id: accepted normally |
| T-36 to T-55 | Mixed-defect PDFs and controls across all eight checks |
| T-56 | Structurally valid PDF container with no readable pages |

The [mixed-fixture answer key](fixtures/mixed-answer-key.txt) lists defects by page. Cases require the planted check/page pairs and reject unexpected definite failures. Additional human-review candidates are allowed.

T-22 through T-29 use the supplied isolated defect fixtures. They expect all
eight checks and findings for the assigned criterion; multiple findings under
that check are allowed. Text generated by a model is never compared word for word.
See [fixture expectations](fixtures/expectations.md) for known defects and fixture scope.

## LLM, repair and report validation

A system may use no LLM. All new LLM fields remain optional, so rule-only results
are accepted. No test requires a particular provider, model, draft wording or
number of AI-generated findings.

When LLM use is reported, it is restricted to CHK-NONTEXT, CHK-LINK, CHK-COLOR,
CHK-SENSORY and CHK-TITLE. CHK-LANG, CHK-HEADINGS and CHK-STRUCTURE cannot report
LLM suggestions/writes under this supplied contract. The report must label AI
text **AI-generated, please verify**, and limitations must disclose sending
content to an external model/provider. Proposed text identifies its source.

Only title/language findings are auto_fixable. Automatic repair status and
validation records must agree. The optional Repair.method defaults to rule.
Successful LLM writes record method=llm and applied_text. AI alt/link drafts can
have repair records, but their findings stay needs_human_review, remain in
human_review_items and never increase fixed_count. CHK-COLOR and CHK-SENSORY are
suggestions only: repairs for those checks are rejected.

Validators also check finding/repair IDs, references, summary counts, outcome,
PDF readability/hashes, Base64 integrity, input metadata and unchanged originals.
The shared ZIP omits embedded PDF content_base64 in result.json; the actual PDF
members are verified instead. Errors remain JSON even when ZIP is requested.
Passing tests does not certify ADA Title II or WCAG 2.1 conformance.

## Coverage and timing

All eight pod components can be exercised; T-21 covers repair and revalidation.
Exercise is not correctness: failed assertions can exercise components, while
communication failures and skipped cases do not count. Code coverage is taken
only from the target’s /test/report; null means unavailable, never a fabricated 0.
System coverage uses the agreed criteria and the [Phase 6 case mapping](docs/phase6.md).
The report lists exercised IDs and which cases prevented coverage. The separately
reported team design model may remain unavailable because it needs its own mapping.

At timeout boundaries a full run can take roughly 56 minutes plus overhead. The
API stores reports so clients can retrieve results if their request times out.

Running the contract suite against a real target can consume that target’s model
quota or incur API charges if its model review is enabled. The tester does not
call an LLM directly. Local unit tests use controlled target/provider responses.

## Legacy mode

TESTER_MODE=zip-baseline remains an explicitly optional six-case historical
artifact comparison. It is not Phase 5 conformance testing; all newer cases skip.
Use TESTER_MODE=contract (the default) for the shared suite. The archived expected
ZIP files are preserved. .gitattributes marks PDFs, ZIPs and DOCX files binary to
prevent checkout newline conversion from damaging fixture bytes.

## Run through PowerShell

~~~powershell
$tester = 'http://127.0.0.1:8002'
$setupBody = @{target_url='http://127.0.0.1:8001'} | ConvertTo-Json
$session = Invoke-RestMethod -Method Post -Uri "$tester/test/setup" -ContentType 'application/json' -Body $setupBody -TimeoutSec 15
$runBody = @{session_id=$session.session_id} | ConvertTo-Json
$report = Invoke-RestMethod -Method Post -Uri "$tester/test/run" -ContentType 'application/json' -Body $runBody -TimeoutSec 3600
$report.results | Format-Table test_id,outcome,source,message -Wrap
~~~

Retrieve /test/report using the session ID rather than rerunning a session.

## Verify locally without live target/model calls

~~~powershell
.\.venv\Scripts\python.exe -B -m unittest discover -v
~~~

Tests include a compliant rule-only Phase 5 simulated target, deliberately invalid
responses, optional AI draft writes, prohibited AI checks, report disclosures,
scan/mixed/OCR behavior, request deadlines, session preservation and legacy archive
comparisons. The [verification notes](docs/verification.md) record actual local results and verification limits.

## Deploying

Every push runs CI (ruff + unit tests); a push to `main` that passes CI deploys to Cloud Run automatically.
Run `gh run watch --exit-status` after pushing: green ✓ = live; red ✗ = nothing deployed (GitHub also emails you; open the red step for the error).
To redeploy `main` without a new commit: Actions → CI/CD → Run workflow.

## Phase 6 reporting

Use the existing pod API v0.5.0. Register separate System and Tester base URLs and
link the shared pod specification. Tester setup allows 10 seconds for target
preparation. Team 3 System setup registers the session immediately without seed
data. The Tester deployment allows up to 3,600 seconds per request. After a
lost run response, retrieve the saved report using the original session ID and
retry the lookup if it returns 409.

Saved reports include elapsed run and case times, along with each case's target
HTTP methods, paths, response status codes and durations. A missing HTTP status
means no response was available. The report records neither request/response
bodies nor query strings in these diagnostics.

Set TEAM3_SYSTEM_URLS to the comma-separated Team 3 System base URLs when they
differ from the known Cloud Run address and local port 8001. Only those runs
include model coverage. The model counts are unavailable until the Phase 6
design-to-test mapping is agreed. The pod acceptance criteria and their Tester
case mapping are documented in [Phase 6 verification](docs/phase6.md).
