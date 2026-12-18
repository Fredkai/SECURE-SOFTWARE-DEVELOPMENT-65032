# Secure university course registration

Alice can enroll herself. Ben can sign in but cannot read or change Alice’s schedule. Jo can publish courses and view schedules but cannot enroll students on their behalf. This project tests those rules on a single lab computer using synthetic accounts.

**[PowerPoint with speaker notes](docs/Registration-Defense.pptx)** · [PDF slides](docs/Registration-Defense.pdf) · [Local test results](evidence/tests.txt) · [GitHub Actions](https://github.com/Fredkai/SECURE-SOFTWARE-DEVELOPMENT-65032/actions)

## Present the demo

Use CPython 3.14 with SQLite and OpenSSL support. The app needs no third-party packages. In PowerShell, from the repository folder, run

    python web.py

At first launch set three different practice passphrases of 12–128 characters for alice, ben and jo. Typing is hidden. Do not reuse real passwords. Open http://127.0.0.1:8765/ and keep the first terminal open.

1. Sign in as Jo and publish SE303. Sign out.
2. As Alice, select SE303 and enroll. View Alice’s schedule. Sign out.
3. As Ben, request Alice’s schedule. The server returns a denial.
4. Sign in again as Jo to show the authorized staff read.

Stop with Ctrl+C. The local database remains under runtime/ across restarts. Sessions end at shutdown. Keep this directory private. For a fresh dataset use a fresh clone. Never upload runtime files or credentials.

## Rehearse in a second terminal

    python portal.py
    python -m unittest -v
    Get-Content evidence/role-before.txt
    Get-Content evidence/role-after.txt

The first command runs an independent console demonstration with temporary data. The automated suite uses in-memory and temporary databases. Read the actual CI status in Actions separately from the local test report.

## Project evidence

- [Requirements and threats](docs/Design.md) · [Testing and delivery](docs/Verification.md)
- [Local component inventory](evidence/sbom.cdx.json) · [Workflow](.github/workflows/checks.yml)
- [Security correction before](evidence/role-before.txt) · [Retest after](evidence/role-after.txt)
- The original 14-test demonstration and its registrar-read correction are historical. The current suite also tests session changes and the HTTP interface.

## Deployment boundary

The GitHub repository distributes the application and its workflow packages a lab build after checks. The browser service runs on the presenting computer. Keep it on loopback. The single-process HTTP server, local database permissions and in-memory sessions are suitable for synthetic teaching data only. Do not expose this service to the internet or enter real student records.

## Submission status

Replace the presenter fields, confirm topic approval and team responsibilities, conduct the assigned reviews, complete the manual test log, record your own contribution and verify the evidence before submission. Each team member needs two documented peer code reviews. Follow the course AI policy. Codex helped interpret the supplied brief, construct this example and tests, correct the role policy, compile evidence and draft documentation and slides. Identify what you used, summarize your prompts and record what you verified yourself.


## Editable coursework drafts

[Project proposal](docs/Project-Proposal.docx) · [Assurance report](docs/Assurance-Report-Draft.docx) · [Verified GitHub run 50317835114](https://github.com/Fredkai/SECURE-SOFTWARE-DEVELOPMENT-65032/actions/runs/50317835114)

The recorded workflow succeeded at 64aee27. Check the latest run after further edits. Keep personal reflections and student IDs out of the public copy.
