// Offline synthetic regression only; never calls a SERP provider.
import assert from 'node:assert/strict';
const target = "example.invalid";
const norm = u => String(u || "").toLowerCase().replace(/^https?:\/\//, "").replace(/^www\./, "");
function observedSubstring(u) { return norm(u).includes(norm(target)); }
function hostnameCandidate(u, includeSubdomains = false) {
  try {
    const p = new URL(u);
    if (!["http:", "https:"].includes(p.protocol) || p.username || p.password) return false;
    const h = p.hostname.toLowerCase().replace(/^www\./, "");
    return h === target || (includeSubdomains && h.endsWith("." + target));
  } catch { return false; }
}
const cases = [
  ["exact","https://example.invalid/page",true],
  ["www","https://www.example.invalid/",true],
  ["substring_suffix","https://example.invalid.other.invalid/",false],
  ["substring_prefix","https://notexample.invalid/",false],
  ["foreign_path","https://other.invalid/example.invalid",false],
  ["foreign_query","https://other.invalid/?site=example.invalid",false],
  ["subdomain_strict","https://blog.example.invalid/",false],
  ["malformed","example.invalid not a url",false],
  ["userinfo","https://example.invalid@other.invalid/",false]
];
const report = cases.map(([id,url,expected]) => ({id,url,expected,observedSubstring:observedSubstring(url),hostnameCandidate:hostnameCandidate(url),candidatePassed:hostnameCandidate(url)===expected}));
const result={scope:"Local Node synthetic reproduction of visible substring predicate, not execution of complete n8n workflow",cases:report,originalFalsePositives:report.filter(r=>r.observedSubstring&&!r.expected).length,candidatePassed:report.filter(r=>r.candidatePassed).length,candidateSubdomainOptIn:hostnameCandidate("https://blog.example.invalid/",true)};
assert.equal(result.candidatePassed,cases.length);
assert.equal(result.originalFalsePositives,7);
assert.equal(result.candidateSubdomainOptIn,true);
console.log(JSON.stringify(result));
