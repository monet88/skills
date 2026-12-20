"""Canary for the agx Gemini Web gateway before a glossarion bulk chunk.

Sends one real chapter (or a built-in sample) through the local OpenAI-compatible
gateway and checks latency, paragraph parity, output length and web-refusal replies.
Pass the novel's own system_prompt.md: a bare prompt can trigger Gemini Web's
copyright refusal (a long summary instead of a translation) on famous titles.
Prints one JSON object; exit 0 = healthy, 1 = unhealthy, 2 = gateway unreachable.

    python agx_canary.py [--chapter chapter-12.txt] [--system-file system_prompt.md] [--max-seconds 90] [--heal]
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
# Gemini Web follow-up chips; glossarion strips them from saved chapters (backend.py rx_elicitations)
ELICITATION_RX = re.compile(r"\s*<elicitationsgroup\b[^>]*>.*?</elicitationsgroup>\s*|\s*<elicitation\b[^>]*(?:/>|>.*?</elicitation>)\s*", re.I | re.S)


def gateway_key(agx_home=None):
    base = agx_home or os.environ.get("AGX_HOME", "").strip()
    env_path = (os.path.join(os.path.abspath(os.path.expanduser(base)), "gateway.env")
                if base else os.path.expanduser(os.path.join("~", ".config", "agx", "gateway.env")))
    env = open(env_path, encoding="utf8").read()
    m = re.search(r"=\s*['\"]?(AIza[\w-]+|AQ\.[\w.-]+)", env)
    if not m:
        raise SystemExit(f"no API key found in {env_path} (run `agx gateway init`)")
    return m.group(1)


def paragraphs(text):
    """Count <p> blocks, or non-empty lines when the reply is plain text."""
    text = ELICITATION_RX.sub("\n", text)
    if "<p" in text:
        return len(re.findall(r"<p[\s>]", text))
    return len([ln for ln in text.split("\n") if ln.strip()])


def judge(src_text, out_text, seconds, max_seconds):
    """Return (ok, reason) for one canary response."""
    src_paras, out_paras = paragraphs(src_text), paragraphs(out_text)
    plain = re.sub(r"<[^>]+>", "", ELICITATION_RX.sub("", out_text)).strip()
    if len(plain) < 400:
        return False, "web_stub"  # Gemini Web refusals/errors arrive as short HTTP 200 bodies
    if len(plain) < 0.6 * len(src_text):
        return False, "short_output"  # summary/refusal or truncation; real VI output is ~1.0-1.3x EN chars
    if src_paras >= 10:
        # Allow more slack upward: scraped chapters often pack multiple dialogue turns on one line.
        if src_paras - out_paras > max(2, src_paras // 10) or out_paras - src_paras > max(4, src_paras // 4):
            return False, "paragraph_mismatch"
    if seconds > max_seconds:
        return False, "slow"
    return True, "ok"


def head_paragraphs(text, max_paras):
    """Return at most the first max_paras non-empty paragraphs (0 = full text)."""
    if not max_paras or max_paras <= 0:
        return text
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return "\n\n".join(lines[:max_paras])


def probe(base, key, model, text, timeout, system=SYSTEM):
    body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}]}
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    t0 = time.time()
    out = json.load(urllib.request.urlopen(req, timeout=timeout))
    return out["choices"][0]["message"]["content"], time.time() - t0


def run_once(args, key, text, system):
    try:
        out, secs = probe(args.base, key, args.model, text, args.timeout, system)
    except urllib.error.URLError as e:
        if isinstance(getattr(e, "reason", None), ConnectionRefusedError):
            return {"ok": False, "reason": "gateway_down", "detail": str(e)}
        return {"ok": False, "reason": "request_error", "detail": str(e)}
    except TimeoutError:
        return {"ok": False, "reason": "slow", "seconds": args.timeout}
    ok, reason = judge(text, out, secs, args.max_seconds)
    res = {"ok": ok, "reason": reason, "seconds": round(secs, 1), "src_paras": paragraphs(text),
           "out_paras": paragraphs(out), "out_chars": len(out), "char_ratio": round(len(out) / len(text), 2),
           "elicitation_tail": bool(ELICITATION_RX.search(out))}
    if not ok and reason != "slow":
        res["preview"] = out[:200]
    return res


def self_check():
    src = "\n".join(f"English source paragraph number {i} with enough words in it." for i in range(20))
    good = "".join(f"<p>đoạn văn số {i} đủ dài để không bị coi là stub ngắn.</p>" for i in range(20))
    plain = "\n\n".join(f"đoạn văn số {i} đủ dài để không bị coi là stub ngắn." for i in range(20))
    assert judge(src, good, 30, 90) == (True, "ok")
    assert judge(src, plain, 30, 90) == (True, "ok")  # glossarion prompts reply in plain text
    assert judge(src, "I encountered an error doing what you asked. Could you try again?", 5, 90) == (False, "web_stub")
    assert judge(src, good[: len(good) // 2], 30, 90) == (False, "short_output")
    chips = '<ElicitationsGroup message="x"><Elicitation label="a" query="b"/></ElicitationsGroup>'
    assert judge(src, good + chips, 30, 90) == (True, "ok")  # full translation + chips: glossarion strips the tail
    summary = "<p>" + "Tóm tắt nội dung chương. " * 25 + "</p>" + chips  # >400 chars, far shorter than source
    assert judge(src, summary, 10, 90) == (False, "short_output")
    assert judge(src, "".join(f"<p>đoạn gộp dài hơn nhiều để đủ độ dài tổng {i} của bản dịch.</p>" * 2 for i in range(8)), 30, 90) == (False, "paragraph_mismatch")
    src25 = "\n".join(f"English source paragraph number {i} with enough words in it." for i in range(25))
    split29 = "".join(f"<p>đoạn văn số {i} đủ dài để không bị coi là stub ngắn.</p>" for i in range(29))
    split35 = "".join(f"<p>đoạn văn số {i} đủ dài để không bị coi là stub ngắn.</p>" for i in range(35))
    assert judge(src25, split29, 12, 90) == (True, "ok")  # multi-speaker line split on --max-paras 25
    assert judge(src25, split35, 12, 90) == (False, "paragraph_mismatch")
    assert judge(src, good, 120, 90) == (False, "slow")
    assert paragraphs(head_paragraphs(src, 12)) == 12
    assert head_paragraphs(src, 0) == src
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        open(os.path.join(td, "gateway.env"), "w", encoding="utf8").write("VERTEX_API_KEY=AIzaTestKey-123\n")
        assert gateway_key(td) == "AIzaTestKey-123"
    print(json.dumps({"self_check": "pass"}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chapter", help="source chapter .txt to send (default: built-in 10-paragraph sample)")
    ap.add_argument("--system-file", help="novel system_prompt.md to send (default: short built-in prompt)")
    ap.add_argument("--base", default="http://127.0.0.1:18080/v1")
    ap.add_argument("--model", default="gemini-helium")  # Gemini Web fast slot (Helium)
    ap.add_argument("--max-seconds", type=float, default=90)
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument("--max-paras", type=int, default=0, help="send only first N non-empty paragraphs (0 = full chapter)")
    ap.add_argument("--warmup", action="store_true", help="send a 1-line ping before timing to absorb gateway cold-start")
    ap.add_argument("--heal", action="store_true", help="on stub/slow: run `agx sync` and retry once (restart the gateway too: it caches session state)")
    ap.add_argument("--agx-home", help="isolated AGX_HOME dir for gateway.env and `agx sync` (default: ~/.config/agx)")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()
    if args.self_check:
        return self_check()

    raw_text = open(args.chapter, encoding="utf8").read() if args.chapter else SAMPLE
    text = head_paragraphs(raw_text, args.max_paras)
    system = open(args.system_file, encoding="utf8").read() if args.system_file else SYSTEM
    key = gateway_key(args.agx_home)
    if args.warmup:
        try:
            probe(args.base, key, args.model, "Reply OK.", 60, system="Reply OK.")
        except Exception:
            pass
    res = run_once(args, key, text, system)
    if not res["ok"] and args.heal and res["reason"] in ("web_stub", "slow"):
        child_env = {**os.environ, "AGX_HOME": os.path.abspath(os.path.expanduser(args.agx_home))} if args.agx_home else None
        login = subprocess.run("agx sync", shell=True, capture_output=True, text=True,
                               encoding="utf8", errors="replace", env=child_env)
        res = {**run_once(args, key, text, system), "healed": True, "first_reason": res["reason"],
               "login_rc": login.returncode}
    if not res["ok"]:
        res["action"] = {
            "gateway_down": "start `agx gateway start -e low --feature-mode chat` as a persistent daemon",
            "web_stub": "run `agx sync`, restart the gateway, rerun canary (`agx login --cdp-login` only if sync reports logged out)",
            "slow": "run `agx sync`, restart the gateway, rerun canary; if still slow use config-free.json",
            "short_output": "summary/refusal or truncation; rerun with --system-file, else use config-free.json or novel-trans",
        }.get(res["reason"], "inspect the gateway log; fall back to config-free.json for this chunk")
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["ok"] else 2 if res["reason"] == "gateway_down" else 1)


if __name__ == "__main__":
    main()
