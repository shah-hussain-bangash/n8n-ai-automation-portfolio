# Native n8n credential rotation fixture

Two inactive manual PostgreSQL read-only workflows use fictional credential identifiers. The harness generates credential values in a temporary private directory, starts an internal-only PostgreSQL container, enforces SCRAM password authentication, and uses native n8n CLI import/export/execution. It changes the provider password before replacing the existing credential ID; the stale workflow must fail authentication. It verifies unchanged workflow/configuration references and unrelated credential, then forwards both rotated and stale states into n8n 3.7.7. No production systems or real credentials are touched. Only the sanitized test summary is uploaded.

Run via [GitHub Actions](../../.github/workflows/native-credential-rotation.yml). Native tests pending.
