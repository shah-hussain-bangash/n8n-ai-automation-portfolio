#!/usr/bin/env bash
set -euo pipefail
base='n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9'
tag='portfolio/n8n-minimal:3.7.7-ci'
docker pull --platform linux/amd64 "$base"
docker build --network none --pull=false --build-arg SOURCE_DATE_EPOCH=1798588800 -f examples/runtime-hardening/Dockerfile -t "$tag" examples/runtime-hardening
id=$(docker image inspect --format '{{.Id}}' "$tag")
[[ "$id" =~ ^sha256:[0-9a-f]{64}$ ]]
docker run --rm --pull never --network none --cap-drop ALL --security-opt no-new-privileges --read-only --entrypoint sh "$id" -ec '
  test "$(id -u)" -ne 0
  test "$N8N_COMMUNITY_PACKAGES_ENABLED" = false
  test "$N8N_COMMUNITY_PACKAGES_PREVENT_LOADING" = true
  test "$N8N_COMMUNITY_PACKAGES_MANAGED_BY_ENV" = false
  ! command -v npm
  ! command -v npx
  test ! -e /usr/local/lib/node_modules/npm/node_modules/promzard/package.json
  command -v node
  command -v n8n
'
printf '%s\n' "$id"
