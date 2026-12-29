"""Raw XML/HTML fixture tests. No network requests."""
from hashlib import sha256
from pathlib import Path
import json
from technical_audit import audit,Held
O="https://fixture-site.invalid/"
S=O+"sitemap.xml"; A=O+"a"; B=O+"b"; C=O+"c"; CHILD=O+"child.xml"
NS="http://www.sitemaps.org/schemas/sitemap/0.9"
def xml(tag,entries):
    root="urlset" if tag=="url" else "sitemapindex"
    return f'<{root} xmlns="{NS}">'+''.join(f"<{tag}><loc>{u}</loc></{tag}>" for u in entries)+f"</{root}>"
def doc(entries): return {"status":200,"xml":xml("url",entries)}
def page(url=A,canonical=None,meta="",**extra):
    if canonical is None: canonical=url
    return {"status":200,"contentType":"text/html","html":f'<html><head>{meta}<link rel="canonical" href="{canonical}"></head><body>Fixture</body></html>',
            "robotsAllowed":True,"xRobotsTag":"",**extra}
def base():
    return {"fixtureOnly":True,"origin":O,"rootSitemap":S,"sitemaps":{S:doc([A,B])},"responses":{A:page(A),B:page(B)},"crawlCap":10}
def run(x): return audit(x)
def codes(r): return [f["code"] for f in r["findings"]]
def held(fn):
    try: fn()
    except Held: return
    raise AssertionError("Expected hold")
def valid_coverage():
    r=run(base()); assert r["coverage_complete"] and r["pages"]=={A:"eligible_candidate",B:"eligible_candidate"} and not codes(r)
    assert r["actual_indexing_verified"] is False
def sitemap_index():
    x=base(); x["sitemaps"]={S:{"status":200,"xml":xml("sitemap",[CHILD])},CHILD:doc([A,B])}
    assert run(x)["coverage_complete"]
def sitemap_duplicate():
    x=base(); x["sitemaps"][S]=doc([A,A,B]); r=run(x); assert r["duplicates"]==1 and r["coverage_complete"]
def sitemap_child_missing():
    x=base(); x["sitemaps"]={S:{"status":200,"xml":xml("sitemap",[CHILD])}}
    r=run(x); assert not r["sitemap_complete"] and "sitemap_unavailable" in codes(r)
def sitemap_root_error():
    x=base(); x["sitemaps"][S]={"status":503}
    r=run(x); assert r["findings"][0]["priority"]=="P0" and not r["coverage_complete"]
def sitemap_bad_xml():
    x=base(); x["sitemaps"][S]["xml"]="<bad>"
    assert "sitemap_invalid_xml" in codes(run(x))
def sitemap_dtd_rejected():
    x=base(); x["sitemaps"][S]["xml"]='<!DOCTYPE urlset [<!ENTITY x "fixture">]>'+xml("url",[A])
    assert "sitemap_invalid_xml" in codes(run(x))
def sitemap_cross_origin():
    x=base(); x["sitemaps"][S]=doc([A,"https://other.invalid/a"])
    r=run(x); assert "sitemap_cross_origin_location" in codes(r) and not r["sitemap_complete"]
def sitemap_real_url_rejected():
    x=base(); x["sitemaps"][S]=doc(["https://example.com/a"])
    assert "sitemap_invalid_location" in codes(run(x))
def sitemap_cycle():
    x=base(); x["sitemaps"]={S:{"status":200,"xml":xml("sitemap",[CHILD])},CHILD:{"status":200,"xml":xml("sitemap",[S])}}
    assert "sitemap_cycle" in codes(run(x))
def crawl_cap():
    x=base(); x["crawlCap"]=1; r=run(x)
    assert r["selected"]==1 and r["deferred"]==1 and not r["coverage_complete"]
def missing_page():
    x=base(); del x["responses"][B]; r=run(x)
    assert r["pages"][B]=="unknown" and not r["coverage_complete"]
def server_error():
    x=base(); x["responses"][A]={"status":503}; r=run(x)
    assert r["pages"][A]=="ineligible_observed" and r["findings"][0]=={"code":"server_error","url":A,"priority":"P0"}
def client_error():
    x=base(); x["responses"][A]={"status":404}; r=run(x)
    assert "client_error" in codes(r) and r["pages"][A]=="ineligible_observed"
def invalid_http():
    x=base(); x["responses"][A]={"status":999}
    assert run(x)["pages"][A]=="unknown"
def redirect_loop():
    x=base(); x["responses"]={A:{"status":301,"location":B},B:{"status":302,"location":A}}
    r=run(x); assert codes(r)==["redirect_loop","redirect_loop"] and r["findings"][0]["priority"]=="P0"
def redirect_healthy():
    x=base(); x["responses"][A]={"status":301,"location":B}
    assert "redirect_target_healthy" in codes(run(x))
def redirect_unobserved():
    x=base(); x["responses"][A]={"status":301,"location":C}
    assert "redirect_target_unobserved" in codes(run(x))
def redirect_cross_origin():
    x=base(); x["responses"][A]={"status":301,"location":"https://other.invalid/a"}
    assert "redirect_location_review" in codes(run(x))
def meta_noindex():
    x=base(); x["responses"][A]=page(A,meta='<meta name="robots" content="NOINDEX, follow">')
    r=run(x); assert "noindex" in codes(r) and r["pages"][A]=="ineligible_observed"
def header_noindex():
    x=base(); x["responses"][A]=page(A,xRobotsTag="noindex")
    assert "noindex" in codes(run(x))
def googlebot_noindex():
    x=base(); x["responses"][A]=page(A,meta='<meta name="googlebot" content="none">')
    assert "noindex" in codes(run(x))
def robots_disallowed():
    x=base(); x["responses"][A]=page(A,robotsAllowed=False); r=run(x)
    assert r["pages"][A]=="crawl_blocked" and "robots_disallowed" in codes(r)
def robots_unknown():
    x=base(); del x["responses"][A]["robotsAllowed"]; assert run(x)["pages"][A]=="unknown"
def header_unknown():
    x=base(); del x["responses"][A]["xRobotsTag"]; assert run(x)["pages"][A]=="unknown"
def missing_head():
    x=base(); x["responses"][A]=page(A,html="<html><body>Fixture</body></html>")
    assert "head_unverified" in codes(run(x))
def canonical_self_relative():
    x=base(); x["responses"][A]=page(A,canonical="/a"); assert run(x)["pages"][A]=="eligible_candidate"
def canonical_nonself():
    x=base(); x["responses"][A]=page(A,canonical=B)
    assert "canonical_nonself_review" in codes(run(x))
def canonical_target_error():
    x=base(); x["responses"][A]=page(A,canonical=B); x["responses"][B]={"status":404}
    assert "canonical_target_error" in codes(run(x))
def canonical_target_unknown():
    x=base(); x["responses"][A]=page(A,canonical=C)
    assert "canonical_target_unobserved" in codes(run(x))
def canonical_cross_origin():
    x=base(); x["responses"][A]=page(A,canonical="https://other.invalid/a")
    assert "canonical_cross_origin" in codes(run(x))
def canonical_missing():
    x=base(); x["responses"][A]=page(A,html="<html><head></head></html>")
    assert "canonical_missing_review" in codes(run(x))
def canonical_duplicate():
    x=base(); x["responses"][A]=page(A,meta=f'<link rel="canonical" href="{B}">')
    assert "canonical_ambiguous" in codes(run(x))
def no_fixture():
    held(lambda:run({**base(),"fixtureOnly":False}))
    held(lambda:run({**base(),"origin":"https://example.com/"}))
def priority_sort():
    x=base(); x["responses"][A]={"status":404}; x["responses"][B]={"status":503}
    assert [f["priority"] for f in run(x)["findings"]]==["P0","P1"]
def main():
    cases=[valid_coverage,sitemap_index,sitemap_duplicate,sitemap_child_missing,sitemap_root_error,sitemap_bad_xml,
           sitemap_dtd_rejected,sitemap_cross_origin,sitemap_real_url_rejected,sitemap_cycle,crawl_cap,missing_page,
           server_error,client_error,invalid_http,redirect_loop,redirect_healthy,redirect_unobserved,redirect_cross_origin,
           meta_noindex,header_noindex,googlebot_noindex,robots_disallowed,robots_unknown,header_unknown,missing_head,
           canonical_self_relative,canonical_nonself,canonical_target_error,canonical_target_unknown,canonical_cross_origin,
           canonical_missing,canonical_duplicate,no_fixture,priority_sort]
    report=[]
    for case in cases: case(); report.append({"case":case.__name__,"status":"passed"})
    print(json.dumps({"scope":"Offline synthetic raw sitemap XML and HTML technical SEO audit",
        "case_count":len(report),"cases":report,"implementation_sha256":sha256(Path(__file__).with_name("technical_audit.py").read_bytes()).hexdigest(),
        "external_requests":0,"actual_indexing_verified":False,"production_changes":False},indent=2))
if __name__=="__main__": main()

