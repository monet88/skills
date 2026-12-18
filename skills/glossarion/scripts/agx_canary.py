"""Canary for the agx Gemini Web gateway before a glossarion bulk chunk.

Sends one real chapter (or a built-in sample) through the local OpenAI-compatible
gateway and checks latency, paragraph parity and short web-refusal stubs.
Prints one JSON object; exit 0 = healthy, 1 = unhealthy, 2 = gateway unreachable.

    python agx_canary.py [--chapter chapter-12.txt] [--max-seconds 90] [--heal]
    python agx_canary.py --self-check
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

SAMPLE = "\n".join([
    "The rain had not stopped for three days.",
    "Ivan pulled his cloak tighter and stepped into the tavern.",
    '"You\'re late," the old man said without looking up.',
    '"The road was flooded."',
    "The fire crackled. Somewhere upstairs, a door slammed shut.",
    "He sat down across from the old man and placed the letter on the table.",
    '"Read it," Ivan said. "Then tell me it isn\'t true."',
    "The old man unfolded the paper slowly, his hands trembling.",
    "For a long moment, neither of them spoke.",
    '"So she is alive after all," the old man finally whispered.',
])
SYSTEM = ("Translate the English web novel text into natural Vietnamese. "
          "Output only HTML <p> paragraphs, one per source paragraph. No commentary.")


def gateway_key():
    env = open(os.path.expanduser(os.path.join("~", ".config", "agx", "gateway.env")), encoding="utf8").read()
    m = re.search(r"=\s*['\"]?(AIza[\w-]+|AQ\.[\w.-]+)", env)
    if not m:
        raise SystemExit("no API key found in ~/.config/agx/gateway.env (run `agx gateway init`)")
    return m.group(1)


def judge(src_paras, out_text, seconds, max_seconds):
    """Return (ok, reason) for one canary response."""
    out_paras = out_text.count("<p")
    if len(out_text) < 400:
        return False, "web_stub"  # Gemini Web refusals/errors arrive as short HTTP 200 bodies
    if src_paras >= 10 and abs(out_paras - src_paras) > max(1, src_paras // 10):
        return False, "paragraph_mismatch"
    if seconds > max_seconds:
        return False, "slow"
    return True, "ok"


def probe(base, key, model, text, timeout):
    body = {"model": model, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]}
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    t0 = time.time()
    out = json.load(urllib.request.urlopen(req, timeout=timeout))
    return out["choices"][0]["message"]["content"], time.time() - t0


def run_once(args, key, text, src_paras):
    try:
        out, secs = probe(args.base, key, args.model, text, args.timeout)
    except urllib.error.URLError as e:
        if isinstance(getattr(e, "reason", None), ConnectionRefusedError):
            return {"ok": False, "reason": "gateway_down", "detail": str(e)}
        return {"ok": False, "reason": "request_error", "detail": str(e)}
    except TimeoutError:
        return {"ok": False, "reason": "slow", "seconds": args.timeout}
    ok, reason = judge(src_paras, out, secs, args.max_seconds)
    res = {"ok": ok, "reason": reason, "seconds": round(secs, 1), "src_paras": src_paras,
           "out_paras": out.count("<p"), "out_chars": len(out)}
    if reason == "web_stub":
        res["stub_text"] = out[:200]
    return res


def self_check():
    good = "".join(f"<p>đoạn văn số {i} đủ dài để không bị coi là stub ngắn.</p>" for i in range(20))
    assert judge(20, good, 30, 90) == (True, "ok")
    assert judge(20, "I encountered an error doing what you asked. Could you try again?", 5, 90) == (False, "web_stub")
    assert judge(20, good[: len(good) // 2], 30, 90) == (False, "paragraph_mismatch")
    assert judge(20, good, 120, 90) == (False, "slow")
    assert judge(5, good, 30, 90) == (True, "ok")  # parity only enforced on >= 10 paragraphs
    print(json.dumps({"self_check": "pass"}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chapter", help="source chapter .txt to send (default: built-in 10-paragraph sample)")
    ap.add_argument("--base", default="http://127.0.0.1:18080/v1")
    ap.add_argument("--model", default="gemini-4-hydrogen")
    ap.add_argument("--max-seconds", type=float, default=90)
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument("--heal", action="store_true", help="on stub/slow: run `agx login --cdp -y` and retry once")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()
    if args.self_check:
        return self_check()

    text = open(args.chapter, encoding="utf8").read() if args.chapter else SAMPLE
    src_paras = len([p for p in text.split("\n") if p.strip()])
    key = gateway_key()
    res = run_once(args, key, text, src_paras)
    if not res["ok"] and args.heal and res["reason"] in ("web_stub", "slow", "paragraph_mismatch"):
        login = subprocess.run("agx login --cdp -y", shell=True, capture_output=True, text=True,
                               encoding="utf8", errors="replace")
        res = {**run_once(args, key, text, src_paras), "healed": True, "first_reason": res["reason"],
               "login_rc": login.returncode}
    if not res["ok"]:
        res["action"] = {
            "gateway_down": "start `agx gateway start -e low --feature-mode chat` as a persistent daemon",
            "web_stub": "run `agx login --cdp -y`, restart the gateway, rerun canary",
            "slow": "run `agx login --cdp -y`, restart the gateway, rerun canary; if still slow use config-free.json",
        }.get(res["reason"], "inspect the gateway log; fall back to config-free.json for this chunk")
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["ok"] else 2 if res["reason"] == "gateway_down" else 1)


if __name__ == "__main__":
    main()
