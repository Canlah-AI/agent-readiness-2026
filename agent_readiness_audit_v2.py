"""Agent-readiness audit v2 (C551, 2026-11-09) — fixes to the 2026-08-11 whitepaper script.

Changes vs v1 (canlah-agent-readiness-audit.py, 2026-08-11), and nothing else:
  1. UA: browser User-Agent instead of "CanlahResearchBot/1.0" (bot UAs get filtered by some storefronts).
  2. Full page: no byte cap (v1 read only the first 260 KB; many PDPs are 0.5-5 MB and put JSON-LD late).
  2b. HTTP client: curl instead of urllib (urllib gets 429 on Shopify PDPs regardless of UA or rate).
  3. 429/503 (and network errors): retry with backoff, honouring Retry-After. If it still fails, or the
     page can't be fetched / no product page can be found, the check is recorded as None = UNKNOWN,
     never False. v1 turned every failed request into False ("没有").
  Plus politeness: 1.2 s spacing between requests to the same host, 4 workers (v1: 8, no spacing).
Detection logic (has_schema / validate_wellknown / parse_robots), brand list and PDP discovery regex
are copied verbatim from v1 so the numbers stay comparable.
Read-only GET. No auth, no forms, no writes.  Usage: python3 agent_readiness_audit_v2.py OUT_DIR
"""
from __future__ import annotations
import datetime, json, os, re, ssl, subprocess, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
TIMEOUT = 30
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
RETRY_STATUS = {429, 503, 502, 504}
BACKOFF = [5, 15, 30, 60]
LOG_LOCK = threading.Lock()
LOG_FH = None

def now(): return datetime.datetime.now().astimezone().isoformat(timespec="seconds")

def log(rec):
    with LOG_LOCK:
        LOG_FH.write(json.dumps(rec, ensure_ascii=False) + "\n"); LOG_FH.flush()

CLIENT = os.environ.get("CLIENT", "curl")   # set CLIENT=urllib via env to reproduce the urllib-with-retry control run

def _get_urllib(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA,
          "Accept": "text/html,application/xhtml+xml,text/plain,*/*", "Accept-Language": "en-US,en;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=CTX) as r:
            return r.status, r.read().decode("utf-8", "ignore"), None
    except urllib.error.HTTPError as e:
        ra = e.headers.get("Retry-After") if e.headers else None
        return e.code, "", (int(ra) if ra and ra.isdigit() else None)
    except Exception as e:
        return None, "", None

def _get_curl(url):
    # curl: Python urllib's client fingerprint gets HTTP 429 from Shopify product pages even with a
    # browser UA and a single request (tested 2026-11-09 on jackery.com / dreo.com); curl gets 200.
    p = subprocess.run(["curl", "-sS", "-L", "--max-redirs", "10", "-k", "--compressed", "--max-time", str(TIMEOUT), "-A", UA,
                        "-H", "Accept: text/html,application/xhtml+xml,text/plain,*/*", "-H", "Accept-Language: en-US,en;q=0.9",
                        "-D", "-", "-o", "-", "-w", "\n__STATUS__%{http_code}", url],   # -L: urllib follows redirects too
                       capture_output=True, errors="replace", text=True)
    out = p.stdout
    body, _, st = out.rpartition("\n__STATUS__")
    st = int(st) if st.strip().isdigit() and int(st) > 0 else None
    # strip header block(s)
    ra = None
    while body.startswith("HTTP/"):
        hdr, sep, rest = body.partition("\n\n")   # text=True turns CRLF into LF
        if not sep: break
        m = re.search(r"(?im)^retry-after:\s*(\d+)", hdr); ra = int(m.group(1)) if m else ra
        body = rest
    return st, body, ra

def fetch(url: str) -> tuple[int | None, str, int]:
    """Return (status, full_body, attempts). status None = network failure after retries. No byte cap."""
    st, body = None, ""
    get = _get_curl if CLIENT == "curl" else _get_urllib
    for attempt in range(1, len(BACKOFF) + 2):
        st, body, retry_after = get(url)
        log({"t": now(), "client": CLIENT, "url": url, "status": st, "attempt": attempt, "bytes": len(body) if st else 0})
        if st is not None and st not in RETRY_STATUS:
            return st, body, attempt
        if attempt <= len(BACKOFF):
            time.sleep(min(retry_after or BACKOFF[attempt - 1], 90))
    return st, body if st else "", attempt

#-- verbatim from v1 ---------------------------------------------------------
# Chinese cross-border DTC brands (出海 DTC) — the segment Canlah sells into.
BRANDS: list[tuple[str, str, str]] = [
    ("Anker", "www.anker.com", "3C配件"),
    ("Soundcore", "www.soundcore.com", "音频"),
    ("eufy", "www.eufy.com", "智能家居"),
    ("EcoFlow", "www.ecoflow.com", "储能"),
    ("Jackery", "www.jackery.com", "储能"),
    ("BLUETTI", "www.bluettipower.com", "储能"),
    ("Insta360", "www.insta360.com", "影像"),
    ("DJI", "www.dji.com", "影像"),
    ("SmallRig", "www.smallrig.com", "影像配件"),
    ("Ugreen", "www.ugreen.com", "3C配件"),
    ("Baseus", "www.baseus.com", "3C配件"),
    ("Roborock", "us.roborock.com", "清洁电器"),
    ("Dreame", "www.dreametech.com", "清洁电器"),
    ("Narwal", "www.narwal.com", "清洁电器"),
    ("Tineco", "www.tineco.com", "清洁电器"),
    ("Govee", "us.govee.com", "智能照明"),
    ("Aqara", "www.aqara.com", "智能家居"),
    ("SwitchBot", "www.switch-bot.com", "智能家居"),
    ("Laifen", "www.laifentech.com", "个护"),
    ("Dreo", "www.dreo.com", "家电"),
    ("Segway", "store.segway.com", "出行"),
    ("Shokz", "shokz.com", "音频"),
    ("EDIFIER", "www.edifier.com", "音频"),
    ("1MORE", "www.1more.com", "音频"),
    ("Lenovo", "www.lenovo.com", "IT"),
    ("SHEIN", "us.shein.com", "服饰"),
    ("Temu", "www.temu.com", "综合"),
    ("Cider", "www.shopcider.com", "服饰"),
    ("Halara", "thehalara.com", "服饰"),
    ("Cupshe", "www.cupshe.com", "服饰"),
    ("Urbanic", "www.urbanic.com", "服饰"),
    ("Quince", "www.quince.com", "服饰"),
    ("Oladance", "www.oladance.com", "音频"),
    ("VESSI", "vessi.com", "鞋履"),
    ("Chuwi", "www.chuwi.com", "IT"),
    ("Xreal", "www.xreal.com", "AR"),
    ("Rokid", "global.rokid.com", "AR"),
    ("AGM", "www.agmmobile.com", "手机"),
    ("Oukitel", "www.oukitel.com", "手机"),
    ("Hohem", "www.hohem.com", "影像配件"),
    ("Zhiyun", "www.zhiyun-tech.com", "影像配件"),
    ("Creality", "www.creality.com", "3D打印"),
    ("Elegoo", "www.elegoo.com", "3D打印"),
    ("Bambu Lab", "bambulab.com", "3D打印"),
    ("ATOMSTACK", "www.atomstack.com", "激光"),
    ("XTOOL", "www.xtool.com", "激光"),
    ("Oclean", "www.oclean.com", "个护"),
    ("Renpho", "www.renpho.com", "健康"),
    ("Wyze", "www.wyze.com", "智能家居"),
    ("VTOMAN", "vtoman.com", "储能"),
]

WELL_KNOWN = {
    "ucp": "/.well-known/ucp",
    "agent_payments": "/.well-known/agent-payments",
    "llms_txt": "/llms.txt",
    "ai_plugin": "/.well-known/ai-plugin.json",
    "mcp": "/.well-known/mcp.json",
}

AI_AGENTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot",
             "Google-Extended", "PerplexityBot", "Perplexity-User", "Bytespider", "Amazonbot"]




def parse_robots(text: str) -> dict[str, str]:
    """Return {agent: 'allow'|'disallow-all'|'partial'} for AI agents named in robots.txt."""
    out: dict[str, str] = {}
    blocks = re.split(r"(?im)^\s*user-agent\s*:", text)
    for block in blocks[1:]:
        lines = block.splitlines()
        if not lines:
            continue
        agent = lines[0].strip()
        rules = [l.strip() for l in lines[1:] if re.match(r"(?i)^\s*(dis)?allow\s*:", l)]
        if not any(a.lower() == agent.lower() for a in AI_AGENTS):
            continue
        disallow_all = any(re.match(r"(?i)^disallow\s*:\s*/\s*$", r) for r in rules)
        out[agent] = "disallow-all" if disallow_all else ("partial" if rules else "allow")
    return out


def has_schema(html: str, types: list[str]) -> bool:
    for m in re.finditer(r'(?is)<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html):
        blob = m.group(1)
        if any(f'"{t}"' in blob or f"'{t}'" in blob for t in types):
            return True
    # microdata fallback
    return any(re.search(rf'(?i)itemtype=["\'][^"\']*schema\.org/{t}\b', html) for t in types)


def looks_like_html(body: str) -> bool:
    head = body.lstrip()[:400].lower()
    return "<!doctype html" in head or "<html" in head


def validate_wellknown(key: str, status: int | None, body: str) -> tuple[bool, str]:
    """A 200 is not a hit. Validate the payload actually is what the path promises.

    Returns (is_real, note). Soft-404s — SPA catch-alls returning the homepage with
    status 200 — are the dominant failure mode and must be rejected on shape.
    """
    if not status or status >= 400:
        return False, f"http {status}"
    if not body.strip():
        return False, "empty body"
    if looks_like_html(body):
        return False, "soft-404 (HTML returned for a non-HTML path)"

    if key in ("ucp", "ai_plugin", "mcp", "agent_payments"):
        try:
            parsed = json.loads(body)
        except Exception:
            return False, "not valid JSON"
        if not isinstance(parsed, dict):
            return False, "JSON is not an object"
        if key == "ucp" and not ({"ucp", "version", "supported_versions"} & set(parsed)):
            return False, "JSON lacks any UCP key"
        return True, "valid JSON manifest"

    if key == "llms_txt":
        # a real llms.txt is markdown-ish plain text, conventionally with headings/links
        if len(body.strip()) < 20:
            return False, "too short to be meaningful"
        return True, "plain-text llms.txt"

    return True, "ok"


#-- end verbatim --------------------------------------------------------------

def unknown_status(st):  # cannot tell = blocked / rate-limited / server error / network
    return st is None or st in RETRY_STATUS or st in (401, 403) or st >= 500

def audit(entry):
    brand, host, vertical = entry
    base = f"https://{host}"
    rec = {"brand": brand, "domain": host, "vertical": vertical, "checked_at": now()}
    gap = lambda: time.sleep(1.2)
    status, home, att = fetch(base + "/"); gap()
    rec["home_status"], rec["home_attempts"], rec["home_bytes"] = status, att, len(home)
    rec["reachable"] = status is not None and status < 400
    rec["wellknown_notes"] = {}
    for key, path in WELL_KNOWN.items():
        st, body, att = fetch(base + path); gap()
        if unknown_status(st):
            rec[key] = None; rec["wellknown_notes"][key] = f"{st} · UNKNOWN after {att} attempt(s)"; continue
        ok, note = validate_wellknown(key, st, body[:40_000])
        rec[key] = ok; rec["wellknown_notes"][key] = f"{st} · {note}"
        if key == "ucp" and ok:
            m = re.search(r'https?://([a-z0-9.\-]+\.myshopify\.com)', body, re.I)
            rec["ucp_served_by"] = "shopify" if m else "self/other"
            v = re.search(r'"version"\s*:\s*"([^"]+)"', body); rec["ucp_version"] = v.group(1) if v else ""
    st, robots, _ = fetch(base + "/robots.txt"); gap()
    if unknown_status(st):
        rec["robots_found"] = None; rec["ai_agents_named"] = None; rec["ai_agents_blocked"] = None; rec["ai_policy"] = {}
    else:
        rec["robots_found"] = st < 400
        policy = parse_robots(robots) if (st < 400 and robots) else {}
        rec["ai_agents_named"] = len(policy); rec["ai_agents_blocked"] = sum(1 for v in policy.values() if v == "disallow-all")
        rec["ai_policy"] = policy
    home_ok = rec["reachable"] and bool(home)
    for k, types in (("product_schema_home", ["Product", "Offer", "ItemList"]), ("org_schema", ["Organization", "Brand", "WebSite"]),
                     ("faq_schema", ["FAQPage", "QAPage"])):
        rec[k] = has_schema(home, types) if home_ok else None
    # PDP discovery: same regex as v1 (first match on the FULL homepage)
    prod_url = ""
    if home_ok:
        m = re.search(r'(?i)href=["\'](/(?:products?|shop|collections/[^"\']+/products)/[^"\'#?]+)', home)
        if m: prod_url = base + m.group(1)
    rec["product_page"], rec["pdp_source"] = prod_url, ("home-link" if prod_url else "")
    for k in ("product_schema_pdp", "faq_schema_pdp", "review_schema_pdp"): rec[k] = None
    if not prod_url:
        rec["pdp_note"] = "UNKNOWN: homepage unreachable" if not home_ok else "UNKNOWN: no product link found on homepage"
        return rec
    pst, phtml, patt = fetch(prod_url)
    rec["pdp_status"], rec["pdp_attempts"], rec["pdp_bytes"] = pst, patt, len(phtml)
    if pst is None or pst >= 400 or not phtml:
        rec["pdp_note"] = f"UNKNOWN: PDP http {pst} after {patt} attempt(s)"; return rec
    rec["product_schema_pdp"] = has_schema(phtml, ["Product", "Offer"])
    rec["faq_schema_pdp"] = has_schema(phtml, ["FAQPage", "QAPage"])
    rec["review_schema_pdp"] = has_schema(phtml, ["AggregateRating", "Review"])
    # what v1 would have seen: same page, first 260 KB only
    rec["v1_cap_product"] = has_schema(phtml[:260_000], ["Product", "Offer"])
    rec["v1_cap_review"] = has_schema(phtml[:260_000], ["AggregateRating", "Review"])
    rec["pdp_note"] = "ok"
    return rec

def main():
    global LOG_FH
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M")
    LOG_FH = open(out / f"requests-{stamp}.jsonl", "w")
    t0 = now()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(audit, BRANDS))
    t1 = now()
    (out / f"results-{stamp}.json").write_text(json.dumps({"started": t0, "finished": t1, "script": "agent_readiness_audit_v2.py",
        "results": results}, ensure_ascii=False, indent=1), encoding="utf-8")
    reach = [r for r in results if r["reachable"]]
    print(f"window {t0} -> {t1}  audited={len(results)} reachable={len(reach)}")
    for key in ["ucp", "agent_payments", "llms_txt", "ai_plugin", "mcp", "org_schema",
                "product_schema_pdp", "review_schema_pdp", "faq_schema_pdp"]:
        y = sum(1 for r in reach if r.get(key) is True); n = sum(1 for r in reach if r.get(key) is False)
        u = len(reach) - y - n
        print(f"  {key:20} yes={y:2}/{len(reach)} ({y/len(reach):.1%})  no={n:2}  unknown={u:2}  yes/known={y}/{y+n}" + (f" ({y/(y+n):.1%})" if y+n else ""))
    nm = sum(1 for r in reach if (r.get("ai_agents_named") or 0) > 0)
    print(f"  robots names AI agent {nm}/{len(reach)}")
    print("saved", out)

if __name__ == "__main__":
    main()
