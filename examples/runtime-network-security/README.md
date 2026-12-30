# Native network security and TLS lab

Disposable read-only security rehearsal with a pinned official n8n 3.7.7 image, two internal Docker networks and an NGINX edge (resolved image digest recorded at execution). The TLS client runs within the private front network using a resolved Python container image. No ports published, no external provider traffic, no live authentication or real secrets. Uses a one-day local CA and DNS certificate, random fictional edge credentials and a read-only n8n encryption-key file. Only a sanitized report is archived; state and private material remain temporary.

The intentionally narrow edge permits GET /healthz and GET /rest/workflows only; the latter must still reject an unauthenticated native request. Edge credentials are not forwarded. Unknown routes and non-read methods are denied. The lab verifies certificate trust, hostname validation, allowed TLS 1.2/1.3, denied legacy TLS, direct upstream separation and file-based key loading. The settings include blocked environment access but do not test Code-node access directly. This is not a replacement for an identity provider or normal n8n editor reverse proxy; the two routed paths are for fixture tests only.

Production prerequisites: reviewed identity provider and MFA, instance/workflow RBAC, least privilege, workload egress allowlists, certificate lifecycle and trust, isolated secret storage, rotation, audit logging, incident response and independent exact-artifact security acceptance. The prior five HIGH findings continue to block production.

References: [n8n reverse proxy](https://docs.n8n.io/hosting/configuration/configuration-examples/webhook-url/) and [security environment variables](https://docs.n8n.io/hosting/configuration/environment-variables/security/).
