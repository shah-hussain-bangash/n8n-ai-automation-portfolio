"""Static portfolio export inventory. Never executes or reports workflow contents or credentials."""
import json
import re
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
INGRESS=re.compile(r"webhook|formtrigger|emailread|imap|gmailtrigger|trigger|rssfeedread",re.I)
PARSER=re.compile(r"(^|\.)(html|htmlextract|xml|markdown|extractfromfile|readpdf|rssfeedread|htmltotext)$",re.I)
FETCH=re.compile(r"httprequest|browser|scrape|email|gmail|rss|ftp|file|drive|webhook|form|slack|whatsapp",re.I)
OPAQUE=re.compile(r"(^|\.)(code|function|functionitem|executeworkflow|executeworkflowtrigger|executecommand)$|langchain|agent",re.I)
TOKENS=re.compile(r"\b(domutils|parse5|cheerio|htmlparser2|html-to-text|node-html-parser|jsdom)\b",re.I)
def classify(node):
    kind=node.get("type")
    if not isinstance(kind,str) or not kind:raise ValueError("missing node type")
    if not re.fullmatch(r"[A-Za-z0-9_@./:-]{1,160}",kind):raise ValueError("invalid node type")
    flags=[]
    if INGRESS.search(kind) and not re.search(r"manualtrigger|scheduletrigger|cron$",kind,re.I):flags.append("external_or_unclassified_trigger")
    if PARSER.search(kind):flags.append("explicit_parser_node")
    if FETCH.search(kind):flags.append("possible_external_content")
    if OPAQUE.search(kind):flags.append("opaque_execution_or_ai")
    if not kind.startswith("n8n-nodes-base.") and not kind.startswith("@n8n/n8n-nodes-langchain."):flags.append("custom_or_unknown_node")
    params=node.get("parameters",{})
    if TOKENS.search(json.dumps(params,ensure_ascii=False)):flags.append("parser_reference_in_parameters")
    return flags
def summarize(workflow,path):
    nodes=workflow["nodes"]
    if not isinstance(nodes,list) or not nodes:
        return {"path":path,"declared_active":workflow.get("active") if type(workflow.get("active")) is bool else None,"nodes":0,"review_flags":{"uninspectable_workflow_shape":1},"node_types":{},"conclusion":"manual_review_required"}
    counts=Counter();types=Counter()
    for n in nodes:
        if not isinstance(n,dict):raise ValueError("invalid node")
        for flag in classify(n):counts[flag]+=1
        types[n["type"]]+=1
    return {"path":path,"declared_active":workflow.get("active") if type(workflow.get("active")) is bool else None,"nodes":len(nodes),
            "review_flags":dict(sorted(counts.items())),"node_types":dict(sorted(types.items())),"conclusion":"manual_review_required" if counts else "no_selected_static_signal"}
def validation_summary(value,path):
    return path.name=="validation.json" and isinstance(value,dict) and isinstance(value.get("workflow"),str) and type(value.get("nodes")) is int and type(value.get("connections")) is int

def inventory(root):
    results=[];files=0;nonworkflow=0;validation_summaries=0
    for prefix in ("examples","workflows"):
        for f in sorted((root/prefix).rglob("*.json")):
            files+=1
            value=json.loads(f.read_text(encoding="utf-8"))
            if validation_summary(value,f):
                validation_summaries+=1
            elif isinstance(value,dict) and "nodes" in value and "connections" in value:
                results.append(summarize(value,str(f.relative_to(root))))
            elif isinstance(value,list) and value and all(isinstance(w,dict) and "nodes" in w and "connections" in w for w in value):
                results.extend(summarize(w,str(f.relative_to(root))+"#"+str(i)) for i,w in enumerate(value))
            else:nonworkflow+=1
    if not results:raise ValueError("no workflow exports")
    total=Counter();workflows_with=Counter()
    for r in results:
        total.update(r["review_flags"])
        workflows_with.update(r["review_flags"].keys())
    return {"scope":"static parser exposure review of repository workflow exports",
            "json_files_inspected":files,"nonworkflow_json_files":nonworkflow,"validation_summary_files":validation_summaries,"workflow_shaped_records":len(results),"workflow_exports":sum("uninspectable_workflow_shape" not in r["review_flags"] for r in results),"nodes":sum(r["nodes"] for r in results),
            "workflows_flagged":sum(bool(r["review_flags"]) and "uninspectable_workflow_shape" not in r["review_flags"] for r in results),"uninspectable_workflow_shapes":sum("uninspectable_workflow_shape" in r["review_flags"] for r in results),"node_flag_counts":dict(sorted((k,v) for k,v in total.items() if k!="uninspectable_workflow_shape")),
            "workflow_flag_counts":dict(sorted(workflows_with.items())),"declared_active_exports":sum(r["declared_active"] is True for r in results),
            "production_reachability_verified":False,"production_changes":False,"security_decision":"NO_GO",
            "limitations":"Static heuristic flags are non-exhaustive. Node types and literal parameter references only; no call graph, runtime reachability, live activation, upstream fixes or exploitability established. No parameter values or node names emitted.",
            "exports":results}
if __name__=="__main__":
    result=inventory(ROOT)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="exports"},indent=2))
