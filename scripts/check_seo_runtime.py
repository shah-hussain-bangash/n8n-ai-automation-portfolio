"""Rehearse ten inactive SEO/analytics examples in disposable native n8n."""
import copy, json, os, shutil, socket, tempfile
from hashlib import sha256
from pathlib import Path
from check_reliability_runtime import invoke, read_result, assert_safe, round_trip_config
ROOT = Path(__file__).resolve().parents[1]

def field(report, key):
    for part in key.split("."):
        report = report[int(part)] if isinstance(report, list) else report[part]
    return report

def main():
    assert shutil.which("n8n"), "n8n executable required"
    cases = json.loads((ROOT / "scripts/seo_runtime_fixtures.json").read_text())
    assert len(cases) == 10
    cases[0]["fixture"]["sites"] = [
        {"id": f"fixture-{i}", "active": True, "results": {"health": "error" if i == 0 else "ok"}}
        for i in range(320)]
    raw = {c["path"]: (ROOT / c["path"]).read_bytes() for c in cases}
    originals = {p: json.loads(b) for p, b in raw.items()}
    rows = []
    with tempfile.TemporaryDirectory(prefix="n8n-seo-rehearsal-") as folder:
        workspace = Path(folder)
        with socket.socket() as broker:
            broker.bind(("127.0.0.1", 0))
            port = str(broker.getsockname()[1])
        env = {**os.environ, "DB_TYPE": "sqlite", "N8N_USER_FOLDER": folder,
               "N8N_DIAGNOSTICS_ENABLED": "false", "N8N_VERSION_NOTIFICATIONS_ENABLED": "false",
               "N8N_TEMPLATES_ENABLED": "false", "N8N_LOG_LEVEL": "info",
               "N8N_RUNNERS_ENABLED": "true", "N8N_RUNNERS_BROKER_PORT": port,
               "NODE_FUNCTION_ALLOW_BUILTIN": "url", "NODE_FUNCTION_ALLOW_EXTERNAL": "",
               "N8N_RUNNERS_INSECURE_MODE": "false",
               "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS": "true"}
        version = invoke(env, "--version").stdout.strip().splitlines()[-1]
        assert version == "2.50.6", version
        imports = workspace / "imports"
        imports.mkdir()
        prepared = {}
        for i, c in enumerate(cases):
            path = c["path"]
            source = originals[path]
            assert_safe(source)
            assert len(source["nodes"]) == 2
            trigger, terminal = source["nodes"]
            assert trigger["type"] == "n8n-nodes-base.manualTrigger"
            assert terminal["type"] == "n8n-nodes-base.code"
            assert source["connections"] == {trigger["name"]: {"main": [[{"node": terminal["name"], "type": "main", "index": 0}]]}}
            (imports / f"source-{i}.json").write_text(json.dumps(source))
            fixture = copy.deepcopy(source)
            fixture["id"] = f"SEOFixNative{i:04d}"
            fixture["name"] = f"SEO native seeded fixture {i:02d}"
            seed = "Seed Native Synthetic Fixture"
            fixture["nodes"].insert(1, {"name": seed,
                "id": f"8de4a064-0a00-42c9-9fc1-{i:012d}",
                "type": "n8n-nodes-base.code", "typeVersion": 2,
                "position": [120, 280],
                "parameters": {"jsCode": "return [{json:" + json.dumps(c["fixture"]) + "}];"}})
            fixture["connections"][trigger["name"]]["main"][0][0]["node"] = seed
            fixture["connections"][seed] = {"main": [[{"node": terminal["name"], "type": "main", "index": 0}]]}
            assert_safe(fixture)
            assert fixture["nodes"][-1] == terminal
            (imports / f"fixture-{i}.json").write_text(json.dumps(fixture))
            prepared[path] = fixture
        invoke(env, "import:workflow", "--separate", f"--input={imports}")
        exported = workspace / "roundtrip.json"
        invoke(env, "export:workflow", "--all", f"--output={exported}")
        actual = {w["name"]: w for w in json.loads(exported.read_text())}
        assert set(actual) == {w["name"] for w in originals.values()} | {w["name"] for w in prepared.values()}
        for c in cases:
            path = c["path"]
            source, fixture = originals[path], prepared[path]
            for w in [source, fixture]:
                out = actual[w["name"]]
                assert_safe(out)
                assert round_trip_config(w) == round_trip_config(out)
                assert w["connections"] == out["connections"]
            rows.append({"case": "inactive_round_trip_import", "path": path, "status": "passed",
                         "sha256": sha256(raw[path]).hexdigest(), "inactive": True})
            wf = actual[fixture["name"]]
            terminal = wf["nodes"][-1]["name"]
            cli = invoke(env, "execute", f"--id={wf['id']}", "--rawOutput", allow_failure=True)
            result = read_result(cli.stdout)
            if cli.returncode or result is None or result.get("error"):
                message = (result or {}).get("error", {}).get("message", "No successful terminal result")
                raise RuntimeError(f"{path}: {message}")
            assert result.get("lastNodeExecuted") == terminal, path
            assert set(result["runData"]) == {n["name"] for n in wf["nodes"]}, path
            report = result["runData"][terminal][-1]["data"]["main"][0][0]["json"]
            assert report["scope"] == "synthetic_offline_only", path
            observed = {}
            for key, expected in c["assertions"]:
                value = field(report, key)
                assert value == expected, (path, key, value, expected)
                observed[key] = value
            rows.append({"case": "seeded_terminal_execution", "path": path, "status": "passed",
                         "terminal_node": terminal, "assertions": observed})
    print(json.dumps({"scope": "Isolated native n8n SEO/analytics synthetic rehearsal; no connected provider or production validation",
                      "n8n_version": version, "cases": rows,
                      "assertion_count": sum(len(c["assertions"]) for c in cases)}, indent=2))

if __name__ == "__main__":
    main()
