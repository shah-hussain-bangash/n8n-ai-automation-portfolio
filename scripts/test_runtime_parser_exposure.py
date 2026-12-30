import json
from inventory_runtime_parser_exposure import classify,summarize,validation_summary
from pathlib import Path
checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
def node(kind,params=None):
    return {"type":kind,"parameters":params or {}}
check("manual_trigger_not_ingress",not classify(node("n8n-nodes-base.manualTrigger")))
check("schedule_not_ingress",not classify(node("n8n-nodes-base.scheduleTrigger")))
check("webhook_ingress","external_or_unclassified_trigger" in classify(node("n8n-nodes-base.webhook")))
check("html_parser","explicit_parser_node" in classify(node("n8n-nodes-base.html")))
check("xml_parser","explicit_parser_node" in classify(node("n8n-nodes-base.xml")))
check("file_extract","explicit_parser_node" in classify(node("n8n-nodes-base.extractFromFile")))
check("http_content","possible_external_content" in classify(node("n8n-nodes-base.httpRequest")))
check("code_opaque","opaque_execution_or_ai" in classify(node("n8n-nodes-base.code")))
check("ai_opaque","opaque_execution_or_ai" in classify(node("@n8n/n8n-nodes-langchain.agent")))
check("custom_unknown","custom_or_unknown_node" in classify(node("fictional.custom")))
check("parser_reference","parser_reference_in_parameters" in classify(node("n8n-nodes-base.code",{"jsCode":"fictional parse5 reference"})))
check("unknown_not_safe",summarize({"nodes":[node("fictional.custom")]},"a.json")["conclusion"]=="manual_review_required")
check("no_flag_not_proven_safe",summarize({"nodes":[node("n8n-nodes-base.manualTrigger")]},"a.json")["conclusion"]=="no_selected_static_signal")
check("privacy_safe", "CANARY_PRIVATE_STRING" not in json.dumps(summarize({"nodes":[node("n8n-nodes-base.code",{"value":"CANARY_PRIVATE_STRING"})]},"a.json")))
check("counts_distinct",summarize({"nodes":[node("n8n-nodes-base.html"),node("n8n-nodes-base.html")]},"a.json")["review_flags"]["explicit_parser_node"]==2)
check("empty_shape_review",summarize({"nodes":[]},"empty.json")["review_flags"]=={"uninspectable_workflow_shape":1})
check("nonlist_shape_review",summarize({"nodes":{}},"invalid.json")["conclusion"]=="manual_review_required")
check("validation_summary_separate",validation_summary({"workflow":"fixture","nodes":2,"connections":1},Path("validation.json")))
check("actual_export_not_validation_summary",not validation_summary({"nodes":[],"connections":{}},Path("validation.json")))
check("unknown_shape_not_silently_excluded",not validation_summary({"workflow":"fixture","nodes":2,"connections":1},Path("unknown.json")))
print(json.dumps({"scope":"static parser exposure inventory regression","passed":len(checks),"expected":20,"checks":checks},indent=2))
assert len(checks)==20
