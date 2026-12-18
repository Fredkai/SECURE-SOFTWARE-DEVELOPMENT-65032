# Testing portfolio and delivery review

## Local evidence

Run python -m unittest -v with CPython 3.14.4. The retained local report covers 14 original checks, six lifecycle or validation checks and five HTTP checks. Automated HTTP requests start an isolated loopback server and exercise normal form submissions. They do not measure display layout or high-load behavior. The generated validation test checks all 1,024 five-character combinations of four representative characters. Its scope is narrower than the complete input space.

## Finding register

**F01 · stale role · confirmed, corrected in portal.py.** A synthetic account changed role while a session was active. The original implementation refreshed the database role but retained the old session. An active session could inherit a newly assigned permission. Likelihood is limited to role changes during the 15-minute window. Potential impact is high where staff privileges are granted. The lab rates the issue medium overall.

The regression test signs in a synthetic student, simulates a role update in temporary storage and requires a fresh login. The initial result in evidence/role-before.txt records the failed denial assertion. The service now saves the role at login, compares it on each protected operation and removes a mismatched session. The repeated test in evidence/role-after.txt verifies the denial and successful fresh login. The full suite retains this check. A role changed and reverted between requests would require a separate version counter for complete invalidation.

**F02 · registrar read · corrected functional defect.** The original service incorrectly blocked the registrar. See the historical 13/14 and 14/14 results. This caused an availability problem for a legitimate staff task. It did not demonstrate data exposure.

**F03 · scanner triage · false positive.** The secret scanner flagged the pinned detect-secrets package requirement in the workflow installation step as a Secret Keyword. It is a public version constraint. The requirement uses the parenthesized version syntax so no blanket exception is needed. Retain the final scan output and re-evaluate future matches.

## Human checks to perform in the approved lab

| Case | Expected result | Actual result, tester, date |
|---|---|---|
| Jo publishes SE303 and Alice enrolls | Alice sees one entry, including after a repeat enrollment | Pending |
| Ben requests Alice’s schedule | Denied, no schedule data | Pending |
| Jo requests Alice’s schedule | SE303 appears | Pending |
| Sign out and reload the dashboard | Sign-in form appears | Pending |
| Stop the service and restart | New login required, previous enrollment remains | Pending |

Record observations personally. Attach redacted evidence and references to fixes for any deviations. Keep credentials and session identifiers out of reports.

## Dependencies and decision

The application manifest has no third-party Python distributions. CPython supplies the standard library. The local CycloneDX inventory records CPython, SQLite and OpenSSL. pip-audit checks only the Python manifest. An empty result gives no vulnerability verdict for those native components. Inventory on each target, review vendor advisories before each release and after security notices, and retest after updates.

Decision D01 keeps an additional web framework out of the local demonstration. This removes its transitive packages, licensing review and update burden for the current exercise. The trade-off is a minimal, single-process HTTP implementation with no production hardening. The exposed code handles every web request. Public deployment could affect every student, so it remains blocked. Before an external pilot, the deployment owner must replace the lab server with a maintained production stack, check supported patched versions, compatibility and licenses, enable HTTPS and rerun acceptance tests. Tool dependencies run separately from the application.

## Delivery and release

Run python tools/inventory.py to refresh the component list. In a separate environment install the versions specified in .github/workflows/checks.yml and run python tools/check.py. Bandit scans service and web code. detect-secrets examines source, tests, tooling and workflow files. pip-audit reads requirements.txt. Inspect the JSON files in evidence. The checks reject scanner errors, flagged secrets, medium or high Bandit findings and flagged package vulnerabilities.

Actions uses a read-only token and pinned actions, with checkout credentials disabled. Successful jobs package only the lab source, style, manifest and README, save SHA-256 and retain evidence for 14 days. Choose a reviewed commit and compare its package checksum before unpacking into a fresh lab directory. Follow the README startup procedure. Roll back by stopping the service and restoring a previous verified lab package and matching synthetic database copy. Do not use CI artifacts from an untrusted pull request for deployment.

Before course submission, record the actual CI URL and status, verify branch protections where available, review runtime advisories and capture independent peer reviews. Containers and infrastructure templates are absent. An automated production deployment is out of scope. The release recommendation is local demonstration only.

