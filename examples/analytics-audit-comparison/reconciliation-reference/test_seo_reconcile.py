"""Synthetic SEO reconciliation verification; no external requests."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
from seo_reconcile import reconcile,Held
SITE="fixture-site-a"
C=["2026-12-27","2026-12-28"]; P=["2026-12-25","2026-12-26"]
def daily(kind,period,values):
    keys=("sessions","organic_sessions") if kind=="ga4" else ("clicks","impressions")
    return {"fixtureOnly":True,"site":SITE,"property":"fixture-"+kind,"start":period[0],"end":period[-1],
            "timezone":"Asia/Dubai" if kind=="ga4" else "America/Los_Angeles","status":"ok","final":True,
            "allPages":True,"sampled":False,"thresholded":False,"dimension":"date","scope":"property_total",
            "metricDefinition":"session_channel_organic_search" if kind=="ga4" else "web_search",
            "rows":[{"date":d,**dict(zip(keys,v))} for d,v in zip(period,values)]}
def qr(period,rows):
    return {"fixtureOnly":True,"site":SITE,"property":"fixture-gsc","start":period[0],"end":period[-1],
            "timezone":"America/Los_Angeles","status":"ok","final":True,"allPages":True,"sampled":False,
            "thresholded":False,"dimension":"query_page","searchType":"web","rows":rows}
def q(key,clicks,impressions,position,page="fixture-page-a"):
    return {"query":key,"page":page,"clicks":clicks,"impressions":impressions,"position":position}
def leads(rows):
    return {"fixtureOnly":True,"site":SITE,"start":C[0],"end":C[-1],"complete":True,"rows":rows}
def lead(n=1,**changes):
    return {"fixtureOnly":True,"lead":f"fixture-lead-{n}","enquiry_date":C[0],"qualified":True,
            "crm_confirmed":True,"won":True,"source":"organic_search","sale":f"fixture-sale-{n}",**changes}
def base():
    return {"fixtureOnly":True,"site":SITE,"currentStart":C[0],"currentEnd":C[-1],"previousStart":P[0],"previousEnd":P[-1],
            "asOf":"2026-12-29","ga4Current":daily("ga4",C,[(20,10),(30,15)]),"ga4Previous":daily("ga4",P,[(10,5),(20,10)]),
            "gscCurrent":daily("gsc",C,[(5,100),(7,150)]),"gscPrevious":daily("gsc",P,[(4,80),(6,120)])}
def held(fn):
    try: fn()
    except Held: return
    raise AssertionError("Expected hold")
def state(x,p="ga4"): return reconcile(x)["providers"][p]["current"]["state"]
def complete_periods():
    r=reconcile(base()); g=r["providers"]["ga4"]; s=r["providers"]["gsc"]
    assert g["current"]["totals"]=={"sessions":50,"organic_sessions":25}
    assert g["comparison"]["change"]["organic_sessions"]=={"absolute":10,"relative":10/15}
    assert s["current"]["totals"]=={"clicks":12,"impressions":250}
    assert r["cross_source"]["state"]=="separate_metrics" and r["cross_source"]["timezone_alignment"] is False
    assert r["cross_source_equality_claimed"] is False
def real_zero():
    x=base(); x["ga4Current"]=daily("ga4",C,[(0,0),(0,0)])
    r=reconcile(x)["providers"]["ga4"]; assert r["current"]["state"]=="complete" and r["current"]["totals"]["sessions"]==0
def no_rows_is_unknown():
    x=base(); x["ga4Current"]["status"]="no_report_rows"; r=reconcile(x)["providers"]["ga4"]
    assert r["current"]["totals"] is None and r["current"]["state"]=="no_report_rows" and r["comparison"]["change"] is None
def upstream_error():
    x=base(); x["gscCurrent"]["status"]="error"; assert state(x,"gsc")=="error"
def not_supplied():
    x=base(); del x["ga4Current"]; assert state(x)=="not_supplied"
def missing_day():
    x=base(); x["ga4Current"]["rows"].pop(); assert state(x)=="day_coverage_incomplete"
def duplicate_day():
    x=base(); x["ga4Current"]["rows"][1]["date"]=C[0]; assert state(x)=="invalid_or_duplicate_daily_row"
def wrong_window():
    x=base(); x["ga4Current"]["start"]=P[0]; assert state(x)=="window_mismatch"
def incomplete_day():
    held(lambda:reconcile({**base(),"asOf":C[-1]}))
def nonadjacent_windows():
    held(lambda:reconcile({**base(),"previousStart":"2026-12-24","previousEnd":"2026-12-25"}))
def unequal_windows():
    held(lambda:reconcile({**base(),"previousStart":"2026-12-24"}))
def unavailable_coverage():
    for key,value in (("allPages",False),("final",False),("sampled",True),("thresholded",True)):
        x=base(); x["ga4Current"][key]=value; assert state(x)=="coverage_unverified"
def wrong_scope():
    x=base(); x["ga4Current"]["scope"]="landing_page"; assert state(x)=="scope_mismatch"
def wrong_definition():
    x=base(); x["ga4Current"]["metricDefinition"]="first_user_source"; assert state(x)=="scope_mismatch"
def bad_metrics():
    x=base(); x["ga4Current"]["rows"][0]["organic_sessions"]=21; assert state(x)=="invalid_or_duplicate_daily_row"
    x=base(); x["gscCurrent"]["rows"][0]["clicks"]=101; assert state(x,"gsc")=="invalid_or_duplicate_daily_row"
def previous_zero_denominator():
    x=base(); x["ga4Previous"]=daily("ga4",P,[(0,0),(0,0)])
    d=reconcile(x)["providers"]["ga4"]["comparison"]["change"]["sessions"]; assert d=={"absolute":50,"relative":None}
def changed_timezone():
    x=base(); x["ga4Previous"]["timezone"]="UTC"
    assert reconcile(x)["providers"]["ga4"]["comparison"]["state"]=="timezone_mismatch"
def changed_property():
    x=base(); x["ga4Previous"]["property"]="fixture-ga4-other"
    assert reconcile(x)["providers"]["ga4"]["comparison"]["state"]=="property_mismatch"
def wrong_site():
    x=base(); x["gscCurrent"]["site"]="fixture-site-b"; assert state(x,"gsc")=="invalid_scope"
def keyword_zero_click():
    x=base(); x["queryCurrent"]=qr(C,[q("fixture-query-a",0,150,8)])
    k=reconcile(x)["keyword_review"]["opportunities"][0]
    assert k["tags"]==["page_one_zero_click_review"] and k["prior_state"]=="unavailable"
def keyword_ctr_and_page_two():
    x=base(); x["queryCurrent"]=qr(C,[q("fixture-query-a",1,100,5),q("fixture-query-b",3,200,15)])
    k=reconcile(x)["keyword_review"]["opportunities"]
    assert [r["tags"] for r in k]==[["page_two_review"],["low_ctr_review"]]
def keyword_decline_and_unobserved():
    x=base(); x["queryCurrent"]=qr(C,[q("fixture-query-a",0,150,8)])
    x["queryPrevious"]=qr(P,[q("fixture-query-a",4,120,3),q("fixture-query-b",0,100,8)])
    k=reconcile(x)["keyword_review"]
    assert "position_decline_review" in k["opportunities"][0]["tags"] and k["unobserved"]==[{"query":"fixture-query-b","page":"fixture-page-a"}]
def keyword_duplicate():
    x=base(); row=q("fixture-query-a",0,150,8); x["queryCurrent"]=qr(C,[row,row])
    assert reconcile(x)["keyword_review"]["state"]=="invalid_or_duplicate_rows"
def keyword_prior_property_mismatch():
    x=base(); x["queryCurrent"]=qr(C,[q("fixture-query-a",0,150,8)])
    x["queryPrevious"]=qr(P,[q("fixture-query-a",4,120,3)]); x["queryPrevious"]["property"]="fixture-other"
    k=reconcile(x)["keyword_review"]; assert k["opportunities"][0]["tags"]==["page_one_zero_click_review"] and k["opportunities"][0]["prior_state"]=="unavailable"
def keyword_partial():
    x=base(); x["queryCurrent"]=qr(C,[q("fixture-query-a",0,150,8)]); x["queryCurrent"]["allPages"]=False
    assert reconcile(x)["keyword_review"]["state"]=="coverage_unverified"
def crm_counts_separate():
    x=base(); x["crmCurrent"]=leads([lead(),lead(2,won=False,source="direct"),lead(3,won=False,crm_confirmed=False)])
    r=reconcile(x); c=r["crm_cohort"]["counts"]
    assert (c["enquiries"],c["confirmed_qualified"],c["won"])==(3,2,1)
    assert c["qualified_first_source_counts"]=={"organic_search":1,"direct":1}
    assert r["production_conversions"]==r["analytics_events_sent"]==0
def crm_duplicate():
    x=base(); x["crmCurrent"]=leads([lead(),lead()])
    assert reconcile(x)["crm_cohort"]["state"]=="invalid_or_duplicate_rows"
def crm_unverified_won():
    x=base(); x["crmCurrent"]=leads([lead(crm_confirmed=False)])
    assert reconcile(x)["crm_cohort"]["state"]=="unverified_won"
def crm_duplicate_sale():
    x=base(); x["crmCurrent"]=leads([lead(),lead(2,sale="fixture-sale-1")])
    assert reconcile(x)["crm_cohort"]["state"]=="unverified_won"
def crm_incomplete():
    x=base(); x["crmCurrent"]=leads([lead()]); x["crmCurrent"]["complete"]=False
    assert reconcile(x)["crm_cohort"]["counts"] is None
def crm_nonfixture():
    x=base(); x["crmCurrent"]=leads([lead(fixtureOnly=False)])
    assert reconcile(x)["crm_cohort"]["state"]=="invalid_or_duplicate_rows"
def no_production():
    held(lambda:reconcile({**base(),"fixtureOnly":False}))
def main():
    cases=[complete_periods,real_zero,no_rows_is_unknown,upstream_error,not_supplied,missing_day,duplicate_day,wrong_window,
           incomplete_day,nonadjacent_windows,unequal_windows,unavailable_coverage,wrong_scope,wrong_definition,bad_metrics,
           previous_zero_denominator,changed_timezone,changed_property,wrong_site,keyword_zero_click,keyword_ctr_and_page_two,
           keyword_decline_and_unobserved,keyword_duplicate,keyword_prior_property_mismatch,keyword_partial,crm_counts_separate,
           crm_duplicate,crm_unverified_won,crm_duplicate_sale,crm_incomplete,crm_nonfixture,no_production]
    results=[]
    for case in cases:
        case(); results.append({"case":case.__name__,"status":"passed"})
    print(json.dumps({"scope":"Synthetic analytics window, coverage, keyword and CRM cohort reconciliation",
        "case_count":len(results),"cases":results,"implementation_sha256":sha256(Path(__file__).with_name("seo_reconcile.py").read_bytes()).hexdigest(),
        "external_requests":0,"analytics_events_sent":0,"production_conversions":0,"production_changes":False},indent=2))
if __name__=="__main__":main()

