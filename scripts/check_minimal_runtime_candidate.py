"""Run the established synthetic suites against a locally built, restricted candidate."""
import json
import re
import subprocess
import sys
from pathlib import Path
import check_runtime_candidate_suite as harness

BASE_DIGEST = "sha256:c4fbd417238ab9a44c29ef191a1ff09334db120ab5c3315db6983f274a6427c9"
TAG = "portfolio/n8n-minimal:3.7.7-ci"
SUITES = ["raw_report","atomic_storage","b2b_qualification","coverage_reporting","crawl_coverage","crm_cohort","evidence_lifecycle","organic_opportunity","raw_performance","reply_lifecycle","strict_advisory","transfer_planning"]

def main():
    suite=sys.argv[1]
    assert suite in SUITES
    assert len(sys.argv)==3, "expected single-build image ID required"
    expected_image=sys.argv[2]
    assert re.fullmatch(r"sha256:[0-9a-f]{64}",expected_image)
    # Resolve and verify the local CI image ID, never an arbitrary supplied image or external tag.
    image=json.loads(subprocess.check_output(["docker","image","inspect",TAG],text=True))[0]
    config=image["Config"]
    assert image["Id"] == expected_image, "image identity drift"
    assert config["Labels"]["org.opencontainers.image.base.digest"]==BASE_DIGEST
    assert config["Labels"]["portfolio.scope"]=="ci-only-no-community-packages"
    assert config["User"]=="node"
    assert "N8N_COMMUNITY_PACKAGES_ENABLED=false" in config["Env"]
    assert "N8N_COMMUNITY_PACKAGES_PREVENT_LOADING=true" in config["Env"]
    assert "N8N_COMMUNITY_PACKAGES_MANAGED_BY_ENV=false" in config["Env"]
    harness.IMAGE=image["Id"]
    harness.SUITES=SUITES
    # Existing harness makes no network connections, mounts only a temporary fixture directory,
    # removes capabilities and adapts only the version expectation of the original suite.
    harness.main()

if __name__=="__main__":
    main()
