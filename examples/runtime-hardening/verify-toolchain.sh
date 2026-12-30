#!/bin/sh
# Run inside an image. Explicit branches fail closed even under shell errexit.
set -eu
if command -v npm >/dev/null 2>&1; then
  echo "npm unexpectedly available" >&2
  exit 1
fi
if command -v npx >/dev/null 2>&1; then
  echo "npx unexpectedly available" >&2
  exit 1
fi
test ! -e /usr/local/lib/node_modules/npm
test ! -e /usr/local/lib/node_modules/npm/node_modules/promzard/package.json
test "$(id -u)" -ne 0
test "$N8N_COMMUNITY_PACKAGES_ENABLED" = false
test "$N8N_COMMUNITY_PACKAGES_PREVENT_LOADING" = true
test "$N8N_COMMUNITY_PACKAGES_MANAGED_BY_ENV" = false
command -v node >/dev/null
command -v n8n >/dev/null
echo "restricted toolchain controls passed"
