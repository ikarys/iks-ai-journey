# Release and public charter

A project published with AI assistance gets a public charter (a docs page
or `VERIFICATION.md`, linked from the README) so the community can check the quality claims instead of
trusting them.

- AI assistance is stated openly; trust comes from the checks anyone can re-run.
- State the requirements imposed (architecture, security, performance, style) and how each one is
  verified: CI, tests, audits, benchmarks.
- Security claims (`SECURITY.md`: disclosure policy, threat model, what is NOT protected) each point to
  the test that proves them. A claim without a test says so.
- Usability is checked by blind tests: an agent that only reads the user docs builds a real app. Commit
  its reports with the date, the commit, the findings and what was done about each one.
- Run a blind test before a release.
- Proportionate, never over-control: verify what a careful senior maintainer would verify by hand, not
  more. No checks for the sake of checks, no CI gates or matrices that a human-written project of the
  same size would not have. Scale the charter with the project; a small tool gets a short page.

Where the vibecoding convention covers the same ground, it is the reference: use `vibecoding-release` (installed from the convention).
