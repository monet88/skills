---
name: benchmark-checklist
description: "Vet any benchmark, speedup, latency, VRAM/RSS, CER, or throughput measurement before reporting or acting on it. Use when running benchmarks, Exp1/Exp2, or measuring perf (đo benchmark, test tốc độ/VRAM/RSS)."
---

# Benchmark Checklist & Explain the Number

Use this whenever producing or acting on a performance, latency, memory, or accuracy number (before/after speedup, regression check, Exp1/Exp2, model/config selection). Answer each question with evidence from a real run, not a guess from reading code.

For a quick ballpark the user asked for, one run is enough — still check questions 4 and 7 and state it is a single run. A choice between options is never a ballpark.

## Before You Run

- **Write the decision first:** state the exact claim, the threshold that changes the decision, and the noise floor (stop if run-to-run spread exceeds the effect).
- **Read the measurement script:** confirm what it times, counts, and skips.
- **Check machine noise:** inspect background CPU/GPU load (`nvidia-smi` for GPU VRAM/util, Task Manager / `Get-CimInstance Win32_Processor` on Windows, or `adb shell dumpsys`/logcat on Android/MuMu). If noise cannot be eliminated, alternate A/B/A/B so both sides share it, and disclose it.

## 7 Questions to Answer with Evidence

1. **Why not double? (Name the limiter)** Profile in a separate unreported run so instrumentation does not skew results (Python `cProfile`/`py-spy`, Node `--cpu-prof`, ONNX Runtime profiling JSON + EP node breakdown, `nvidia-smi` VRAM/shared-memory check, `VmRSS` via `/proc/self/status`). Watch the load generator too. A guess from reading code is not a limiter.
2. **Was it tuned?** Run every side like production (release/optimized builds, real flags, batching, connection pools, realistic warm/cold caches, identical inputs). Do not pick a winner when one side ran untuned or on debug defaults.
3. **Did it break physical limits?** Check the arithmetic against disk/network/PCIe bandwidth, core counts, and Amdahl's law (removing a 10% stage cannot speed up total time by more than ~11%). Impossible gains usually measure a cache hit, no-op, or bug.
4. **Did it error?** Count failures, timeouts, fallbacks, and verify outputs are correct — rejections are fast and silently skew latency.
5. **Does it reproduce?** Run each side at least 5 times interleaved (`A, B, A, B, ...`) to neutralize warmup and drift. Report median and range; a gap smaller than run-to-run spread is no measurable difference.
6. **Does it matter end-to-end?** Pair any micro-benchmark with its share of the real user-visible path under realistic payload sizes and concurrency.
7. **Did the work actually happen?** Verify work executed inside the timed window (rows written, bytes decoded, tensors consumed, network reached the server) rather than lazy iterators, unawaited promises, or discarded results.

## Report Format

- Lead with the verdict: `faster`, `slower`, `no measurable difference`, or `inconclusive`.
- Always keep **number + unit + run count + range + limiter** together (e.g., `p50 41 ms -> 33 ms, median of 7 runs/side, range 32–35 ms, bound by JSON parsing on 1 core`).
- Mark `inconclusive` whenever a claimed gap lacks a verified limiter, ran untuned, or skipped questions 4 and 7 — name the exact gap.

## Upstream Sync

- **Upstream:** https://github.com/cursor/plugins/blob/main/pstack/skills/benchmark-checklist/SKILL.md + https://github.com/cursor/plugins/blob/main/pstack/skills/principle-explain-the-number/SKILL.md (base `af458a9`)
- **Local optimizations to preserve:** Model-invoked (no `disable-model-invocation: true`); merged pre-registered decision threshold + noise floor from `principle-explain-the-number`; Windows/Android/GPU tools (`nvidia-smi`, `cProfile`/`py-spy`, ORT profiling JSON, `VmRSS`, `adb`) instead of Linux-only commands.
- **Update workflow:** Fetch the latest upstream `SKILL.md`, diff against this file (from the base commit above), and merge upstream improvements without dropping the local optimizations listed here.
