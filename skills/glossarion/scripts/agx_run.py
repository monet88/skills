"""Resumable chunk runner for glossarion + agx gateway with downgrade watchdog.

Restarts the gateway with `agx sync` (and `agx login --cdp -y` if logged out)
before every chunk, writes a separate append-mode log per chunk/pass so request
telemetry is never overwritten, runs agx_canary.py, and kills glossarion early on
two consecutive replies from a downgraded model (anything != --expected-model).

    python agx_run.py --source-epub book.epub --source-dir raw_dir \
        --glossary book_glossary.csv --prompt-file system_prompt.md \
        --workspace D:\\Novel-Translate\\slug --range 1-100 --log-dir logs
    python agx_run.py --self-check
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path

POST_RX = re.compile(r"^(\d\d:\d\d:\d\d)\s+POST\s+\S+\s+\[[^\]]*->\s*([^\]]+)\]\s+->\s+(\d+)\s+\(([\d.]+)s\)", re.M)


def parse_post_lines(text):
    """Return list of (hh:mm:ss, model, status, seconds) from gateway log text."""
    return [(m.group(1), m.group(2).strip(), int(m.group(3)), float(m.group(4))) for m in POST_RX.finditer(text)]


def is_degraded(posts, expected_model, streak=2):
    """True when the last `streak` POST replies came from anything other than expected_model."""
    if len(posts) < streak:
        return False
    return all(model.lower() != expected_model.lower() for _, model, _, _ in posts[-streak:])


def chapters_after_bad_posts(posts, expected_model, file_mtimes, run_date, start_ts=None):
    """Return sorted chapter numbers whose response file mtime falls within [-1s, +5s] of a bad POST."""
    hits = set()
    for ts, model, _, _ in posts:
        if model.lower() == expected_model.lower():
            continue
        post_dt = dt.datetime.combine(run_date, dt.time.fromisoformat(ts)).timestamp()
        # Handle runs that cross midnight so 00:00:xx maps to the next day.
        if start_ts is not None and post_dt < start_ts - 60:
            post_dt += 86400
        for ch, mtime in file_mtimes.items():
            if post_dt - 1.0 <= mtime <= post_dt + 5.0:
                hits.add(ch)
    return sorted(hits)


def resolve_output_dir(workspace, source_epub):
    """glossarion writes into <ws>/<stem> when <ws> is not already a slug workspace."""
    ws = Path(workspace)
    stem = Path(source_epub).stem
    if (ws / "translation_progress.json").exists() or ws.name == stem:
        return ws
    return ws / stem


def pending_chapters(progress_path, start, end):
    if not Path(progress_path).exists():
        return list(range(start, end + 1))
    data = json.load(open(progress_path, encoding="utf8"))
    done = {v.get("actual_num") for v in (data.get("chapters") or {}).values() if v.get("status") == "completed"}
    return [n for n in range(start, end + 1) if n not in done]


def reset_chapters(progress_path, nums):
    p = Path(progress_path)
    if not nums or not p.exists():
        return 0
    data = json.load(open(p, encoding="utf8"))
    targets, changed = set(nums), 0
    for v in (data.get("chapters") or {}).values():
        if v.get("actual_num") in targets and v.get("status") == "completed":
            v["status"] = "qa_failed"
            changed += 1
    json.dump(data, open(p, "w", encoding="utf8"), ensure_ascii=False, indent=2)
    return changed


def stamp(log_dir, msg):
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    with open(Path(log_dir) / "timing.txt", "a", encoding="utf8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def wait_port(host, port, timeout=40):
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket() as s:
            s.settimeout(1)
            if s.connect_ex((host, port)) == 0:
                return True
        time.sleep(1)
    return False


def stop_proc(proc):
    if proc and proc.poll() is None:
        if os.name == "nt":
            # Kill the full tree so .cmd wrappers (agx.cmd) do not orphan child processes.
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


def exe(name):
    return shutil.which(name) or name


def agx_env(agx_home):
    """Return a child env with AGX_HOME pinned, or None to inherit the default."""
    if not agx_home:
        return None
    return {**os.environ, "AGX_HOME": str(Path(agx_home).expanduser().resolve())}


def sync_and_start_gateway(gw_log_path, log_dir, port, agx_home=None):
    agx_bin = exe("agx")
    env = agx_env(agx_home)
    sync_out = subprocess.run([agx_bin, "sync"], capture_output=True, text=True, encoding="utf8", errors="replace", env=env)
    (Path(log_dir) / "sync.log").write_text(sync_out.stdout + sync_out.stderr, encoding="utf8")
    if "Auth status: not logged in" in (sync_out.stdout + sync_out.stderr):
        stamp(log_dir, "session logged out -> agx login --cdp -y")
        login = subprocess.run([agx_bin, "login", "--cdp", "-y"], capture_output=True, text=True, encoding="utf8", errors="replace", env=env)
        (Path(log_dir) / "login.log").write_text(login.stdout + login.stderr, encoding="utf8")
        subprocess.run([agx_bin, "sync"], capture_output=True, env=env)
    # Append mode keeps telemetry across retries inside the same chunk log.
    gw_f = open(gw_log_path, "a", encoding="utf8")
    proc = subprocess.Popen(
        [agx_bin, "gateway", "start", "--port", str(port), "-e", "low", "--feature-mode", "chat"],
        stdout=gw_f, stderr=subprocess.STDOUT, env=env,
    )
    if not wait_port("127.0.0.1", port):
        stop_proc(proc)
        gw_f.close()
        raise RuntimeError(f"gateway did not start on port {port}")
    return proc, gw_f


def missing_in_epub(source_epub, source_dir, start, end):
    """Return sorted chapter numbers in [start, end] present as .txt on disk but absent from EPUB."""
    src_nums = set()
    for fp in Path(source_dir).glob("chapter-*.txt"):
        m = re.match(r"^chapter-(\d+)\.txt$", fp.name)
        if m and start <= int(m.group(1)) <= end:
            src_nums.add(int(m.group(1)))
    epub_nums = set()
    with zipfile.ZipFile(source_epub) as zf:
        for name in zf.namelist():
            low = name.lower()
            if not low.endswith((".xhtml", ".html")) or any(k in low for k in ("nav", "toc", "cover")):
                continue
            m = re.search(r"(\d+)", Path(name).stem)
            if m:
                epub_nums.add(int(m.group(1)))
    return sorted(src_nums - epub_nums)


STREAM_FLAGS = ("enable_streaming", "allow_batch_stream_logs", "allow_authgpt_batch_stream_logs", "stream_thinking_logs")


def check_agx_config(config_path, glossary_path):
    """Return preflight error strings for an agx config/glossary pair."""
    cfg_p = Path(config_path).resolve()
    errors = []
    if any(part.lower() in ("_agx-logs", "_agx-test") for part in cfg_p.parts):
        errors.append(f"config must not live inside log/test dir: {cfg_p}")
    try:
        cfg = json.loads(cfg_p.read_text(encoding="utf8"))
    except Exception as e:
        return errors + [f"cannot read config JSON {cfg_p}: {e}"]
    bad_flags = [k for k in STREAM_FLAGS if cfg.get(k) is not False]
    if bad_flags:
        errors.append(f"streaming flags must be explicitly false in {cfg_p.name}: {bad_flags}")
    gl_p = Path(glossary_path).resolve()
    dir_parts_low = [pt.lower() for pt in gl_p.parts[:-1]]
    if "glossary" in dir_parts_low:
        gl_root = Path(*gl_p.parts[: dir_parts_low.index("glossary")])
        if gl_root != cfg_p.parent:
            errors.append(f"config dir {cfg_p.parent} does not match Glossary parent {gl_root} (glossarion writes Glossary/ beside -c)")
    return errors


def pid_alive(pid):
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(k32.GetExitCodeProcess(h, ctypes.byref(code)) and code.value == 259)  # STILL_ACTIVE
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def acquire_run_lock(lock_path):
    """Create a PID lockfile atomically; reclaim it only when the recorded PID is dead."""
    p = Path(lock_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf8") as f:
                f.write(str(os.getpid()))
            return
        except FileExistsError:
            try:
                old_pid = int(p.read_text(encoding="utf8").strip())
            except Exception:
                old_pid = 0
            if old_pid and pid_alive(old_pid):
                raise RuntimeError(f"another agx_run is active (pid={old_pid}, lock={p})")
            p.unlink(missing_ok=True)
    raise RuntimeError(f"could not acquire lock: {p}")


def canary_probes(source_dir, todo):
    """Return up to two existing chapter files followed by None (built-in SAMPLE)."""
    probes = []
    for n in todo[:2]:
        p = Path(source_dir) / f"chapter-{n}.txt"
        if p.exists():
            probes.append(p)
    probes.append(None)
    return probes


def canary_should_fallback(rc, stdout):
    """Retry next probe only on content-level refusal/summary, not gateway down or slow."""
    if rc != 1:
        return False
    try:
        return json.loads(stdout).get("reason") in ("web_stub", "short_output")
    except Exception:
        return False


def run_chunk(args, a, b, pass_num, canary_script):
    ws = resolve_output_dir(args.workspace, args.source_epub)
    progress = ws / "translation_progress.json"
    gw_log = Path(args.log_dir) / f"gateway-{a}-{b}-p{pass_num}.log"
    todo = pending_chapters(progress, a, b)
    if not todo:
        return "done", []
    gw_proc, gw_f = sync_and_start_gateway(gw_log, args.log_dir, args.port, agx_home=args.agx_home)
    try:
        probes = canary_probes(args.source_dir, todo)
        canary_path = Path(args.log_dir) / f"canary-{a}-{b}-p{pass_num}.json"
        c_res = None
        for idx, ch_file in enumerate(probes):
            canary_cmd = [sys.executable, "-X", "utf8", str(canary_script),
                          "--system-file", args.prompt_file, "--base", f"http://127.0.0.1:{args.port}/v1",
                          "--model", args.model.removeprefix("agx/"),
                          "--max-paras", str(args.canary_max_paras)]
            if args.agx_home:
                canary_cmd += ["--agx-home", str(Path(args.agx_home).expanduser().resolve())]
            if ch_file is not None:
                canary_cmd += ["--chapter", str(ch_file)]
            if idx == 0:
                canary_cmd.append("--warmup")
            c_res = subprocess.run(canary_cmd, capture_output=True, text=True, encoding="utf8", errors="replace")
            canary_path.write_text(c_res.stdout or c_res.stderr, encoding="utf8")
            if c_res.returncode == 0:
                break
            if idx + 1 < len(probes) and canary_should_fallback(c_res.returncode, c_res.stdout):
                label = ch_file.name if ch_file else "SAMPLE"
                stamp(args.log_dir, f"CHUNK {a}-{b} p{pass_num} canary {label} refused -> trying next probe")
                continue
            return "canary_failed", todo

        run_date = dt.date.today()
        tr_cmd = [exe("glossarion"), "--json", "novel", "translate", "-i", args.source_epub, "-g", args.glossary,
                  "-c", args.config, "-m", args.model, "--prompt-file", args.prompt_file, "-o", args.workspace,
                  "-t", args.target_lang, "-r", f"{a}-{b}", "--temperature", str(args.temperature), "--relations",
                  "--parallel-chapters", "1", "--delay", args.delay, "--context-mode", "off",
                  "--no-compile-epub", "--no-qa-scan"]
        out_f = open(Path(args.log_dir) / f"tr-{a}-{b}-p{pass_num}.json", "w", encoding="utf8")
        err_f = open(Path(args.log_dir) / f"tr-{a}-{b}-p{pass_num}.log", "w", encoding="utf8")
        tr_proc = subprocess.Popen(tr_cmd, stdout=out_f, stderr=err_f)
        degraded = threading.Event()
        stop_watch = threading.Event()

        def watch():
            while not stop_watch.wait(15):
                if tr_proc.poll() is not None:
                    return
                posts = parse_post_lines(gw_log.read_text(encoding="utf8", errors="ignore"))
                if is_degraded(posts, args.expected_model, streak=2):
                    degraded.set()
                    stop_proc(tr_proc)
                    return

        t0 = time.time()
        wt = threading.Thread(target=watch, daemon=True)
        wt.start()
        tr_proc.wait()
        stop_watch.set()
        wt.join(timeout=2)
        out_f.close()
        err_f.close()

        posts = parse_post_lines(gw_log.read_text(encoding="utf8", errors="ignore"))
        mtimes = {}
        for fp in ws.glob("response_chapter-*.html"):
            m = re.search(r"(\d+)\.html$", fp.name)
            if m:
                mtimes[int(m.group(1))] = fp.stat().st_mtime
        bad = chapters_after_bad_posts(posts, args.expected_model, mtimes, run_date, start_ts=t0)
        if bad:
            n_reset = reset_chapters(progress, bad)
            stamp(args.log_dir, f"CHUNK {a}-{b} p{pass_num} non-{args.expected_model} reset: {bad} ({n_reset})")
        left = pending_chapters(progress, a, b)
        state = "degraded" if degraded.is_set() or bad else "ok"
        stamp(args.log_dir, f"CHUNK {a}-{b} p{pass_num} state={state} secs={int(time.time()-t0)} pending={left}")
        return state, left
    finally:
        stop_proc(gw_proc)
        gw_f.close()


def canary_retry_sleep(canary_path):
    """Sleep 60s on a transient 'slow' spike, 600s on stub/refusal/outage."""
    try:
        reason = json.loads(Path(canary_path).read_text(encoding="utf8")).get("reason")
    except Exception:
        reason = None
    return 60 if reason == "slow" else 600


def self_check():
    sample = (
        "06:21:14 POST /v1/chat/completions [gemini-helium -> Helium] -> 200 (21.10s)\n"
        "06:21:27 POST /v1/chat/completions [gemini-helium -> 3.5 Flash-Lite] -> 200 (9.28s)\n"
        "06:21:40 POST /v1/chat/completions [gemini-helium -> 3.5 Flash-Lite] -> 200 (9.61s)\n"
    )
    posts = parse_post_lines(sample)
    assert len(posts) == 3 and posts[0][1] == "Helium" and posts[2][3] == 9.61
    assert is_degraded(posts[:1], "Helium") is False
    assert is_degraded(posts[:2], "Helium") is False
    assert is_degraded(posts, "Helium") is True
    today = dt.date(2026, 12, 19)
    t_ok = dt.datetime(2026, 12, 19, 6, 21, 15).timestamp()
    t_bad1 = dt.datetime(2026, 12, 19, 6, 21, 28).timestamp()
    t_bad2 = dt.datetime(2026, 12, 19, 6, 21, 41).timestamp()
    assert chapters_after_bad_posts(posts, "Helium", {1038: t_ok, 1039: t_bad1, 1040: t_bad2}, today) == [1039, 1040]
    next_day = dt.datetime(2026, 12, 20, 0, 0, 11).timestamp()
    start_ts = dt.datetime(2026, 12, 19, 23, 50, 0).timestamp()
    assert chapters_after_bad_posts([("00:00:10", "3.5 Flash-Lite", 200, 9.0)], "Helium", {5: next_day}, today, start_ts=start_ts) == [5]
    assert resolve_output_dir("D:/NT/my-book", "D:/src/my-book.epub") == Path("D:/NT/my-book")
    assert resolve_output_dir("D:/tmp/ws", "D:/src/my-book.epub") == Path("D:/tmp/ws/my-book")
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p_slow = Path(td) / "slow.json"
        p_slow.write_text('{"ok": false, "reason": "slow"}', encoding="utf8")
        p_stub = Path(td) / "stub.json"
        p_stub.write_text('{"ok": false, "reason": "web_stub"}', encoding="utf8")
        assert canary_retry_sleep(p_slow) == 60
        assert canary_retry_sleep(p_stub) == 600
        assert canary_retry_sleep(Path(td) / "missing.json") == 600
        src_d = Path(td) / "src"
        src_d.mkdir()
        (src_d / "chapter-1.txt").write_text("hi", encoding="utf8")
        (src_d / "chapter-2.txt").write_text("hi", encoding="utf8")
        ep = Path(td) / "book.epub"
        with zipfile.ZipFile(ep, "w") as zf:
            zf.writestr("OEBPS/Text/chapter-001.xhtml", "<html/>")
            zf.writestr("OEBPS/nav.xhtml", "<html/>")
        assert missing_in_epub(ep, src_d, 1, 2) == [2]
        assert missing_in_epub(ep, src_d, 1, 1) == []
        assert canary_probes(src_d, [1, 2, 3]) == [src_d / "chapter-1.txt", src_d / "chapter-2.txt", None]
        assert canary_probes(src_d, [99]) == [None]
        assert canary_should_fallback(1, '{"ok": false, "reason": "web_stub"}') is True
        assert canary_should_fallback(1, '{"ok": false, "reason": "short_output"}') is True
        assert canary_should_fallback(1, '{"ok": false, "reason": "slow"}') is False
        assert canary_should_fallback(2, '{"ok": false, "reason": "gateway_down"}') is False
        assert canary_should_fallback(0, '{"ok": true, "reason": "ok"}') is False
        assert canary_should_fallback(1, "not json") is False
        # check_agx_config: valid, streaming flag missing/true, _agx-logs, Glossary parent mismatch
        ok_cfg = Path(td) / "config-agx.json"
        ok_cfg.write_text(json.dumps({k: False for k in STREAM_FLAGS}), encoding="utf8")
        ok_gl = Path(td) / "Glossary" / "slug" / "slug_glossary.csv"
        assert check_agx_config(ok_cfg, ok_gl) == []
        assert check_agx_config(ok_cfg, Path(td) / "other" / "glossary.csv") == []
        bad_cfg = Path(td) / "_agx-logs" / "config-tmp.json"
        bad_cfg.parent.mkdir()
        bad_cfg.write_text(json.dumps({"enable_streaming": True}), encoding="utf8")
        errs = check_agx_config(bad_cfg, ok_gl)
        assert len(errs) == 3, errs
        # acquire_run_lock: rejects live PID, reclaims dead/corrupt lock
        lk = Path(td) / "agx_run.lock"
        acquire_run_lock(lk)
        try:
            acquire_run_lock(lk)
            raise AssertionError("expected live lock rejection")
        except RuntimeError:
            pass
        lk.write_text("999999", encoding="utf8")
        acquire_run_lock(lk)
        assert int(lk.read_text(encoding="utf8")) == os.getpid()
        lk.unlink()
        assert agx_env(None) is None
        assert agx_env(td)["AGX_HOME"] == str(Path(td).resolve())
    print(json.dumps({"self_check": "pass"}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source-epub")
    ap.add_argument("--source-dir")
    ap.add_argument("--glossary")
    ap.add_argument("--prompt-file")
    ap.add_argument("--workspace")
    ap.add_argument("--range", help="chapter range A-B")
    ap.add_argument("--chunk", type=int, default=50)
    ap.add_argument("--config", default=r"D:\Novel-Translate\config-agx.json")
    ap.add_argument("--model", default="agx/gemini-helium")
    ap.add_argument("--expected-model", default="Helium")
    ap.add_argument("--target-lang", default="Vietnamese")
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--delay", default="2-4")
    ap.add_argument("--port", type=int, default=18080)
    ap.add_argument("--agx-home", help="isolated AGX_HOME dir for multi-account parallel runs (default: ~/.config/agx)")
    ap.add_argument("--canary-max-paras", type=int, default=25, help="paragraphs sent to agx_canary.py (0 = full chapter)")
    ap.add_argument("--log-dir")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()
    if args.self_check:
        return self_check()
    for req in ("source_epub", "source_dir", "glossary", "prompt_file", "workspace", "range", "log_dir"):
        if not getattr(args, req):
            ap.error(f"--{req.replace('_', '-')} is required")
    Path(args.log_dir).mkdir(parents=True, exist_ok=True)
    cfg_errs = check_agx_config(args.config, args.glossary)
    if cfg_errs:
        for e in cfg_errs:
            stamp(args.log_dir, f"PREFLIGHT FAIL: {e}")
        sys.exit(2)
    start, end = (int(x) for x in args.range.split("-", 1))
    missing = missing_in_epub(args.source_epub, args.source_dir, start, end)
    if missing:
        msg = f"PREFLIGHT FAIL: {len(missing)} chapter(s) in {start}-{end} exist in source_dir but are missing from EPUB (first 10: {missing[:10]}). Rebuild EPUB first."
        stamp(args.log_dir, msg)
        sys.exit(2)
    lock_path = Path(tempfile.gettempdir()) / f"agx_run_{args.port}.lock"
    try:
        acquire_run_lock(lock_path)
    except RuntimeError as e:
        stamp(args.log_dir, f"PREFLIGHT FAIL: {e}")
        sys.exit(2)
    canary_script = Path(__file__).with_name("agx_canary.py")
    stamp(args.log_dir, f"RUN START {start}-{end} chunk={args.chunk} expected={args.expected_model} pid={os.getpid()} lock={lock_path}")
    try:
        for a in range(start, end + 1, args.chunk):
            b = min(a + args.chunk - 1, end)
            filter_retries = degrade_events = pass_num = 0
            while True:
                pass_num += 1
                state, left = run_chunk(args, a, b, pass_num, canary_script)
                if state == "done":
                    break
                if state == "canary_failed":
                    degrade_events += 1
                    wait_s = canary_retry_sleep(Path(args.log_dir) / f"canary-{a}-{b}-p{pass_num}.json")
                    stamp(args.log_dir, f"CHUNK {a}-{b} canary failed (event {degrade_events}, sleep {wait_s}s)")
                    if degrade_events >= 4:
                        stamp(args.log_dir, f"STOP degraded 4x before {a}-{b}")
                        sys.exit(3)
                    time.sleep(wait_s)
                    continue
                if state == "degraded":
                    degrade_events += 1
                    if degrade_events >= 4:
                        stamp(args.log_dir, f"STOP degraded 4x in {a}-{b}")
                        sys.exit(3)
                    continue
                if not left:
                    break
                if filter_retries >= 1:
                    with open(Path(args.log_dir) / "failed.txt", "a", encoding="utf8") as f:
                        f.write(f"{a}-{b}\t{','.join(map(str, left))}\n")
                    break
                filter_retries += 1
        stamp(args.log_dir, "RUN DONE")
    finally:
        lock_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
