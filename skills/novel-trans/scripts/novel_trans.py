#!/usr/bin/env python3
"""Zero-Token Helper CLI for novel-trans.

Wraps deterministic Glossarion Engine modules while keeping all LLM steps
on the active coding agent's own session and subagent quota.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any


def _configure_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _glossarion_root() -> Path:
    return Path(os.environ.get("GLOSSARION_ROOT") or r"F:\CodeBase\Glossarion").resolve()


def _ensure_glossarion_paths() -> Path:
    root = _glossarion_root()
    src_dir = root / "src"
    cli_dir = root / "cli"
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Glossarion src directory not found: {src_dir}")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("GLOSSARION_HEADLESS", "1")
    for p in (str(cli_dir), str(src_dir)):
        if Path(p).is_dir() and p not in sys.path:
            sys.path.insert(0, p)
    return root


def _emit_json(payload: dict[str, Any], exit_code: int = 0) -> int:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    sys.stdout.flush()
    return exit_code


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _atomic_write_json(path: Path, data: Any) -> None:
    _atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def _natural_chapter_key(path: Path) -> tuple[int, str]:
    m = re.search(r"(\d+)", path.stem)
    return (int(m.group(1)) if m else 0, path.name)


def _build_minimal_epub_from_txt(txt_dir: Path, out_epub: Path) -> Path:
    chapters = sorted(
        [p for p in txt_dir.glob("chapter-*.txt") if p.is_file()],
        key=_natural_chapter_key,
    )
    if not chapters:
        raise FileNotFoundError(f"No chapter-*.txt files found in {txt_dir}")

    title = txt_dir.name.replace("-", " ").title()
    book_id = f"urn:uuid:{uuid.uuid4()}"
    manifest_items: list[str] = []
    spine_items: list[str] = []
    nav_items: list[str] = []

    out_epub.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_epub, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr(
            "META-INF/container.xml",
            '<?xml version="1.0" encoding="utf-8"?>'
            '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
            "<rootfiles>"
            '<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>'
            "</rootfiles></container>",
            compress_type=zipfile.ZIP_DEFLATED,
        )

        for idx, ch_path in enumerate(chapters, start=1):
            raw = ch_path.read_text(encoding="utf-8", errors="replace").strip()
            lines = [ln.strip() for ln in re.split(r"\r?\n\s*\r?\n", raw) if ln.strip()]
            heading = lines[0] if lines else f"Chapter {idx}"
            body_paras = lines[1:] if len(lines) > 1 else [heading]
            if body_paras and body_paras[0].lstrip("#").strip() == heading.strip():
                body_paras = body_paras[1:] or body_paras
            p_html = "\n".join(f"<p>{html.escape(p)}</p>" for p in body_paras)
            xhtml = (
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<!DOCTYPE html>\n'
                '<html xmlns="http://www.w3.org/1999/xhtml">\n'
                f"<head><title>{html.escape(heading)}</title></head>\n"
                f"<body><h1>{html.escape(heading)}</h1>\n{p_html}\n</body>\n</html>\n"
            )
            fname = f"{ch_path.stem}.xhtml"
            zf.writestr(f"OEBPS/{fname}", xhtml, compress_type=zipfile.ZIP_DEFLATED)
            item_id = f"ch{idx}"
            manifest_items.append(f'<item id="{item_id}" href="{fname}" media-type="application/xhtml+xml"/>')
            spine_items.append(f'<itemref idref="{item_id}"/>')
            nav_items.append(f'<li><a href="{fname}">{html.escape(heading)}</a></li>')

        nav_xhtml = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">\n'
            "<head><title>Table of Contents</title></head>\n"
            f'<body><nav epub:type="toc"><ol>{"".join(nav_items)}</ol></nav></body>\n</html>\n'
        )
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)

        opf = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="BookId">\n'
            '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
            f'<dc:identifier id="BookId">{html.escape(book_id)}</dc:identifier>\n'
            f"<dc:title>{html.escape(title)}</dc:title>\n"
            "<dc:language>en</dc:language>\n"
            "</metadata>\n<manifest>\n"
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>\n'
            + "\n".join(manifest_items)
            + "\n</manifest>\n<spine>\n"
            + "\n".join(spine_items)
            + "\n</spine>\n</package>\n"
        )
        zf.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)

    return out_epub


def _normalize_source_to_epub(source: Path, workspace: Path) -> Path:
    if source.is_file() and source.suffix.lower() == ".epub":
        return source.resolve()
    if not source.is_dir():
        raise FileNotFoundError(f"Source path not found: {source}")

    existing_epub = source / f"{source.name}.epub"
    txt_files = list(source.glob("chapter-*.txt"))
    newest_txt_mtime = max((p.stat().st_mtime for p in txt_files), default=0.0)
    if existing_epub.is_file() and existing_epub.stat().st_mtime >= newest_txt_mtime:
        return existing_epub.resolve()

    build_script = Path(os.environ.get("NOVTALES_BUILD_EPUB") or r"D:\novtales-node\scripts\build-epub.py")
    if build_script.is_file() and txt_files:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(build_script), str(source.resolve())],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode == 0 and existing_epub.is_file():
            return existing_epub.resolve()

    out_epub = workspace / "_agent_staging" / f"{source.name}.epub"
    return _build_minimal_epub_from_txt(source, out_epub).resolve()


def _load_progress_map(workspace: Path) -> dict[int, dict[str, Any]]:
    prog_path = workspace / "translation_progress.json"
    if not prog_path.is_file():
        return {}
    try:
        data = json.loads(prog_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    chapters = data.get("chapters") if isinstance(data, dict) else None
    if not isinstance(chapters, dict):
        return {}
    by_num: dict[int, dict[str, Any]] = {}
    for entry in chapters.values():
        if not isinstance(entry, dict) or entry.get("is_special"):
            continue
        actual_num = entry.get("actual_num")
        if isinstance(actual_num, int) and actual_num > 0:
            by_num[actual_num] = entry
    return by_num


def _compute_status(workspace: Path, chapters: list[dict[str, Any]]) -> dict[str, Any]:
    prog = _load_progress_map(workspace)
    completed: list[int] = []
    qa_flagged: list[int] = []
    pending: list[int] = []
    for ch in chapters:
        num = int(ch["actual_num"])
        entry = prog.get(num)
        out_name = entry.get("output_file") if entry else ch["output_file"]
        out_exists = bool(out_name and (workspace / str(out_name)).is_file())
        status = (entry or {}).get("status")
        if entry and (entry.get("qa_issues") or status == "qa_failed"):
            qa_flagged.append(num)
        elif status == "completed" and out_exists:
            completed.append(num)
        else:
            pending.append(num)
    return {
        "total_chapters": len(chapters),
        "completed": completed,
        "qa_flagged": qa_flagged,
        "pending": pending,
    }


def cmd_init(args: argparse.Namespace) -> int:
    _ensure_glossarion_paths()
    source = Path(args.source).resolve()
    workspace = Path(args.workspace).resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    staging_dir = workspace / "_agent_staging"
    staging_dir.mkdir(parents=True, exist_ok=True)

    with contextlib.redirect_stdout(sys.stderr):
        epub_path = _normalize_source_to_epub(source, workspace)
        import Chapter_Extractor  # type: ignore
        from TransateKRtoEN import ContentProcessor, FileUtilities  # type: ignore

        with zipfile.ZipFile(epub_path, "r") as zf:
            raw_chapters = Chapter_Extractor.extract_chapters(zf, str(workspace))

        _special_stems = {"nav", "toc", "cover", "titlepage", "copyright", "colophon", "notice"}
        source_records: list[dict[str, Any]] = []
        for ch in raw_chapters:
            orig_base = str(ch.get("original_basename") or "").lower()
            if ch.get("detection_method") == "configured_special_file" or orig_base in _special_stems:
                continue
            idx = len(source_records)
            actual_num = FileUtilities.extract_actual_chapter_number(ch)
            if not isinstance(actual_num, int) or actual_num <= 0:
                actual_num = idx + 1
            output_file = FileUtilities.create_chapter_filename(ch, actual_num=actual_num)
            body_html = ch.get("body") or ""
            content_hash = ContentProcessor.get_content_hash(body_html)
            source_records.append(
                {
                    "index": idx,
                    "actual_num": actual_num,
                    "title": ch.get("title") or f"Chapter {actual_num}",
                    "original_basename": ch.get("original_basename") or "",
                    "output_file": output_file,
                    "content_hash": content_hash,
                    "body_html": body_html,
                }
            )

    source_records.sort(key=lambda r: int(r["actual_num"]))
    manifest = {
        "epub_path": str(epub_path),
        "source_path": str(source),
        "workspace": str(workspace),
        "chapters": source_records,
    }
    _atomic_write_json(staging_dir / "source_chapters.json", manifest)

    counts = _compute_status(workspace, source_records)
    return _emit_json(
        {
            "ok": True,
            "workspace": str(workspace),
            "epub_path": str(epub_path),
            **counts,
        }
    )


def cmd_status(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).resolve()
    manifest_path = workspace / "_agent_staging" / "source_chapters.json"
    if not manifest_path.is_file():
        return _emit_json({"ok": False, "error": f"Workspace not initialized: {manifest_path}"}, exit_code=1)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    chapters = manifest.get("chapters", [])
    counts = _compute_status(workspace, chapters)
    return _emit_json(
        {
            "ok": True,
            "workspace": str(workspace),
            "epub_path": manifest.get("epub_path"),
            **counts,
        }
    )


def _parse_range_spec(range_spec: str | None) -> set[int] | None:
    if not range_spec or not str(range_spec).strip():
        return None
    wanted: set[int] = set()
    for part in str(range_spec).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo_s, hi_s = part.split("-", 1)
            lo, hi = int(lo_s.strip()), int(hi_s.strip())
            if lo > hi:
                lo, hi = hi, lo
            wanted.update(range(lo, hi + 1))
        else:
            wanted.add(int(part))
    return wanted


def _strip_code_fences(text: str) -> str:
    s = text.strip()
    m = re.match(r"^```[a-zA-Z0-9_-]*\s*\r?\n([\s\S]*?)\r?\n```\s*$", s)
    return m.group(1).strip() if m else s


def _html_to_plain_text(raw_html: str) -> str:
    txt = re.sub(r"</?(p|div|h[1-6]|br|li|section|blockquote)[^>]*>", "\n", raw_html, flags=re.I)
    txt = re.sub(r"<[^>]+>", "", txt)
    txt = html.unescape(txt)
    lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
    return "\n\n".join(lines)


def _expand_glossary_prompt(template: str, target_lang: str = "Vietnamese") -> str:
    fields = "type, raw_name, translated_name, gender, description, subtype, translation_mode, aliases"
    entries = (
        "character, terms, locations, nicknames, surnames, titles, organizations, "
        "races_species, ranks, classes, spells, skills, abilities, techniques, traits, "
        "items, materials, currencies, power_system, technologies, events"
    )
    gender_instr = (
        "For character entries, set gender to Male, Female, or leave empty if ambiguous/unresolved."
    )
    subject_instr = (
        "Track canonical character identity first; never split one person into multiple rows on conflicting gender cues."
    )
    relations_instr = (
        "Include a final `relations` column using `other_raw_name: role; ...` for directional relationships observed in the text."
    )
    desc_mandatory = "Provide a concise, evidence-based `description` (stable identity, faction, rank, or function; no plot recap)."
    replacements = {
        "{language}": target_lang,
        "{fields}": fields,
        "{entries}": entries,
        "{gender_instruction}": gender_instr,
        "{subject_tracking_instruction}": subject_instr,
        "{relations_instruction}": relations_instr,
        "{description_mandatory}": desc_mandatory,
        "{description_detailed}": "",
        "{description_in_language}": " and description",
        "{description_excluded_note}": "",
    }
    out = template
    for k, v in replacements.items():
        out = out.replace(k, v)
    lines = [ln for ln in out.splitlines() if ln.strip() or not any(tok in ln for tok in replacements)]
    return "\n".join(lines).strip() + "\n"


def _load_manifest_or_fail(workspace: Path) -> dict[str, Any]:
    manifest_path = workspace / "_agent_staging" / "source_chapters.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Workspace not initialized: {manifest_path}")
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def _default_glossary_path(workspace: Path) -> Path:
    return workspace.parent / "Glossary" / workspace.name / f"{workspace.name}_glossary.csv"


def _resolve_existing_glossary_path(workspace: Path, explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).resolve()
    canonical = _default_glossary_path(workspace)
    if canonical.is_file():
        return canonical
    legacy = workspace / "Glossary" / f"{workspace.name}_glossary.csv"
    if legacy.is_file():
        return legacy
    return canonical


def _glossary_progress_path(glossary_path: Path) -> Path:
    stem = glossary_path.stem
    base = stem[: -len("_glossary")] if stem.endswith("_glossary") else stem
    return glossary_path.parent / f"{base}_glossary_progress.json"


def cmd_prep_glossary(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).resolve()
    manifest = _load_manifest_or_fail(workspace)
    chapters: list[dict[str, Any]] = manifest.get("chapters", [])
    wanted = _parse_range_spec(args.range)
    extracted_marker = workspace / "_agent_staging" / "glossary_extracted.json"
    already_extracted: set[int] = set()
    if not args.force and extracted_marker.is_file():
        try:
            already_extracted = {int(n) for n in json.loads(extracted_marker.read_text(encoding="utf-8"))}
        except Exception:
            already_extracted = set()
    if not args.force:
        gp_path = _glossary_progress_path(_resolve_existing_glossary_path(workspace, None))
        if gp_path.is_file():
            try:
                gp = json.loads(gp_path.read_text(encoding="utf-8"))
                already_extracted.update(int(idx) + 1 for idx in gp.get("completed", []))
            except Exception:
                pass
    if wanted is not None:
        chapters = [c for c in chapters if int(c["actual_num"]) in wanted]
    chapters = [c for c in chapters if int(c["actual_num"]) not in already_extracted]

    prompt_path = Path(args.prompt_file).resolve() if args.prompt_file else (workspace / "glossary_extract_prompt.md")
    if not prompt_path.is_file():
        raise FileNotFoundError(f"Glossary extraction prompt not found: {prompt_path}")
    expanded_prompt = _expand_glossary_prompt(prompt_path.read_text(encoding="utf-8"))
    canon_path = _resolve_existing_glossary_path(workspace, None)
    if canon_path.is_file():
        canon_rows = _parse_worker_glossary_file(canon_path)
        canon_lines: list[str] = []
        for cr in canon_rows:
            t_low = str(cr.get("type", "")).strip().lower()
            if t_low.startswith(("char", "org", "loc", "sur", "tit")):
                rn = str(cr.get("raw_name", "")).strip()
                tn = str(cr.get("translated_name", "")).strip()
                if rn and tn:
                    canon_lines.append(f"- {rn} -> {tn}")
                if len(canon_lines) >= 200:
                    break
        if canon_lines:
            expanded_prompt = (
                expanded_prompt.rstrip()
                + "\n\nLOCKED CANON ENTITIES (REUSE VERBATIM)\n"
                + "\n".join(canon_lines)
                + "\n"
            )

    group_size = max(1, int(args.group_size))
    out_dir = workspace / "_agent_staging" / "glossary_groups"
    out_dir.mkdir(parents=True, exist_ok=True)

    groups: list[dict[str, Any]] = []
    for idx in range(0, len(chapters), group_size):
        chunk = chapters[idx : idx + group_size]
        g_num = (idx // group_size) + 1
        prompt_out = out_dir / f"group_{g_num:03d}_prompt.md"
        source_out = out_dir / f"group_{g_num:03d}_source.txt"
        csv_out = out_dir / f"group_{g_num:03d}_glossary.csv"
        _atomic_write_text(prompt_out, expanded_prompt)

        parts = []
        ch_nums = []
        for ch in chunk:
            num = int(ch["actual_num"])
            ch_nums.append(num)
            parts.append(f"=== CHAPTER {num}: {ch.get('title', '')} ===\n\n{_html_to_plain_text(ch.get('body_html', ''))}")
        _atomic_write_text(source_out, "\n\n".join(parts) + "\n")
        groups.append(
            {
                "group_id": g_num,
                "chapters": ch_nums,
                "prompt_path": str(prompt_out),
                "source_path": str(source_out),
                "output_csv_path": str(csv_out),
            }
        )

    manifest_map = {str(Path(g["output_csv_path"]).resolve()): g["chapters"] for g in groups}
    for g in groups:
        manifest_map[Path(g["output_csv_path"]).name] = g["chapters"]
    if groups:
        _atomic_write_json(out_dir / "groups_manifest.json", manifest_map)

    return _emit_json({"ok": True, "workspace": str(workspace), "groups": groups})


def _parse_worker_glossary_file(path: Path) -> list[dict[str, Any]]:
    raw = _strip_code_fences(path.read_text(encoding="utf-8", errors="replace"))
    if not raw.strip():
        return []
    if "=== " in raw and "Glossary Columns:" in raw:
        from extract_glossary_from_epub import _parse_token_efficient_glossary  # type: ignore

        return list(_parse_token_efficient_glossary(raw))
    reader = csv.DictReader(io.StringIO(raw))
    rows: list[dict[str, Any]] = []
    for row in reader:
        clean = {str(k).strip(): ("" if v is None else str(v).strip()) for k, v in row.items() if k is not None}
        if clean.get("raw_name") and clean.get("translated_name"):
            clean.setdefault("type", "terms")
            rows.append(clean)
    return rows


def cmd_merge_glossary(args: argparse.Namespace) -> int:
    _ensure_glossarion_paths()
    workspace = Path(args.workspace).resolve()
    glossary_path = Path(args.glossary).resolve() if args.glossary else _default_glossary_path(workspace)
    glossary_path.parent.mkdir(parents=True, exist_ok=True)
    gloss_prog_path = _glossary_progress_path(glossary_path)
    extracted_marker = workspace / "_agent_staging" / "glossary_extracted.json"
    extracted_nums: set[int] = set()
    if not args.replace and extracted_marker.is_file():
        try:
            extracted_nums = {int(n) for n in json.loads(extracted_marker.read_text(encoding="utf-8"))}
        except Exception:
            extracted_nums = set()
    if not args.replace and gloss_prog_path.is_file():
        try:
            gp_prev = json.loads(gloss_prog_path.read_text(encoding="utf-8"))
            extracted_nums.update(int(idx) + 1 for idx in gp_prev.get("completed", []))
        except Exception:
            pass

    groups_manifest: dict[str, list[int]] = {}
    gm_path = workspace / "_agent_staging" / "glossary_groups" / "groups_manifest.json"
    if gm_path.is_file():
        try:
            loaded_gm = json.loads(gm_path.read_text(encoding="utf-8"))
            if isinstance(loaded_gm, dict):
                groups_manifest = loaded_gm
        except Exception:
            groups_manifest = {}

    with contextlib.redirect_stdout(sys.stderr):
        import extract_glossary_from_epub as eg  # type: ignore
        import relations_tracking as rt  # type: ignore
        from cli_anything.glossarion import backend  # type: ignore

        def _norm_type(t: str) -> str:
            return str(t or "terms").strip().lower().rstrip("s") or "term"

        all_entries: list[dict[str, Any]] = []
        canon_map: dict[tuple[str, str], str] = {}
        canon_raw_by_sec: dict[str, set[str]] = {}
        if not args.replace and glossary_path.is_file():
            existing_canon = _parse_worker_glossary_file(glossary_path)
            all_entries.extend(existing_canon)
            for cr in existing_canon:
                tk = _norm_type(cr.get("type", "terms"))
                rn = str(cr.get("raw_name", "")).strip()
                tn = str(cr.get("translated_name", "")).strip()
                if rn and tn:
                    canon_map[(tk, rn.lower())] = tn
                    canon_raw_by_sec.setdefault(tk, set()).add(rn.lower())

        tracker_path = Path(rt.tracker_path_for_glossary(str(glossary_path)))
        tracker = {} if args.replace else rt.load_tracker(str(tracker_path))

        input_specs: list[tuple[Path, int, list[int]]] = []
        if getattr(args, "from_staging", False):
            if not gm_path.is_file() or not groups_manifest:
                raise FileNotFoundError(f"Staging manifest not found or empty: {gm_path}")
            staged_items: dict[Path, list[int]] = {}
            for k_str, chs in groups_manifest.items():
                if not isinstance(chs, list) or not chs:
                    continue
                cand = Path(k_str)
                if not cand.is_absolute():
                    cand = gm_path.parent / cand
                resolved = cand.resolve()
                if resolved.is_file():
                    staged_items[resolved] = [int(c) for c in chs]
            if not staged_items:
                raise FileNotFoundError(f"No staged glossary CSV files found for {gm_path}")
            for frag_path, group_chs in sorted(staged_items.items(), key=lambda kv: min(kv[1])):
                input_specs.append((frag_path, min(group_chs), group_chs))

        if args.inputs:
            for spec in [s.strip() for s in str(args.inputs).split(",") if s.strip()]:
                if ":" in spec and not Path(spec).is_file() and spec.rsplit(":", 1)[1].isdigit():
                    p_str, ch_str = spec.rsplit(":", 1)
                    frag_path = Path(p_str).resolve()
                    ch_num = int(ch_str)
                else:
                    frag_path = Path(spec).resolve()
                    m = re.search(r"(\d+)", frag_path.stem)
                    ch_num = int(m.group(1)) if m else 1
                group_chs = groups_manifest.get(str(frag_path.resolve())) or groups_manifest.get(frag_path.name) or [ch_num]
                input_specs.append((frag_path, ch_num, [int(c) for c in group_chs]))

        if not input_specs:
            raise ValueError("Provide --inputs or --from-staging.")

        prefer_canon = getattr(args, "prefer_canon", None)
        if prefer_canon is None:
            prefer_canon = not args.replace and bool(canon_map)

        for frag_path, ch_num, group_chs in input_specs:
            extracted_nums.update(int(c) for c in group_chs)
            rows = _parse_worker_glossary_file(frag_path)
            if prefer_canon and rows:
                for row in rows:
                    tk = _norm_type(row.get("type", "terms"))
                    rn = str(row.get("raw_name", "")).strip()
                    if (tk, rn.lower()) in canon_map:
                        row["translated_name"] = canon_map[(tk, rn.lower())]
                    al_str = str(row.get("aliases", "")).strip()
                    if al_str and tk in canon_raw_by_sec:
                        kept_al = [
                            a.strip() for a in al_str.split("|")
                            if a.strip() and (a.strip().lower() == rn.lower() or a.strip().lower() not in canon_raw_by_sec[tk])
                        ]
                        row["aliases"] = "|".join(kept_al)
            if rows:
                rt.record_relations(
                    tracker,
                    rows,
                    field="relations",
                    chapter_index=max(0, ch_num - 1),
                    chapter_num=ch_num,
                    chapter_file=f"chapter-{ch_num}",
                    glossary_path=str(glossary_path),
                    pop_field=True,
                )
            all_entries.extend(rows)

        rt.write_tracker(str(tracker_path), tracker)

        # Normalize hyphen-vs-space Romaja drift on character entries (e.g. Kim Seo-hyeon vs Kim Seo Hyeon)
        def _norm_hs(s: str) -> str:
            return re.sub(r"[-\u2010\u2011\u2012\u2013\s]+", " ", s.lower()).strip()

        hyphen_preferred: set[tuple[str, str]] = set()
        for row in all_entries:
            tk = str(row.get("type", "terms")).strip().lower()
            rr = str(row.get("raw_name", "")).strip()
            rt_name = str(row.get("translated_name", "")).strip()
            if tk.startswith("char") and "-" in rr and rt_name == rr:
                hyphen_preferred.add((tk, rr.lower()))
        for row in all_entries:
            tk = str(row.get("type", "terms")).strip().lower()
            rr = str(row.get("raw_name", "")).strip()
            rt_name = str(row.get("translated_name", "")).strip()
            tmode = str(row.get("translation_mode", "")).strip().lower()
            if tk.startswith("char") and "-" in rr and rt_name != rr and _norm_hs(rt_name) == _norm_hs(rr):
                if tmode in ("preserve_en", "preserve") or (tk, rr.lower()) in hyphen_preferred:
                    row["translated_name"] = rr

        # Detect cross-fragment same_raw_diff_translated before dedup drops later rows
        seen_raw: dict[tuple[str, str], str] = {}
        pre_conflicts: list[dict[str, Any]] = []
        for row in all_entries:
            t_key = str(row.get("type", "terms")).strip().lower()
            r_raw = str(row.get("raw_name", "")).strip()
            r_trans = str(row.get("translated_name", "")).strip()
            key = (t_key, r_raw.lower())
            if key in seen_raw and seen_raw[key] != r_trans:
                pre_conflicts.append(
                    {
                        "kind": "same_raw_diff_translated",
                        "type": t_key,
                        "raw_name": r_raw,
                        "translations": sorted({seen_raw[key], r_trans}),
                    }
                )
            else:
                seen_raw[key] = r_trans

        prev_skip_identical = os.environ.get("GLOSSARY_SKIP_IDENTICAL_ENTRIES")
        os.environ["GLOSSARY_SKIP_IDENTICAL_ENTRIES"] = "0"
        try:
            deduped = eg.skip_duplicate_entries(
                all_entries,
                dry_run=False,
                output_dir=str(workspace),
                glossary_path=str(glossary_path),
            )
        finally:
            if prev_skip_identical is None:
                os.environ.pop("GLOSSARY_SKIP_IDENTICAL_ENTRIES", None)
            else:
                os.environ["GLOSSARY_SKIP_IDENTICAL_ENTRIES"] = prev_skip_identical
        reserved = {"type", "raw_name", "translated_name", "gender", "relations"}
        custom_fields = ["description", "subtype", "translation_mode", "aliases"]
        for row in deduped:
            for k in row.keys():
                ks = str(k).strip()
                if ks and ks not in reserved and ks not in custom_fields:
                    custom_fields.append(ks)
        prev_custom = os.environ.get("GLOSSARY_CUSTOM_FIELDS")
        os.environ["GLOSSARY_CUSTOM_FIELDS"] = json.dumps(custom_fields)
        try:
            eg.save_glossary_csv(deduped, str(glossary_path))
        finally:
            if prev_custom is None:
                os.environ.pop("GLOSSARY_CUSTOM_FIELDS", None)
            else:
                os.environ["GLOSSARY_CUSTOM_FIELDS"] = prev_custom
        clean_res = backend.clean_glossary_file(str(glossary_path))
        audit_res = backend.audit_glossary_file(str(glossary_path))

    conflicts: list[dict[str, Any]] = list(pre_conflicts)
    seen_conflict_keys = {(c.get("kind"), str(c.get("raw_name", "")).lower()) for c in conflicts}
    for item in audit_res.get("conflicts") or []:
        if not isinstance(item, dict):
            continue
        ckey = (item.get("kind"), str(item.get("raw_name", "")).lower())
        if ckey not in seen_conflict_keys:
            conflicts.append(item)
            seen_conflict_keys.add(ckey)

    _atomic_write_json(extracted_marker, sorted(extracted_nums))

    try:
        m_data = _load_manifest_or_fail(workspace)
        total_chapters = int(m_data.get("total_chapters") or len(m_data.get("chapters", [])) or (max(extracted_nums) if extracted_nums else 0))
    except Exception:
        total_chapters = max(extracted_nums) if extracted_nums else 0

    completed_zero = sorted({n - 1 for n in extracted_nums if n >= 1})
    now_ts = time.time()
    gp_chapters: dict[str, Any] = {}
    if not args.replace and gloss_prog_path.is_file():
        try:
            loaded_gp = json.loads(gloss_prog_path.read_text(encoding="utf-8"))
            if isinstance(loaded_gp.get("chapters"), dict):
                gp_chapters = loaded_gp["chapters"]
        except Exception:
            gp_chapters = {}
    for idx in completed_zero:
        if str(idx) not in gp_chapters:
            gp_chapters[str(idx)] = {
                "chapter_index": idx,
                "actual_num": idx + 1,
                "chapter_num": idx + 1,
                "status": "completed",
                "last_updated": now_ts,
                "model_name": "novel-trans-agent",
            }
    gp_payload = {
        "book_title_present": False,
        "book_title": workspace.name.replace("-", " ").title(),
        "chapters": gp_chapters,
        "completed": completed_zero,
        "skipped": [],
        "failed": [],
        "merged_indices": [],
        "chapter_count": total_chapters,
        "glossary_output_file": str(glossary_path),
        "progress_schema_version": "2.2",
        "indexing": "chapter_index_zero_based",
        "qa_issues_found": {},
        "in_progress": [],
    }
    _atomic_write_json(gloss_prog_path, gp_payload)

    return _emit_json(
        {
            "ok": True,
            "glossary_path": str(glossary_path),
            "relations_tracker_path": str(tracker_path),
            "glossary_progress_path": str(gloss_prog_path),
            "total_entries": clean_res.get("kept_count", len(deduped)),
            "removed_honorifics": clean_res.get("removed_count", 0),
            "audit_passed": len(conflicts) == 0,
            "conflicts": conflicts,
        }
    )


def _extract_carryover_from_html(html_path: Path, max_chars: int = 600) -> str:
    if not html_path.is_file():
        return ""
    plain = _html_to_plain_text(html_path.read_text(encoding="utf-8", errors="replace"))
    if len(plain) <= max_chars:
        return plain
    return plain[-max_chars:].lstrip()


def cmd_prep_chapters(args: argparse.Namespace) -> int:
    _ensure_glossarion_paths()
    workspace = Path(args.workspace).resolve()
    manifest = _load_manifest_or_fail(workspace)
    all_chapters: list[dict[str, Any]] = manifest.get("chapters", [])
    prog = _load_progress_map(workspace)

    wanted = _parse_range_spec(args.range)
    selected: list[dict[str, Any]] = []
    for ch in all_chapters:
        num = int(ch["actual_num"])
        if wanted is not None and num not in wanted:
            continue
        entry = prog.get(num)
        out_name = entry.get("output_file") if entry else ch["output_file"]
        is_done = bool(entry and entry.get("status") == "completed" and not entry.get("qa_issues") and out_name and (workspace / str(out_name)).is_file())
        if is_done and not args.force_retranslate:
            continue
        selected.append(ch)

    chunk_size = max(1, int(args.chunk_size))
    selected = selected[:chunk_size]

    glossary_path = _resolve_existing_glossary_path(workspace, args.glossary)
    glossary_text = glossary_path.read_text(encoding="utf-8") if glossary_path.is_file() else ""

    payload_dir = workspace / "_agent_staging" / "chapter_payloads"
    draft_dir = workspace / "_agent_staging" / "drafts"
    payload_dir.mkdir(parents=True, exist_ok=True)
    draft_dir.mkdir(parents=True, exist_ok=True)

    max_tokens = int(args.max_chapter_tokens)
    block_size = max(1, int(args.block_size))

    with contextlib.redirect_stdout(sys.stderr):
        from chapter_splitter import ChapterSplitter  # type: ignore
        import glossary_compressor as gc  # type: ignore
        import relations_tracking as rt  # type: ignore

        splitter = ChapterSplitter(target_tokens=max_tokens)
        tracker = rt.load_tracker(rt.tracker_path_for_glossary(str(glossary_path))) if glossary_path.is_file() else {}
        rel_settings = {
            "GLOSSARY_ENABLE_RELATIONS_TRACKER": "1",
            "glossary_enable_relations_tracker": True,
            "GLOSSARY_RELATIONS_HISTORY_MODE": "current",
            "glossary_relations_history_mode": "current",
        }

        prepared: list[dict[str, Any]] = []
        by_num = {int(c["actual_num"]): c for c in all_chapters}
        for ch in selected:
            num = int(ch["actual_num"])
            body_html = ch.get("body_html") or ""
            plain_source = _html_to_plain_text(body_html)

            compressed = ""
            if glossary_text.strip():
                compressed = gc.compress_glossary(
                    glossary_text,
                    plain_source,
                    glossary_format="auto",
                    glossary_path=str(glossary_path),
                    chapter_ref=num,
                )
                if isinstance(compressed, str) and compressed.strip() and tracker:
                    compressed, _ = rt.inject_relations_column(
                        compressed,
                        str(glossary_path),
                        chapter_ref=num,
                        settings=rel_settings,
                        tracker=tracker,
                    )

            prev_num = num - 1
            prev_ch = by_num.get(prev_num)
            prev_entry = prog.get(prev_num)
            prev_out = (prev_entry or {}).get("output_file") or (prev_ch or {}).get("output_file")
            carryover = _extract_carryover_from_html(workspace / str(prev_out)) if prev_out else ""

            tok_count = splitter.count_tokens(body_html)
            chunks = splitter.split_chapter(body_html, max_tokens=max_tokens, filename=ch.get("output_file")) if tok_count > max_tokens else [(body_html, 1, 1)]
            if not chunks:
                chunks = [(body_html, 1, 1)]

            parts_meta: list[dict[str, Any]] = []
            for chunk_html, part_idx, total_parts in chunks:
                part_src_path = payload_dir / f"ch_{num:03d}_part_{part_idx:02d}_source.html"
                part_draft_path = draft_dir / (f"ch_{num:03d}_part_{part_idx:02d}.html" if total_parts > 1 else f"ch_{num:03d}.html")
                _atomic_write_text(part_src_path, chunk_html)
                parts_meta.append(
                    {
                        "part_index": part_idx,
                        "total_parts": total_parts,
                        "source_html_path": str(part_src_path),
                        "draft_path": str(part_draft_path),
                    }
                )

            payload_md = payload_dir / f"ch_{num:03d}_payload.md"
            sections = [f"# Chapter {num}: {ch.get('title', '')}"]
            if compressed and str(compressed).strip():
                sections.append(f"## Canon Glossary (Chapter {num})\n{compressed}")
            if carryover:
                sections.append(f"## Carryover (End of Chapter {prev_num})\n{carryover}")
            sections.append(f"## Source HTML\n{body_html}")
            _atomic_write_text(payload_md, "\n\n".join(sections) + "\n")

            prepared.append(
                {
                    "actual_num": num,
                    "title": ch.get("title") or f"Chapter {num}",
                    "output_file": ch.get("output_file"),
                    "payload_path": str(payload_md),
                    "split_parts": len(parts_meta),
                    "parts": parts_meta,
                    "has_carryover": bool(carryover),
                }
            )

    blocks: list[dict[str, Any]] = []
    current_block: list[dict[str, Any]] = []
    for item in prepared:
        if current_block and (
            len(current_block) >= block_size
            or int(item["actual_num"]) != int(current_block[-1]["actual_num"]) + 1
        ):
            blocks.append({"block_id": len(blocks) + 1, "chapters": current_block})
            current_block = []
        current_block.append(item)
    if current_block:
        blocks.append({"block_id": len(blocks) + 1, "chapters": current_block})

    return _emit_json({"ok": True, "workspace": str(workspace), "total_prepared": len(prepared), "blocks": blocks})


_VALID_END_CHARS = set('.!?…"\'”’)]»—~:')


def _validate_draft_html(
    src_html: str,
    draft_html: str,
    *,
    naming_mode: str,
    min_ratio: float,
    max_ratio: float,
    allow_cjk: bool,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    from bs4 import BeautifulSoup

    issues: list[dict[str, Any]] = []
    if len(re.findall(r"<p\b", draft_html, re.I)) != len(re.findall(r"</p\s*>", draft_html, re.I)) or len(
        re.findall(r"<section\b", draft_html, re.I)
    ) != len(re.findall(r"</section\s*>", draft_html, re.I)):
        issues.append({"code": "malformed_html", "message": "Unbalanced <p> or <section> HTML tags detected."})
    src_soup = BeautifulSoup(src_html, "html.parser")
    draft_soup = BeautifulSoup(draft_html, "html.parser")

    src_ps = [p.get_text(" ", strip=True) for p in src_soup.find_all("p") if p.get_text(" ", strip=True)]
    draft_ps = [p.get_text(" ", strip=True) for p in draft_soup.find_all("p") if p.get_text(" ", strip=True)]

    src_plain = _html_to_plain_text(src_html)
    draft_plain = _html_to_plain_text(draft_html)
    src_words = len(src_plain.split())
    draft_words = len(draft_plain.split())
    ratio = round(draft_words / max(1, src_words), 3)

    if not draft_ps:
        issues.append({"code": "empty_paragraphs", "message": "Draft has no non-empty <p> elements."})
    elif src_ps and abs(len(draft_ps) - len(src_ps)) > max(1, int(len(src_ps) * 0.25)):
        issues.append(
            {
                "code": "paragraph_count_mismatch",
                "message": f"Source has {len(src_ps)} <p> tags, draft has {len(draft_ps)}.",
            }
        )

    if ratio < min_ratio or ratio > max_ratio:
        issues.append(
            {
                "code": "word_count_ratio_out_of_bounds",
                "message": f"Word ratio {ratio} outside [{min_ratio}, {max_ratio}] ({draft_words}/{src_words}).",
            }
        )

    src_bytes = len(src_plain.encode("utf-8"))
    draft_bytes = len(draft_plain.encode("utf-8"))
    if src_bytes >= 2000 and draft_bytes < 2000:
        issues.append(
            {
                "code": "stub_chapter",
                "message": f"Source is {src_bytes} bytes (>=2000) but draft is only {draft_bytes} bytes.",
            }
        )

    if re.search(r"(?m)^#{1,6}\s+\S", draft_plain) or re.search(r"\*\*[^*\n]{1,80}\*\*", draft_plain):
        issues.append({"code": "markdown_leak", "message": "Raw markdown heading or bold syntax detected."})

    if not allow_cjk and naming_mode in ("full-han-viet", "hybrid-world-hv", "preserve"):
        m_cjk = re.search(r"[\u4e00-\u9fff\uac00-\ud7af\u3040-\u30ff]{2,}", draft_plain)
        if m_cjk:
            issues.append(
                {
                    "code": "foreign_script_residue",
                    "message": f"Untranslated CJK/Hangul/Kana residue detected ({naming_mode}): {m_cjk.group(0)}",
                }
            )

    if draft_ps:
        last_para = draft_ps[-1].rstrip()
        if last_para and last_para[-1] not in _VALID_END_CHARS:
            issues.append(
                {
                    "code": "broken_ending_punctuation",
                    "message": f"Final paragraph ends abruptly without valid punctuation: ...{last_para[-20:]}",
                }
            )

    stats = {
        "source_paragraphs": len(src_ps),
        "draft_paragraphs": len(draft_ps),
        "source_words": src_words,
        "draft_words": draft_words,
        "word_count_ratio": ratio,
    }
    return issues, stats


def _wrap_canonical_html(draft_html: str) -> str:
    if re.search(r"<html\b", draft_html, re.I):
        return draft_html.strip() + "\n"
    body = draft_html.strip()
    if re.search(r"<body\b", body, re.I):
        return f'<!DOCTYPE html>\n<html><head><meta charset="utf-8"/></head>{body}</html>\n'
    return f'<!DOCTYPE html>\n<html><head><meta charset="utf-8"/></head><body>{body}</body></html>\n'


def cmd_commit(args: argparse.Namespace) -> int:
    _ensure_glossarion_paths()
    workspace = Path(args.workspace).resolve()
    manifest = _load_manifest_or_fail(workspace)
    num = int(args.chapter)
    ch = next((c for c in manifest.get("chapters", []) if int(c["actual_num"]) == num), None)
    if ch is None:
        return _emit_json({"ok": False, "chapter": num, "issues": [{"code": "unknown_chapter", "message": f"Chapter {num} not in manifest"}]}, exit_code=2)

    if args.draft_parts:
        part_paths = [Path(p.strip()).resolve() for p in str(args.draft_parts).split(",") if p.strip()]
        raw_parts = [_strip_code_fences(p.read_text(encoding="utf-8")) for p in part_paths]
        with contextlib.redirect_stdout(sys.stderr):
            from chapter_splitter import ChapterSplitter  # type: ignore

            splitter = ChapterSplitter()
            merged = splitter.merge_translated_chunks([(t, i + 1, len(raw_parts)) for i, t in enumerate(raw_parts)])
            draft_html = merged
    elif args.draft:
        draft_html = _strip_code_fences(Path(args.draft).resolve().read_text(encoding="utf-8"))
    else:
        return _emit_json({"ok": False, "chapter": num, "issues": [{"code": "missing_draft", "message": "Provide --draft or --draft-parts"}]}, exit_code=2)

    issues, stats = _validate_draft_html(
        ch.get("body_html") or "",
        draft_html,
        naming_mode=args.naming_mode,
        min_ratio=float(args.min_ratio),
        max_ratio=float(args.max_ratio),
        allow_cjk=bool(args.allow_cjk),
    )
    if issues:
        return _emit_json({"ok": False, "chapter": num, "issues": issues, "stats": stats}, exit_code=2)

    out_file = str(ch["output_file"])
    target_path = workspace / out_file
    backup_path = ""
    if target_path.is_file():
        backup_dir = workspace / "_retranslate_backup"
        backup_dir.mkdir(parents=True, exist_ok=True)
        bak = backup_dir / f"{target_path.name}.{int(time.time() * 1000)}.bak"
        shutil.copy2(target_path, bak)
        backup_path = str(bak)

    canonical_html = _wrap_canonical_html(draft_html)
    _atomic_write_text(target_path, canonical_html)

    with contextlib.redirect_stdout(sys.stderr):
        from TransateKRtoEN import ProgressManager  # type: ignore

        pm = ProgressManager(str(workspace), source_path=manifest.get("epub_path"))
        pm.update(
            idx=int(ch["index"]),
            actual_num=num,
            content_hash=ch["content_hash"],
            output_file=out_file,
            status="completed",
            model_name=args.model,
            key_identifier="Coding Agent",
        )
        pm.save()

    carryover = _extract_carryover_from_html(target_path)
    return _emit_json(
        {
            "ok": True,
            "chapter": num,
            "output_file": out_file,
            "backup_path": backup_path,
            "carryover": carryover,
            "stats": stats,
        }
    )


def cmd_commit_headers(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).resolve()
    headers_raw = json.loads(Path(args.headers).resolve().read_text(encoding="utf-8"))
    items: list[tuple[int, dict[str, Any]]] = []
    if isinstance(headers_raw, dict):
        for k, v in headers_raw.items():
            if isinstance(v, dict):
                items.append((int(k), v))
    elif isinstance(headers_raw, list):
        for v in headers_raw:
            if isinstance(v, dict):
                items.append((int(v["num"]), v))
    items.sort(key=lambda x: x[0])

    blocks = [
        "Chapter Header Translations",
        "=" * 50,
        "",
    ]
    for num, info in items:
        orig = str(info.get("original") or "").strip()
        trans = str(info.get("translated") or "").strip()
        out_f = str(info.get("output_file") or f"chapter-{num:03d}").strip()
        blocks.extend(
            [
                f"Chapter {num}:",
                f"  Original:   {orig}",
                f"  Translated: {trans}",
                f"  Output File: {out_f}",
                "-" * 40,
            ]
        )
    _atomic_write_text(workspace / "translated_headers.txt", "\n".join(blocks) + "\n")

    meta_path = workspace / "metadata.json"
    meta: dict[str, Any] = {}
    if meta_path.is_file():
        try:
            loaded = json.loads(meta_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                meta = loaded
        except Exception:
            pass
    if args.title:
        meta["title"] = str(args.title).strip()
    if args.author:
        meta["author"] = str(args.author).strip()
    if args.description:
        meta["description"] = str(args.description).strip()
    meta["language"] = "vi"
    _atomic_write_json(meta_path, meta)

    prog_path = workspace / "translation_progress.json"
    prog: dict[str, Any] = {"version": "2.1", "output_mode": "text", "chapters": {}}
    if prog_path.is_file():
        try:
            loaded_p = json.loads(prog_path.read_text(encoding="utf-8"))
            if isinstance(loaded_p, dict):
                prog = loaded_p
        except Exception:
            pass
    chapters_dict = prog.setdefault("chapters", {})
    chapters_dict["-3"] = {
        "actual_num": -3,
        "output_file": "translated_headers.txt",
        "original_basename": "translated_headers.txt",
        "status": "completed",
        "last_updated": time.time(),
        "is_special": True,
        "special_type": "headers",
        "translation_artifact_progress_key": "__translation_artifact__:headers",
        "translation_artifact_label": "Chapter Headers",
        "artifact_translation_enabled": True,
        "model_name": args.model,
    }
    _atomic_write_json(prog_path, prog)

    return _emit_json(
        {
            "ok": True,
            "headers_count": len(items),
            "translated_headers_path": str(workspace / "translated_headers.txt"),
            "metadata_path": str(meta_path),
        }
    )


def cmd_qa(args: argparse.Namespace) -> int:
    _ensure_glossarion_paths()
    workspace = Path(args.workspace).resolve()
    manifest = _load_manifest_or_fail(workspace)
    source_path = str(Path(args.source).resolve()) if args.source else str(manifest["epub_path"])
    resolved_g = _resolve_existing_glossary_path(workspace, args.glossary)
    glossary_path = str(resolved_g) if (args.glossary or resolved_g.is_file()) else None

    with contextlib.redirect_stdout(sys.stderr):
        from cli_anything.glossarion import backend  # type: ignore
        import qa_scan_runtime  # type: ignore

        names_res = backend.check_qa_names(source_path, str(workspace), glossary_path=glossary_path)
        mode_map = {"quick": "quick-scan", "strict": "aggressive", "ai-hunter": "ai-hunter"}
        safe_qa_settings = {
            "check_ai_truncation_detection": False,
            "max_workers": 2,
        }
        safe_cfg = {
            "output_language": "Vietnamese",
            "qa_scanner_settings": dict(safe_qa_settings),
        }
        old_output_lang = os.environ.get("OUTPUT_LANGUAGE")
        os.environ["OUTPUT_LANGUAGE"] = "Vietnamese"
        try:
            scan_res = qa_scan_runtime.run_qa_scan_path(
                str(workspace),
                log=lambda msg: sys.stderr.write(f"{msg}\n"),
                mode=mode_map.get(args.mode, "quick-scan"),
                qa_settings=safe_qa_settings,
                epub_path=source_path,
                progress_path=str(workspace / "translation_progress.json"),
                owner=None,
                config=safe_cfg,
            )
        finally:
            if old_output_lang is None:
                os.environ.pop("OUTPUT_LANGUAGE", None)
            else:
                os.environ["OUTPUT_LANGUAGE"] = old_output_lang

    flagged: set[int] = set()
    for item in names_res.get("missing_name_findings") or []:
        if isinstance(item, dict):
            for ch_num in item.get("missed_sample") or []:
                if isinstance(ch_num, int):
                    flagged.add(ch_num)
    for bucket in ("markdown_leak_chapters", "stub_chapters"):
        for item in names_res.get(bucket) or []:
            if isinstance(item, dict) and isinstance(item.get("chapter"), int):
                flagged.add(int(item["chapter"]))

    # scan_html_folder writes qa_issues / status="qa_failed" into translation_progress.json
    for ch_num, entry in _load_progress_map(workspace).items():
        if entry.get("qa_issues") or entry.get("status") == "qa_failed":
            flagged.add(ch_num)

    flagged_list = sorted(flagged)
    return _emit_json(
        {
            "ok": len(flagged_list) == 0,
            "flagged_chapters": flagged_list,
            "names_issue_count": names_res.get("total_issues", 0),
            "scan_status": scan_res.get("status") if isinstance(scan_res, dict) else "completed",
        }
    )


def cmd_build(args: argparse.Namespace) -> int:
    _ensure_glossarion_paths()
    workspace = Path(args.workspace).resolve()

    if args.txt_only:
        out_dir = str(Path(args.txt_dir).resolve()) if args.txt_dir else str(workspace)
        with contextlib.redirect_stdout(sys.stderr):
            from cli_anything.glossarion import backend  # type: ignore

            cnt = backend.export_txt_chapters(str(workspace), output_dir=out_dir)
        return _emit_json({"ok": True, "txt_only": True, "txt_count": cnt, "txt_dir": out_dir})

    with contextlib.redirect_stdout(sys.stderr):
        from cli_anything.glossarion import backend  # type: ignore

        # Force 0-token compilation: prevent epub_converter from invoking LLM APIs
        saved_env: dict[str, str | None] = {}
        zero_token_flags = {
            "BATCH_TRANSLATE_HEADERS": "0",
            "TRANSLATE_TOC_NCX": "0",
            "TRANSLATE_TITLES": "0",
            "EPUB_TRANSLATE_METADATA": "0",
        }
        for k, v in zero_token_flags.items():
            saved_env[k] = os.environ.get(k)
            os.environ[k] = v
        try:
            epub_out = backend.compile_translated_epub(
                str(workspace),
                output_epub=args.output_epub,
                title=args.title,
            )
        finally:
            for k, old_v in saved_env.items():
                if old_v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = old_v

    txt_count = len(list(workspace.glob("chapter-*.txt")))
    return _emit_json({"ok": True, "epub_path": epub_out, "txt_count": txt_count})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="novel_trans", description="Zero-Token Helper CLI for novel-trans")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Normalize input to EPUB and unpack workspace")
    p_init.add_argument("--source", required=True, help="Path to .epub or chapter-*.txt directory")
    p_init.add_argument("--workspace", required=True, help="Translation Workspace directory")
    p_init.set_defaults(func=cmd_init)

    p_status = sub.add_parser("status", help="Inspect Translation Workspace progress")
    p_status.add_argument("--workspace", required=True, help="Translation Workspace directory")
    p_status.set_defaults(func=cmd_status)

    p_pg = sub.add_parser("prep-glossary", help="Prepare glossary extraction groups with expanded prompt")
    p_pg.add_argument("--workspace", required=True, help="Translation Workspace directory")
    p_pg.add_argument("--prompt-file", help="Path to glossary_extract_prompt.md")
    p_pg.add_argument("--group-size", type=int, default=20, help="Chapters per extraction group")
    p_pg.add_argument("--range", help="Optional chapter range (e.g. 101-150)")
    p_pg.add_argument("--force", action="store_true", help="Include chapters already recorded as extracted")
    p_pg.set_defaults(func=cmd_prep_glossary)

    p_mg = sub.add_parser("merge-glossary", help="Merge, deduplicate, record relations, clean, and audit glossary")
    p_mg.add_argument("--workspace", required=True, help="Translation Workspace directory")
    p_mg.add_argument("--inputs", required=False, default=None, help="Comma-separated CSV paths (optional :chapter_num suffix)")
    p_mg.add_argument("--from-staging", action="store_true", help="Auto-load staged group CSVs from _agent_staging/glossary_groups/groups_manifest.json")
    p_mg.add_argument("--glossary", help="Target Canon Glossary path")
    p_mg.add_argument("--replace", action="store_true", help="Rebuild glossary instead of appending to existing")
    p_mg.add_argument("--prefer-canon", dest="prefer_canon", action="store_true", default=None, help="Prefer existing canon translations on append (default: True)")
    p_mg.add_argument("--no-prefer-canon", dest="prefer_canon", action="store_false", help="Disable canon-wins override on append")
    p_mg.set_defaults(func=cmd_merge_glossary)

    p_pc = sub.add_parser("prep-chapters", help="Prepare Worker Blocks with compressed glossary and relations")
    p_pc.add_argument("--workspace", required=True, help="Translation Workspace directory")
    p_pc.add_argument("--glossary", help="Canon Glossary path")
    p_pc.add_argument("--range", help="Optional chapter range (e.g. 1-50,55)")
    p_pc.add_argument("--block-size", type=int, default=4, help="Chapters per Worker Block")
    p_pc.add_argument("--chunk-size", type=int, default=50, help="Max chapters in this Translation Chunk")
    p_pc.add_argument("--max-chapter-tokens", type=int, default=12000, help="Token threshold before splitting a chapter")
    p_pc.add_argument("--force-retranslate", action="store_true", help="Include already-completed chapters")
    p_pc.set_defaults(func=cmd_prep_chapters)

    p_cm = sub.add_parser("commit", help="Validate staged draft via Commit Gate and update progress")
    p_cm.add_argument("--workspace", required=True, help="Translation Workspace directory")
    p_cm.add_argument("--chapter", required=True, type=int, help="Chapter number")
    p_cm.add_argument("--draft", help="Path to staged draft HTML")
    p_cm.add_argument("--draft-parts", help="Comma-separated staged part HTML paths for split chapter")
    p_cm.add_argument("--model", default="coding-agent", help="Model attribution recorded in progress ledger")
    p_cm.add_argument("--naming-mode", default="full-han-viet", choices=["full-han-viet", "hybrid-world-hv", "preserve"])
    p_cm.add_argument("--min-ratio", type=float, default=0.45, help="Minimum draft/source word ratio")
    p_cm.add_argument("--max-ratio", type=float, default=2.5, help="Maximum draft/source word ratio")
    p_cm.add_argument("--allow-cjk", action="store_true", help="Allow CJK/Hangul/Kana residue")
    p_cm.set_defaults(func=cmd_commit)

    p_ch = sub.add_parser("commit-headers", help="Write translated_headers.txt, metadata, and progress entry -3")
    p_ch.add_argument("--workspace", required=True, help="Translation Workspace directory")
    p_ch.add_argument("--headers", required=True, help="JSON file mapping chapter numbers to translated headers")
    p_ch.add_argument("--title", help="Translated book title")
    p_ch.add_argument("--author", help="Translated author")
    p_ch.add_argument("--description", help="Translated synopsis")
    p_ch.add_argument("--model", default="coding-agent", help="Model attribution")
    p_ch.set_defaults(func=cmd_commit_headers)

    p_qa = sub.add_parser("qa", help="Run strictly 0-token QA names + QA scan")
    p_qa.add_argument("--workspace", required=True, help="Translation Workspace directory")
    p_qa.add_argument("--source", help="Source EPUB path")
    p_qa.add_argument("--glossary", help="Canon Glossary path")
    p_qa.add_argument("--mode", default="quick", choices=["quick", "strict", "ai-hunter"])
    p_qa.set_defaults(func=cmd_qa)

    p_bd = sub.add_parser("build", help="Compile 0-token EPUB + chapter-<N>.txt (or --txt-only)")
    p_bd.add_argument("--workspace", required=True, help="Translation Workspace directory")
    p_bd.add_argument("--output-epub", help="Optional output EPUB path")
    p_bd.add_argument("--title", help="Optional title override")
    p_bd.add_argument("--txt-only", action="store_true", help="Export chapter-<N>.txt only")
    p_bd.add_argument("--txt-dir", help="Target directory for --txt-only")
    p_bd.set_defaults(func=cmd_build)

    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        return _emit_json({"ok": False, "error": str(exc)}, exit_code=1)


if __name__ == "__main__":
    raise SystemExit(main())
