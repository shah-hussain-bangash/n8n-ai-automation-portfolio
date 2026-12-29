"""Offline raw XML/HTML fixture audit; never fetches any URL."""
from urllib.parse import urlsplit,urlunsplit,urljoin
from html.parser import HTMLParser
import xml.etree.ElementTree as ET
import re

NS="{http://www.sitemaps.org/schemas/sitemap/0.9}"
MAX_DOCS=20
MAX_URLS=500
MAX_BODY=250000
class Held(ValueError): pass

def normalize(url):
    if not isinstance(url,str) or not url or len(url)>2048 or any(c.isspace() or ord(c)<32 for c in url) or "\\" in url:
        raise Held("invalid fixture URL")
    try: p=urlsplit(url); port=p.port
    except ValueError: raise Held("invalid fixture URL") from None
    if p.scheme!="https" or not p.hostname or not p.hostname.endswith(".invalid") or p.username or p.password or port not in (None,443):
        raise Held("fixture HTTPS URL required")
    return urlunsplit(("https",p.hostname.lower(),p.path or "/",p.query,""))

def same_origin(url,origin):
    return urlsplit(url).netloc==urlsplit(origin).netloc

def parse_sitemap(body):
    if not isinstance(body,str) or len(body)>MAX_BODY or re.search(r"<!\s*(?:DOCTYPE|ENTITY)",body,re.I):
        raise Held("unsafe or oversized XML")
    try: root=ET.fromstring(body)
    except ET.ParseError: raise Held("malformed XML") from None
    if root.tag not in (NS+"urlset",NS+"sitemapindex"):
        raise Held("invalid sitemap root/namespace")
    category="url" if root.tag==NS+"urlset" else "sitemap"
    rows=[]
    for child in root:
        if child.tag!=NS+category: raise Held("unexpected sitemap child")
        locs=child.findall(NS+"loc")
        if len(locs)!=1 or not locs[0].text or list(locs[0]):
            raise Held("invalid location")
        if len(rows)>=MAX_URLS: raise Held("sitemap entry cap")
        rows.append(locs[0].text.strip())
    return category,rows

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.canon=[]; self.directives=[]; self.in_head=False; self.head_seen=False; self.head_closed=False
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="head": self.in_head=True; self.head_seen=True
        if not self.in_head: return
        if tag=="link" and "canonical" in (d.get("rel") or "").lower().split(): self.canon.append(d.get("href"))
        if tag=="meta" and (d.get("name") or "").lower() in ("robots","googlebot"):
            self.directives+=re.split(r"[\s,]+",(d.get("content") or "").lower().strip())
    def handle_endtag(self,tag):
        if tag=="head": self.in_head=False; self.head_closed=True

def audit(x):
    if not isinstance(x,dict) or x.get("fixtureOnly") is not True: raise Held("fixture only")
    origin=normalize(x.get("origin"))
    if urlsplit(origin).path!="/" or urlsplit(origin).query: raise Held("origin must be root")
    root=normalize(x.get("rootSitemap"))
    if not same_origin(root,origin): raise Held("cross-origin root")
    docs=x.get("sitemaps"); responses=x.get("responses"); cap=x.get("crawlCap")
    if not isinstance(docs,dict) or not isinstance(responses,dict) or len(docs)>MAX_DOCS or len(responses)>MAX_URLS or type(cap) is not int or not 1<=cap<=MAX_URLS:
        raise Held("invalid fixture bounds")
    if any(normalize(k)!=k or not same_origin(k,origin) for k in [*docs,*responses]):
        raise Held("unexpected fixture map scope")
    findings=[]; discovered=set(); visited=set(); stack=[(root,())]; duplicates=0
    def issue(code,url,severity): findings.append({"code":code,"url":url,"priority":severity})
    while stack:
        u,ancestors=stack.pop()
        if u in ancestors:
            issue("sitemap_cycle",u,"P1"); continue
        if u in visited: continue
        if len(visited)>=MAX_DOCS:
            issue("sitemap_document_cap",u,"P1"); break
        visited.add(u); row=docs.get(u)
        if not isinstance(row,dict) or row.get("status")!=200:
            issue("sitemap_unavailable",u,"P0" if u==root else "P1"); continue
        try: kind,entries=parse_sitemap(row.get("xml"))
        except Held:
            issue("sitemap_invalid_xml",u,"P0" if u==root else "P1"); continue
        for value in entries:
            try: loc=normalize(value)
            except Held:
                issue("sitemap_invalid_location",u,"P1"); continue
            if not same_origin(loc,origin):
                issue("sitemap_cross_origin_location",u,"P1"); continue
            if kind=="sitemap": stack.append((loc,(*ancestors,u)))
            elif loc in discovered: duplicates+=1
            elif len(discovered)>=MAX_URLS:
                issue("sitemap_url_cap",u,"P1"); break
            else: discovered.add(loc)
    sitemap_complete=not findings
    selected=sorted(discovered)[:cap]; results={}
    for u in selected:
        row=responses.get(u)
        if not isinstance(row,dict) or type(row.get("status")) is not int:
            issue("page_unobserved",u,"P1"); results[u]="unknown"; continue
        h=row["status"]
        if not 100<=h<=599:
            issue("invalid_http_status",u,"P1"); results[u]="unknown"; continue
        if 500<=h<=599:
            issue("server_error",u,"P0"); results[u]="ineligible_observed"; continue
        if 400<=h<=499:
            issue("client_error",u,"P1"); results[u]="ineligible_observed"; continue
        if 300<=h<=399:
            # Reconcile supplied redirect paths; no follow-up requests.
            trail={u}; current=u; status="redirect_target_unobserved"
            for _ in range(10):
                r=responses.get(current,{})
                try: target=normalize(urljoin(current,r.get("location") or "")) if r.get("location") else None
                except (Held,ValueError,TypeError): target=None
                if target is None or not same_origin(target,origin): status="redirect_location_review"; break
                if target in trail: status="redirect_loop"; break
                trail.add(target); rr=responses.get(target)
                if not isinstance(rr,dict) or type(rr.get("status")) is not int: break
                if 300<=rr["status"]<=399: current=target; continue
                status="redirect_target_healthy" if rr["status"]==200 else "redirect_target_error"; break
            else: status="redirect_chain_cap"
            issue(status,u,"P0" if status=="redirect_loop" else "P1")
            results[u]="ineligible_observed"; continue
        if h!=200 or row.get("contentType")!="text/html" or not isinstance(row.get("html"),str) or len(row["html"])>MAX_BODY:
            issue("html_evidence_unavailable",u,"P1"); results[u]="unknown"; continue
        p=Page()
        try: p.feed(row["html"]); p.close()
        except Exception:
            issue("html_parse_error",u,"P1"); results[u]="unknown"; continue
        if not p.head_seen or not p.head_closed:
            issue("head_unverified",u,"P1"); results[u]="unknown"; continue
        # Simplified generic and Googlebot-specific directives; no robots.txt parser.
        header=row.get("xRobotsTag")
        if not isinstance(header,str) or (header and ":" in header):
            issue("header_directives_unverified",u,"P1"); results[u]="unknown"; continue
        directives=p.directives+re.split(r"[\s,]+",header.lower())
        if row.get("robotsAllowed") is False:
            issue("robots_disallowed",u,"P0"); results[u]="crawl_blocked"; continue
        if row.get("robotsAllowed") is not True:
            issue("robots_permission_unverified",u,"P1"); results[u]="unknown"; continue
        if "noindex" in directives or "none" in directives:
            issue("noindex",u,"P0"); results[u]="ineligible_observed"; continue
        if not p.canon:
            issue("canonical_missing_review",u,"P2"); results[u]="review"; continue
        if len(p.canon)!=1 or not p.canon[0]:
            issue("canonical_ambiguous",u,"P1"); results[u]="review"; continue
        try: target=normalize(urljoin(u,p.canon[0]))
        except (Held,ValueError,TypeError):
            issue("canonical_invalid",u,"P1"); results[u]="review"; continue
        if target!=u:
            if not same_origin(target,origin): reason="canonical_cross_origin"
            elif target not in responses: reason="canonical_target_unobserved"
            elif not isinstance(responses[target],dict) or responses[target].get("status")!=200: reason="canonical_target_error"
            else: reason="canonical_nonself_review"
            issue(reason,u,"P1"); results[u]="review"; continue
        results[u]="eligible_candidate"
    findings.sort(key=lambda r:(r["priority"],r["url"],r["code"]))
    return {"fixtureOnly":True,"sitemap_complete":sitemap_complete,"discovered":len(discovered),"duplicates":duplicates,
            "selected":len(selected),"deferred":len(discovered)-len(selected),"observed":sum(v!="unknown" for v in results.values()),
            "coverage_complete":sitemap_complete and len(selected)==len(discovered) and bool(discovered) and all(v!="unknown" for v in results.values()),
            "pages":results,"findings":findings,"actual_indexing_verified":False,"external_requests":0}

