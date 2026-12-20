"""Read live Gemini Web 5h and weekly quotas for agx profiles via UsagePageQuery.

Uses the persisted GraphQL query from gemini.google.com/usage (cookie-only, no XSRF).
Read-only: sends 1 GET per profile and never prints cookies or secrets.

    python agx_quota.py
    python agx_quota.py --agx-home D:\\agx-profiles\\gocphongthuy --json
    python agx_quota.py --self-check
"""
import argparse
import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

USAGE_SIG = "2/5lDNmBrHIZkSoin7wYb4bP/STTnKMgWgTsrorauoKeg="
USAGE_VARS = json.dumps({
    "g1Request": {"entrypoints": ["GEMINI_USAGE_SETTINGS_UPGRADE_BANNER"]},
    "workspaceRequest": {"recommendationsForSurfaceRequests": []},
    "includeUsageLimits": True,
}, separators=(",", ":"))
USAGE_URL = "https://gemini.google.com/_/BardChatUi/graphql/schemas/GEMINI_WEB_GRAPHQL/executeQuery?" + urllib.parse.urlencode({
    "query_signature": USAGE_SIG,
    "variables": USAGE_VARS,
})
VN_TZ = dt.timezone(dt.timedelta(hours=7))
DEFAULT_PROFILES_ROOT = Path(r"D:\agx-profiles")


def load_cookie_header(path):
    """Parse Netscape cookies.txt or raw Cookie header into a Cookie request header."""
    txt = Path(path).read_text(encoding="utf-8", errors="ignore").strip()
    if "\t" in txt and not txt.startswith("Cookie:"):
        pairs = []
        for line in txt.splitlines():
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) >= 7:
                pairs.append(f"{parts[5]}={parts[6]}")
        return "; ".join(pairs)
    return txt.removeprefix("Cookie:").strip()


def parse_usage_response(body, now_utc=None):
    """Extract tier and pools from a Gemini Web UsagePageQuery response body."""
    cleaned = body.strip()
    if cleaned.startswith(")]}'"):
        cleaned = cleaned[4:].strip()
    chunks = json.loads(cleaned)
    if not isinstance(chunks, list):
        chunks = [chunks]
    info = None
    rejection = None
    for ch in chunks:
        viewer = ((ch or {}).get("data") or {}).get("viewer") or {}
        if not rejection:
            rejection = (viewer.get("status") or {}).get("rejectionReason")
        cand = ((viewer.get("if_can_see_usage_limits") or {}).get("rpcs") or {}).get("getUsageInfo")
        if not cand:
            cand = (viewer.get("rpcs") or {}).get("getUsageInfo")
        if cand:
            info = cand
            break
    if not info:
        return {"ok": False, "error": rejection or "no_usage_info"}
    now = now_utc or dt.datetime.now(dt.timezone.utc)
    pools = []
    for pool in info.get("pools") or []:
        pct = pool.get("percentageUsed")
        rst = (pool.get("gxu") or {}).get("windowRefreshesAt")
        rst_vn = None
        rem_sec = None
        if rst:
            t = dt.datetime.fromisoformat(rst.replace("Z", "+00:00"))
            rst_vn = t.astimezone(VN_TZ).strftime("%Y-%m-%d %H:%M:%S +07")
            rem_sec = max(0, int((t - now).total_seconds()))
        pools.append({
            "pool": pool.get("poolType"),
            "used_percent": round(pct * 100, 1) if isinstance(pct, (int, float)) else None,
            "resets_at": rst,
            "resets_at_vn": rst_vn,
            "resets_in_sec": rem_sec,
        })
    return {"ok": True, "tier": info.get("subscriptionTier"), "pools": pools}


def fetch_profile(name, home_dir):
    cookie_path = Path(home_dir) / "cookie.txt"
    if not cookie_path.exists():
        return {"profile": name, "home": str(home_dir), "ok": False, "error": "missing_cookie"}
    try:
        cookie = load_cookie_header(cookie_path)
        req = urllib.request.Request(USAGE_URL, headers={
            "Cookie": cookie,
            "Accept": "application/json",
            "Origin": "https://gemini.google.com",
            "Referer": "https://gemini.google.com/usage",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        })
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read().decode("utf-8", errors="replace")
        parsed = parse_usage_response(body)
        return {"profile": name, "home": str(home_dir), **parsed}
    except Exception as e:
        return {"profile": name, "home": str(home_dir), "ok": False, "error": f"{type(e).__name__}: {e}"}


def discover_profiles(explicit):
    if explicit:
        return [(Path(p).name, Path(p).expanduser().resolve()) for p in explicit]
    out = [("default", Path.home() / ".config" / "agx")]
    if DEFAULT_PROFILES_ROOT.exists():
        for d in sorted(DEFAULT_PROFILES_ROOT.iterdir()):
            if d.is_dir() and (d / "cookie.txt").exists():
                out.append((d.name, d))
    return out


def fmt_rem(sec):
    if sec is None:
        return "-"
    return f"{sec // 3600}h {(sec % 3600) // 60}m"


def self_check():
    import tempfile
    raw_netscape = "# Netscape HTTP Cookie File\n.google.com\tTRUE\t/\tTRUE\t0\tSID\tabc\n.google.com\tTRUE\t/\tTRUE\t0\tSAPISID\txyz\n"
    with tempfile.TemporaryDirectory() as td:
        cp = Path(td) / "cookie.txt"
        cp.write_text(raw_netscape, encoding="utf-8")
        assert load_cookie_header(cp) == "SID=abc; SAPISID=xyz"
        cp.write_text("Cookie: SID=1; HSID=2", encoding="utf-8")
        assert load_cookie_header(cp) == "SID=1; HSID=2"
    now = dt.datetime(2026, 12, 20, 10, 0, 0, tzinfo=dt.timezone.utc)
    sample = ")]}'\n" + json.dumps([{
        "data": {"viewer": {"if_can_see_usage_limits": {"rpcs": {"getUsageInfo": {
            "subscriptionTier": "TIER1",
            "pools": [
                {"poolType": "GXU_FIVE_HOURLY", "percentageUsed": 0.34, "gxu": {"windowRefreshesAt": "2026-12-20T14:21:09Z"}},
                {"poolType": "GXU_WEEKLY", "percentageUsed": 0.017, "gxu": {"windowRefreshesAt": "2026-12-25T07:21:09Z"}},
            ],
        }}}}}
    }])
    res = parse_usage_response(sample, now_utc=now)
    assert res["ok"] is True and res["tier"] == "TIER1"
    assert res["pools"][0]["used_percent"] == 34.0
    assert res["pools"][0]["resets_at_vn"] == "2026-12-20 21:21:09 +07"
    assert res["pools"][0]["resets_in_sec"] == 4 * 3600 + 21 * 60 + 9
    denied = parse_usage_response(json.dumps([{"data": {"viewer": {"status": {"rejectionReason": "UNAUTHENTICATED"}}}}]))
    assert denied == {"ok": False, "error": "UNAUTHENTICATED"}
    assert fmt_rem(3661) == "1h 1m"
    print(json.dumps({"self_check": "pass"}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agx-home", action="append", help="AGX_HOME dir (repeatable; default auto-scans ~/.config/agx and D:\\agx-profiles\\*)")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()
    if args.self_check:
        return self_check()
    results = [fetch_profile(name, home) for name, home in discover_profiles(args.agx_home)]
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return
    for r in results:
        if not r["ok"]:
            print(f"[{r['profile']}] ERROR: {r['error']}")
            continue
        print(f"[{r['profile']}] {r.get('tier')}")
        for p in r["pools"]:
            pct = f"{p['used_percent']}%" if p["used_percent"] is not None else "-"
            rst = f"{p['resets_at_vn']} (in {fmt_rem(p['resets_in_sec'])})" if p["resets_at_vn"] else "-"
            print(f"  {p['pool']:<18} used={pct:>6}  reset={rst}")


if __name__ == "__main__":
    main()
