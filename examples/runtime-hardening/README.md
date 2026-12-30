# Restricted synthetic n8n image candidate

This is an experimental CI-only derivative of the exact official n8n 3.7.7 image. It removes the bundled npm CLI/toolchain (including the installed, unfixed promzard 3.0.1 package) from the visible final filesystem, disables installation and loading of community packages, and retains the n8n application and Node binary. This is not an official n8n distribution, no image is pushed, and it is not intended for production. Files in inherited image layers are still recoverable: the derivative does not erase or shrink those layers or constitute a general supply-chain fix.

The experiment deliberately does not force major-version overrides of domutils or parse5. It compares the official and derivative images with one Trivy version/database snapshot, and runs five representative synthetic native workflow contracts using disposable SQLite and no network. The security gate fails if any HIGH or CRITICAL findings remain. Differences between separately built image IDs must be disclosed.

Community-node installation/loading is intentionally unsupported in this derivative. See the [official node configuration reference](https://docs.n8n.io/hosting/configuration/environment-variables/nodes/). Any broader use requires separate feature testing, assessment of the remaining advisories, explicit deployment acceptance, and a rollback plan.
