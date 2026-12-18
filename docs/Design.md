# Registration security specification and design review

## Scope and trust assumptions

Alice and Ben are students who manage their own enrollments. Jo is the registrar who publishes course codes and reads student schedules. The lab operator controls the computer, creates synthetic credentials, and restricts access to the project directory. There is no self-registration, account recovery service, external identity provider or real campus data. The command-line demo creates a temporary database. The browser build persists records between runs.

| Asset | Protection goal | Exposure |
|---|---|---|
| Schedule and enrollment links | Confidentiality and integrity | Class membership disclosure or unauthorized changes |
| Catalog | Integrity and availability | False course offerings or unavailable registration |
| Password verifiers and session IDs | Confidentiality | Impersonation |
| Audit events | Integrity and minimal retention | Disputed activity or personal data disclosure |
| Lab package | Integrity | Unreviewed code running on the demonstration host |

## Context, components and data flows

```mermaid
flowchart LR
  S[Student] --> B
  R[Registrar] --> B
  subgraph Browser
    B[HTML forms and session cookie]
  end
  subgraph Trusted_process
    W[web.py request validation] --> P[portal.py policy]
    P <--> M[Session and cooldown memory]
  end
  B -->|Loopback HTTP request| W
  W -->|Encoded HTML or generic denial| B
  subgraph Local_storage
    D[(SQLite users, catalog and enrollments)]
    L[(SQLite audit table)]
  end
  P <-->|Bound parameters and rows| D
  P -->|Time, actor, action and decision| L
```

The browser is untrusted. Only the server obtains the actor from the validated session. The OS account controls the second boundary between the service and its storage. The web service and SQLite database share a single lab machine. The audit table is in the same file and cannot independently prove tamper resistance. The operator must protect that file and remove lab data according to course retention policy.

Login uses a unique salt, scrypt verification and a random, in-memory session. An account has one active session. Each protected request checks the expiration, current role, action and, for students, record ownership. No separate registration or password reset endpoint exists. Use distinct synthetic credentials. Authentication fails closed. Production use would require MFA for staff, secure recovery, HTTPS, Secure cookies, tamper-resistant logs and independent storage controls.

## Requirements, abuse cases and verification

Each row specifies a mandatory behavior for this lab. H means high priority and M means medium priority. Implemented means checked within the stated test scope only.

| ID | Priority | Threat and reason | Requirement and acceptance condition | Code and verification | Status |
|---|---|---|---|---|---|
| R01 | H | T01 private schedules | Deny peer reads with no course data. Permit owner and registrar. | Portal.schedule, tests 01, 02, 05 and browser_registration | Implemented |
| R02 | H | T02 enrollment integrity | A denied peer write must leave the course list unchanged. | Portal.enroll, test 03 | Implemented |
| R03 | H | T03 catalog integrity | Only staff may publish. A denied publication creates no available course. | Portal.publish, tests 04 and 06 | Implemented |
| R04 | H | T04 staff privileges | A session with a changed role must fail and require a fresh sign-in. | Portal._authorize, role_change_requires_new_sign_in | Implemented |
| R05 | H | T05 stale sessions | Reject requests at 900 seconds, after logout and after replacement login. | Portal.login, logout, tests 09–10 and new_login_ends_previous_session | Implemented |
| R06 | H | T06 account guessing | Reject wrong passwords and block an account with five recent failures until the window clears. | Portal.login, test 08 and cooldown_expires with a seeded counter | Implemented, end-to-end throttle review pending |
| R07 | M | T07 invalid catalog input | Accept two uppercase ASCII letters and three digits only. Enrollment requires an existing course. | Portal._check and enroll, test 11 and generated_course_codes | Implemented |
| R08 | M | T08 audit privacy | Record denied actor, action and decision. Keep test credentials and tokens out of audit rows. | Portal._record, test 12 | Implemented |
| R09 | H | T09 unwanted requests | Reject form requests from a foreign origin before executing the action. | Handler.handle_app, reject_foreign_origin | Implemented |
| R10 | M | T10 internal error disclosure | Invalid publication input must produce a generic 400 response without a traceback. | Handler.handle_app, invalid_input_is_generic | Implemented |
| R11 | M | T11 duplicate actions | Repeating enrollment must preserve exactly one owner-course pair after restart. | SQLite composite key and tests 13–14 | Implemented, restart and duplicate checked separately |
| R12 | H | T12 supply-chain integrity | Package only after tests and scans succeed. Retain the package checksum and reports. | checks.yml, inspect the matching Actions run | Workflow defined, verify each release |

## STRIDE threat register

Likelihood and impact are qualitative judgments for a synthetic, local lab. H, M and L mean high, medium and low. Owners are suggested responsibility areas until approved names are assigned. Replace each role with its responsible person in the final submission.

| Threat | STRIDE and specific scenario | Asset and existing control | Likelihood / impact / initial risk | Treatment and owner | State and residual exposure |
|---|---|---|---|---|---|
| T01 | Information disclosure. Ben selects Alice’s schedule. | Schedule, session identity | H / H / H | Compare ownership on every read. Application lead | R01 tested. Low unless database is read directly |
| T02 | Tampering. A student attempts to enroll a peer. | Enrollment, authenticated session | M / H / H | Restrict writes to self and verify unchanged records. Application lead | R02 tested. Low under trusted OS |
| T03 | Elevation. A student requests publication. | Catalog, current role | M / H / H | Deny by default and require registrar. Application lead | R03 tested. Staff misuse remains possible |
| T04 | Elevation. A session survives reassignment. | Staff rights, short lifetime | M / H / H | Revoke mismatched session. Identity lead | R04 tested. Reversal between checks remains |
| T05 | Spoofing. A shared workstation retains a session. | Session, random identifier | M / H / H | Invalidate at logout, replacement and expiry. Identity lead | R05 tested. Unattended active window remains |
| T06 | Spoofing. Repeated login attempts target staff. | Password verifier, scrypt | M / H / H | Five failures per minute per account. Identity lead | R06 partly verified. Restart clears counters and lockout affects users |
| T07 | Tampering. Non-catalog values enter enrollment. | Catalog, parameter binding | M / M / M | Enforce format and catalog membership. Application lead | R07 tested. Direct file edits bypass checks |
| T08 | Repudiation. A denied action is disputed. | Audit events, timestamps | M / M / M | Record minimal decisions and restrict file access. Operations lead | R08 tested. Local logs lack independent integrity |
| T09 | Tampering. Another site submits a form. | Browser session, strict cookie | M / H / H | Enforce host and exact origin. Web lead | R09 tested. HTTP remains local only |
| T10 | Information disclosure. An invalid request reveals server details. | Internal paths and errors, exception handling | M / M / M | Return generic messages and no-store headers. Web lead | R10 tested for a sample. Other errors need review |
| T11 | Denial of service. Repeated enrollment expands records. | SQLite, composite unique key | M / M / M | Idempotent writes and bounded form bodies. Data lead | R11 tested. Single server can still be busy |
| T12 | Tampering. An unreviewed build reaches the lab. | Release package, read-only checkout | M / H / H | CI gates, review source commit and SHA-256. Delivery lead | R12 requires run review. No independent signing |

## Design history and deployment

The first demonstration had only a local caller and a temporary database. The role-change regression led to R04. Adding browser storage and forms introduced the origin and response controls R09–R10, cookie handling and file access assumptions. GitHub packaging added T12. Reassess upon changes in credentials, permissions, data, services, dependencies or trust boundaries and after any material finding.

Developer commit → GitHub Actions read-only checkout → tests → inventory and security scans → package and checksum → reviewed manual lab installation. Credentials, sessions and runtime files stay on the lab computer. See Verification.md for setup, triage, recovery, scope and deployment controls.

