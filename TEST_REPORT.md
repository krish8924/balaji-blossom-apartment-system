# Verification report

Test environment: Python 3.12, Django 5.2, PyMongo, mongomock, ReportLab, local Bootstrap/Chart.js/Lucide, headless Chromium via Playwright. Date: 30 December 2026. The simulated MongoDB store uses the application's PyMongo-style operations, indexes and collections, not a live Atlas cluster.

| Check | Actual result |
|---|---|
| Django system check | PASS — no issues |
| Collect static | PASS — local vendor, CSS and JS collected |
| Server start / HTTP request | PASS — live local test process with mock demo data |
| Valid admin, both chairmen, resident login | PASS — Django test client |
| Invalid and inactive number | PASS |
| Resident access restrictions and CSRF | PASS — forbidden management URLs and unauthorized review, missing-CSRF request blocked |
| Resident profile phone tampering | PASS — phone unchanged |
| Admin adds resident, duplicate phone and flat prevented, account toggle | PASS |
| 48 flats and details modal | PASS — database, HTML count, browser click |
| Payment submission, duplicate protection | PASS — test client and real browser |
| Chairman reject, required reason, resubmit, verify, review immutability | PASS — test client and database asserts; browser verified |
| Due boundary day 10 vs 11; repeated sync, pending and verified calculations | PASS |
| Reports and CSV export | PASS — totals from data, export includes verified record |
| PDF download | PASS — HTTP PDF, actual browser download and PDF signature |
| Long PDF statement | PASS — 120-month statement generated as six pages; extracted text includes final month |
| Contacts and announcements create/edit/delete | PASS |
| Non-overwriting seed | PASS |
| Desktop at 1440×1000 | PASS — login, management pages, charts, flat modal, maintenance workflows, no page overflow |
| Mobile emulation at 390×844 | PASS — responsive width, navigation drawer, payment modal opens and closes |
| JS and local asset requests | PASS — no JavaScript errors or failed static responses in browser smoke test |
| Templates | PASS — all 24 parsed |

The `tests/test_portal.py` suite has 11 test cases; all passed. The optional `tests/browser_smoke.py` script starts its own demo server and tests real browser workflows. Install Playwright Chromium separately with `python -m playwright install chromium`; `CHROMIUM_PATH` can point to a compatible executable. Set `BROWSER_SCREENSHOT_DIR` only if local test screenshots are wanted.

## Not independently verified

- Live Atlas connection, remote network configuration, actual MongoDB concurrency behavior, and deployed Render service: no user credentials or deployment target were provided. The unique partial indexes and conditional update logic are designed for MongoDB, but Atlas integration must be checked with actual infrastructure.
- Physical mobile device and cross-browser compatibility beyond Chromium: mobile viewport emulation was tested, not hardware.
- Real resident identities, money transfers, actual phone availability, or bank reconciliation: no such data was provided.
- Phone-only authentication must not be treated as secure authentication. Public deployment is disabled by default.
- No asynchronous loading API was needed; page/content transitions, submission spinners, dropdown transitions, and modal/chart animations are implemented, rather than artificial delays or fake skeleton statistics.
