FROM n8nio/n8n@sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9
# CI-only derivative. Preserve the upstream application, Node executable and runtime libraries.
USER root
RUN set -eux; \
    test -f /usr/local/lib/node_modules/npm/node_modules/promzard/package.json; \
    node -e 'if(require("/usr/local/lib/node_modules/npm/node_modules/promzard/package.json").version!=="3.0.1")throw Error("unexpected base package")'; \
    mkdir -p /usr/local/share/licenses/npm; \
    for notice in LICENSE LICENSE.md NOTICE NOTICE.md; do \
        if [ -f "/usr/local/lib/node_modules/npm/$notice" ]; then cp "/usr/local/lib/node_modules/npm/$notice" /usr/local/share/licenses/npm/; fi; \
    done; \
    rm -rf /usr/local/lib/node_modules/npm; \
    rm -f /usr/local/bin/npm /usr/local/bin/npx /usr/bin/npm /usr/bin/npx; \
    test ! -e /usr/local/lib/node_modules/npm; \
    if command -v npm >/dev/null 2>&1; then echo 'npm unexpectedly available' >&2; exit 1; fi; \
    if command -v npx >/dev/null 2>&1; then echo 'npx unexpectedly available' >&2; exit 1; fi; \
    command -v node; command -v n8n
ENV N8N_COMMUNITY_PACKAGES_ENABLED=false \
    N8N_COMMUNITY_PACKAGES_PREVENT_LOADING=true \
    N8N_COMMUNITY_PACKAGES_MANAGED_BY_ENV=false
LABEL org.opencontainers.image.base.digest="sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9" \
      org.opencontainers.image.title="n8n restricted synthetic rehearsal candidate" \
      portfolio.scope="ci-only-no-community-packages"
USER node
