#!/usr/bin/env bash
set -euo pipefail
base='n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9'
tag='portfolio/n8n-minimal:3.7.7-ci'
docker pull --platform linux/amd64 "$base"
docker build --network none --pull=false --build-arg SOURCE_DATE_EPOCH=1798588800 -f examples/runtime-hardening/Dockerfile -t "$tag" examples/runtime-hardening
id=$(docker image inspect --format '{{.Id}}' "$tag")
[[ "$id" =~ ^sha256:[0-9a-f]{64}$ ]]
# Positive control on the built image and negative control on the unchanged base.
docker run --rm --pull never --network none --cap-drop ALL --security-opt no-new-privileges --read-only --entrypoint sh -i "$id" -s < examples/runtime-hardening/verify-toolchain.sh
negative_output=$(mktemp)
trap 'rm -f "$negative_output"' EXIT
set +e
docker run --rm --pull never --network none --cap-drop ALL --security-opt no-new-privileges --read-only --entrypoint sh -i "$base" -s < examples/runtime-hardening/verify-toolchain.sh > "$negative_output" 2>&1
negative_status=$?
set -e
test "$negative_status" -eq 1
grep -Fx "npm unexpectedly available" "$negative_output"
echo "negative control correctly rejected the official base"
printf '%s\n' "$id"
