"""Synthetic provider reconciliation; no API calls, real metrics or analytics writes."""
from datetime import date,timedelta
import math
import re

ID=re.compile(r"^fixture-[a-z0-9-]{1,60}$")
PROVIDERS={"ga4":("sessions","organic_sessions"),"gsc":("clicks","impressions")}
class Held(ValueError): pass

def day(value):
    if not isinstance(value,str): raise Held("invalid date")
    try: d=date.fromisoformat(value)
    except ValueError: raise Held("invalid date") from None
    if d.isoformat()!=value: raise Held("invalid date")
    return d
def days(start,end):
    a,b=day(start),day(end)
    if not 1<=(b-a).days+1<=90: raise Held("invalid window")
    return [(a+timedelta(days=i)).isoformat() for i in range((b-a).days+1)]
def count(x): return type(x) is int and 0<=x<=10**12
def ratio(n,d): return n/d if d else None
def metric_ok(provider,row):
    keys=PROVIDERS[provider]
    return all(count(row.get(k)) for k in keys) and (
        row["organic_sessions"]<=row["sessions"] if provider=="ga4" else row["clicks"]<=row["impressions"])
def data_state(provider,report,window,site):
    if report is None: return {"state":"not_supplied","totals":None}
    if not isinstance(report,dict) or report.get("fixtureOnly") is not True or report.get("site")!=site:
        return {"state":"invalid_scope","totals":None}
    if not isinstance(report.get("property"),str) or not ID.fullmatch(report["property"]):
        return {"state":"property_unverified","totals":None}
    if report.get("start")!=window[0] or report.get("end")!=window[-1]:
        return {"state":"window_mismatch","totals":None}
    if report.get("timezone") not in ("Asia/Dubai","America/Los_Angeles","UTC"):
        return {"state":"timezone_unverified","totals":None}
    tz=report["timezone"]
    def fail(state): return {"state":state,"totals":None,"timezone":tz}
    if report.get("status") in ("error","no_report_rows"): return fail(report["status"])
    if report.get("status")!="ok": return fail("invalid_status")
    if report.get("final") is not True or report.get("allPages") is not True or report.get("sampled") is not False or report.get("thresholded") is not False:
        return fail("coverage_unverified")
    if report.get("dimension")!="date" or report.get("scope")!="property_total" or report.get("metricDefinition")!=("session_channel_organic_search" if provider=="ga4" else "web_search"):
        return fail("scope_mismatch")
    rows=report.get("rows")
    if not isinstance(rows,list) or len(rows)!=len(window): return fail("day_coverage_incomplete")
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get("date"),str) or row["date"] not in window or row["date"] in seen or not metric_ok(provider,row):
            return fail("invalid_or_duplicate_daily_row")
        seen.add(row["date"])
    totals={k:sum(r[k] for r in rows) for k in PROVIDERS[provider]}
    return {"state":"complete","totals":totals,"timezone":tz,"property":report["property"]}
def compare(provider,current,previous):
    if current["state"]!="complete" or previous["state"]!="complete":
        return {"state":"not_comparable","change":None}
    if current["property"]!=previous["property"]: return {"state":"property_mismatch","change":None}
    if current["timezone"]!=previous["timezone"]: return {"state":"timezone_mismatch","change":None}
    a,b=current["totals"],previous["totals"]
    return {"state":"comparable","change":{k:{"absolute":a[k]-b[k],"relative":ratio(a[k]-b[k],b[k])} for k in PROVIDERS[provider]}}
def query_rows(report,window,site):
    if report is None: return "not_supplied",{}
    if not isinstance(report,dict) or report.get("fixtureOnly") is not True or report.get("site")!=site or report.get("start")!=window[0] or report.get("end")!=window[-1]:
        return "invalid_scope",{}
    if not isinstance(report.get("property"),str) or not ID.fullmatch(report["property"]): return "property_unverified",{}
    if report.get("status") in ("error","no_report_rows"): return report["status"],{}
    if (report.get("status")!="ok" or report.get("final") is not True or report.get("allPages") is not True
        or report.get("dimension")!="query_page" or report.get("timezone")!="America/Los_Angeles" or report.get("searchType")!="web" or report.get("sampled") is not False or report.get("thresholded") is not False):
        return "coverage_unverified",{}
    rows=report.get("rows")
    if not isinstance(rows,list) or not rows or len(rows)>1000: return "invalid_rows",{}
    result={}
    for x in rows:
        if not isinstance(x,dict) or not isinstance(x.get("query"),str) or not ID.fullmatch(x["query"]) or not isinstance(x.get("page"),str) or not ID.fullmatch(x["page"]):
            return "invalid_rows",{}
        k=(x["query"],x["page"]); p=x.get("position")
        if k in result or not metric_ok("gsc",x) or x["impressions"]<=0 or type(p) not in (int,float) or not math.isfinite(p) or p<1:
            return "invalid_or_duplicate_rows",{}
        result[k]=x
    return "reported_rows",result
def opportunities(current,previous):
    state,rows=current; prev_state,prior=previous
    if state!="reported_rows": return {"state":state,"opportunities":[],"unobserved":[]}
    out=[]
    for k,x in sorted(rows.items()):
        tags=[]; ctr=x["clicks"]/x["impressions"]
        if x["impressions"]>=100 and x["position"]<=10 and x["clicks"]==0: tags.append("page_one_zero_click_review")
        if x["impressions"]>=100 and x["position"]<=10 and 0<ctr<0.02: tags.append("low_ctr_review")
        if x["impressions"]>=100 and 10<x["position"]<=20: tags.append("page_two_review")
        if prev_state=="reported_rows" and k in prior and x["position"]-prior[k]["position"]>=3 and x["impressions"]>=100:
            tags.append("position_decline_review")
        if tags:
            out.append({"query":k[0],"page":k[1],"clicks":x["clicks"],"impressions":x["impressions"],"ctr":ctr,"tags":tags,
                        "prior_state":"matched" if k in prior else "not_observed" if prev_state=="reported_rows" else "unavailable"})
    unobserved=[{"query":k[0],"page":k[1]} for k in sorted(set(prior)-set(rows))] if prev_state=="reported_rows" else []
    return {"state":state,"opportunities":sorted(out,key=lambda x:(-x["impressions"],x["query"],x["page"])),"unobserved":unobserved}
def crm_report(records,window,site):
    if records is None: return {"state":"not_supplied","counts":None}
    if not isinstance(records,dict) or records.get("fixtureOnly") is not True or records.get("site")!=site or records.get("start")!=window[0] or records.get("end")!=window[-1] or records.get("complete") is not True:
        return {"state":"coverage_unverified","counts":None}
    rows=records.get("rows")
    if not isinstance(rows,list) or len(rows)>1000: return {"state":"invalid_rows","counts":None}
    seen=set(); qualified=0; won=0; sources={}; qualified_sources={}; won_sources={}; sales=set()
    for r in rows:
        if (not isinstance(r,dict) or r.get("fixtureOnly") is not True or not isinstance(r.get("lead"),str) or not ID.fullmatch(r["lead"])
            or r["lead"] in seen or not isinstance(r.get("enquiry_date"),str) or r["enquiry_date"] not in window
            or type(r.get("qualified")) is not bool or type(r.get("crm_confirmed")) is not bool or type(r.get("won")) is not bool
            or r.get("source") not in ("organic_search","direct","social","referral","unknown")):
            return {"state":"invalid_or_duplicate_rows","counts":None}
        if r["won"] and (not r["qualified"] or not r["crm_confirmed"] or not isinstance(r.get("sale"),str) or not ID.fullmatch(r["sale"]) or r["sale"] in sales):
            return {"state":"unverified_won","counts":None}
        seen.add(r["lead"]); sources[r["source"]]=sources.get(r["source"],0)+1
        if r["qualified"] and r["crm_confirmed"]:
            qualified+=1; qualified_sources[r["source"]]=qualified_sources.get(r["source"],0)+1
        if r["won"]:
            won+=1; sales.add(r["sale"]); won_sources[r["source"]]=won_sources.get(r["source"],0)+1
    return {"state":"complete_fixture_cohort","counts":{"enquiries":len(seen),"confirmed_qualified":qualified,"won":won,"first_source_counts":sources,"qualified_first_source_counts":qualified_sources,"won_first_source_counts":won_sources}}
def reconcile(x):
    if not isinstance(x,dict) or x.get("fixtureOnly") is not True or not isinstance(x.get("site"),str) or not ID.fullmatch(x["site"]):
        raise Held("fixture scope required")
    site=x["site"]; current=days(x["currentStart"],x["currentEnd"]); previous=days(x["previousStart"],x["previousEnd"])
    if len(current)!=len(previous) or day(previous[-1])+timedelta(days=1)!=day(current[0]):
        raise Held("windows must be equal and adjacent")
    if day(current[-1])>=day(x["asOf"]): raise Held("window includes incomplete day")
    out={"fixtureOnly":True,"window_days":len(current),"site":site,"providers":{},
         "cross_source_equality_claimed":False,"production_conversions":0,"analytics_events_sent":0}
    for p in PROVIDERS:
        a=data_state(p,x.get(p+"Current"),current,site); b=data_state(p,x.get(p+"Previous"),previous,site)
        out["providers"][p]={"current":a,"previous":b,"comparison":compare(p,a,b)}
    ga=out["providers"]["ga4"]["current"]; gsc=out["providers"]["gsc"]["current"]
    out["cross_source"]={"state":"separate_metrics" if ga["state"]==gsc["state"]=="complete" else "incomplete",
                         "timezone_alignment":(ga.get("timezone")==gsc.get("timezone")) if ga["state"]==gsc["state"]=="complete" else None,
                         "note":"Search clicks and organic sessions have different definitions; do not equate or attribute leads."}
    qc=query_rows(x.get("queryCurrent"),current,site); qp=query_rows(x.get("queryPrevious"),previous,site)
    if qc[0]==qp[0]=="reported_rows" and x["queryCurrent"]["property"]!=x["queryPrevious"]["property"]:
        qp=("property_mismatch",{})
    out["keyword_review"]=opportunities(qc,qp)
    out["crm_cohort"]=crm_report(x.get("crmCurrent"),current,site)
    return out

