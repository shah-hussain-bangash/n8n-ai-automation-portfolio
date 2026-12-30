# Fresh runtime dependency triage and release gate

This CI-only process rebuilds the previously restricted image, pulls the official upstream `latest` once, resolves it to an immutable digest, and scans both local image IDs with one verified Trivy binary and fresh common advisory snapshot. The newest tag is a discovery candidate only; no upgrade or deployment. Scanner acquisition errors, incorrect identity, missing coverage, stale database, malformed counts, unknown/high/critical findings all fail closed. Candidate absence from a report is not proof of remediation. Advisory fixed-version strings are retained for review, not blindly installed. All production schedules, credentials and deployments remain untouched.

The release gate blocks the restricted build on unresolved HIGH, CRITICAL or UNKNOWN. Even a clean scan requires same-image compatibility, connected acceptance, human approval and separate security review. See the hosted workflow for current evidence. 
