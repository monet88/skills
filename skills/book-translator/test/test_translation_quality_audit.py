from __future__ import annotations

import json
import sys
import zipfile
import inspect
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import translation_quality_audit  # type: ignore  # noqa: E402


def test_translation_quality_audit_passes_good_pair(tmp_path: Path):
    epub = _write_epub(
        tmp_path,
        '<p class="src">This is a deliberately long English source paragraph for the audit.</p>'
        '<p class="tgt tgt-zh">Đây là một đoạn văn tiếng Anh dài, được dịch trọn vẹn để vượt qua kiểm tra chất lượng.</p>',
    )
    passed, failures = translation_quality_audit.audit(epub)
    assert passed
    assert failures == []



def test_zh_target_is_allowed_to_contain_han(tmp_path: Path):
    """Non-vi targets: the Han-leak gate must not fire for Chinese output."""
    epub = _write_epub(
        tmp_path,
        '<p class="src">This is a deliberately long English source paragraph for the audit.</p>'
        '<p class="tgt tgt-zh">這是一段足夠長的繁體中文譯文，用來通過品質稽核。</p>',
    )
    passed, failures = translation_quality_audit.audit(epub, target_lang="zh")
    assert passed
    assert failures == []
    # Same EPUB against the default Vietnamese target must fail the leak gate.
    passed, failures = translation_quality_audit.audit(epub)
    assert not passed
    assert any("untranslated source-script" in failure for failure in failures)


def test_translation_quality_audit_uses_configurable_min_length_ratio(tmp_path: Path):
    epub = _write_epub(
        tmp_path,
        f'<p class="src">{"A" * 200}</p>'
        f'<p class="tgt tgt-zh">{"v" * 50}</p>',
    )

    passed, failures = translation_quality_audit.audit(epub, min_length_ratio=0.22)
    strict_passed, strict_failures = translation_quality_audit.audit(epub, min_length_ratio=0.30)

    assert passed
    assert failures == []
    assert not strict_passed
    assert any("target too short" in failure for failure in strict_failures)


def test_translation_quality_audit_has_no_body_path_regex():
    source = Path(inspect.getfile(translation_quality_audit)).read_text("utf-8")

    assert "_is_body_translation_path" not in source
    assert "(06|08|09|10|12|13|14|15|16|17|18)" not in source


def test_translation_quality_audit_fails_banned_placeholder(tmp_path: Path):
    epub = _write_epub(
        tmp_path,
        '<p class="src">This is a deliberately long English source paragraph for the audit.</p>'
        '<p class="tgt tgt-zh">Phần này được giữ nguyên thông tin bản gốc.</p>',
    )
    passed, failures = translation_quality_audit.audit(epub)
    assert not passed
    assert any("Phần này được giữ nguyên" in failure for failure in failures)


def test_translation_quality_audit_skips_length_ratio_for_headings(tmp_path: Path):
    epub = _write_epub(
        tmp_path,
        '<h1 class="src">CHAPTER 1 The Past Present and Future of Artificial Intelligence</h1>'
        '<p class="tgt tgt-zh">Chương 1　Quá khứ, hiện tại và tương lai của trí tuệ nhân tạo</p>',
    )

    passed, failures = translation_quality_audit.audit(epub, min_length_ratio=0.30)

    assert passed
    assert failures == []


def test_translation_quality_audit_grades_reviewable_short_targets_as_warnings(tmp_path: Path):
    # Vietnamese is much closer in length to English than Chinese was, so these
    # fixtures use deliberately truncated targets in the warning window
    # (finding=True, reviewable=True) rather than realistic full translations.
    body = "".join(
        [
            '<p class="src h3">How Stress Effects Can Be Transmitted from One Generation to the Next</p>'
            '<p class="tgt tgt-zh">Stress truyền</p>',
            '<p class="src con">Chapter 7: Understanding Intuitive Decision Making</p>'
            '<p class="tgt tgt-zh">Chương 7:</p>',
            '<p class="src">Before we automate an action, we should ask five questions:</p>'
            '<p class="tgt tgt-zh">Hãy hỏi năm:</p>',
            '<p class="src">—Michael D. Gershon, MD, author of The Second Brain and leading researcher</p>'
            '<p class="tgt tgt-zh">——Tác giả sách</p>',
            '<p class="src p">Can you even imagine what that must have felt like in there?</p>'
            '<p class="tgt tgt-zh">Nổi không hả?</p>',
        ]
    )
    epub = _write_epub(tmp_path, body)

    result = translation_quality_audit.run(epub, min_length_ratio=0.22)
    passed, red_failures = translation_quality_audit.audit(epub, min_length_ratio=0.22)

    assert result.status == "warn"
    assert result.passed
    assert result.failures == []
    assert len(result.warnings) == 5
    assert passed and red_failures == []


def test_translation_quality_audit_keeps_index_misalignment_red(tmp_path: Path):
    epub = _write_epub(
        tmp_path,
        '<li class="src">extreme ultraviolet lithography (EUV) machines, 42</li>'
        '<li class="tgt tgt-zh">Bản dịch:F</li>',
    )

    result = translation_quality_audit.run(epub)

    assert result.status == "fail"
    assert any("target too short" in failure for failure in result.failures)
    assert any("banned pattern 'Bản dịch:'" in failure for failure in result.failures)
    assert result.warnings == []


def test_translation_quality_audit_keeps_model_token_leak_red(tmp_path: Path):
    epub = _write_epub(
        tmp_path,
        '<p class="src">This source looks like a short sentence that would otherwise need human review.</p>'
        '<p class="tgt tgt-zh">這是短句。&lt;｜hy-Assistant｜&gt;</p>',
    )

    result = translation_quality_audit.run(epub)

    assert result.status == "fail"
    assert any("model control token leaked" in failure for failure in result.failures)
    assert result.warnings == []


def test_translation_quality_audit_still_checks_banned_patterns_in_headings(tmp_path: Path):
    epub = _write_epub(
        tmp_path,
        '<h1 class="src">CHAPTER 1 The Past Present and Future of Artificial Intelligence</h1>'
        '<p class="tgt tgt-zh">Phần này được giữ nguyên</p>',
    )

    passed, failures = translation_quality_audit.audit(epub, min_length_ratio=0.30)

    assert not passed
    assert any("Phần này được giữ nguyên" in failure for failure in failures)


def test_register_hints_non_fiction_narrative_uses_looser_ratio():
    hints_path = Path(__file__).resolve().parent.parent / "assets" / "register_hints.json"
    data = json.loads(hints_path.read_text("utf-8"))
    ratios = {register["id"]: register["min_length_ratio"] for register in data["registers"]}

    assert ratios == {
        "literary_fiction": 0.22,
        "non_fiction_narrative": 0.22,
        "academic_technical": 0.30,
    }


def test_translation_quality_audit_fails_missing_unlisted_target(tmp_path: Path):
    epub = _write_epub(
        tmp_path,
        '<p class="src">This is a deliberately long English source paragraph for the audit.</p>',
    )
    passed, failures = translation_quality_audit.audit(epub)
    assert not passed
    assert any("source-only paragraph not in exceptions" in failure for failure in failures)


def test_aup_refused_chapter_does_not_fail_translation_quality_audit(tmp_path):
    """A chapter containing the AUP refused note + source-only paragraphs
    should not trip the translation-quality audit's 'unlisted source-only
    paragraph' or 'too-short translation' checks."""
    # Build a minimal EPUB fixture with one chapter that has the AUP note block
    # ... (test scaffolding — write an EPUB zip with one chapter)
    epub_path = _build_minimal_aup_epub(tmp_path)
    from translation_quality_audit import audit
    ok, failures = audit(epub_path=str(epub_path))
    assert ok, f"audit unexpectedly failed: {failures}"


def _build_minimal_aup_epub(tmp_path: Path) -> Path:
    body = (
        '<div class="aup-refused-note" '
        'style="border-left: 4px solid #c44; padding: 0.5em 1em; margin: 1em 0; '
        'background: #fff4f0; font-size: 0.9em;">'
        '<strong>本章因 LLM 政策拒答，保留原文未譯</strong><br/>'
        "This chapter was refused by the translation LLM's usage policy; "
        "the original English is preserved verbatim. "
        "<em>Reason: Anthropic AUP refused this section</em>"
        "</div>"
        '<p class="src">This is a deliberately long English source paragraph intentionally preserved after an AUP refusal.</p>'
    )
    return _write_epub(tmp_path, body)


def _write_epub(tmp_path: Path, body: str) -> Path:
    epub = tmp_path / "book.epub"
    with zipfile.ZipFile(epub, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr(
            "META-INF/container.xml",
            """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
""",
        )
        z.writestr(
            "OEBPS/content.opf",
            """<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0">
  <manifest>
    <item id="chap" href="xhtml/chapter.xhtml" media-type="application/xhtml+xml"/>
  </manifest>
  <spine><itemref idref="chap"/></spine>
</package>
""",
        )
        z.writestr("OEBPS/xhtml/chapter.xhtml", f"<html><body>{body}</body></html>")
    return epub


def test_ja_target_is_allowed_to_contain_han(tmp_path: Path):
    """Japanese output legitimately uses kanji; the leak gate must relax for ja."""
    epub = _write_epub(
        tmp_path,
        '<p class="src">This is a deliberately long English source paragraph for the audit.</p>'
        '<p class="tgt tgt-zh">これは十分に長い日本語の訳文で、品質監査を通過するためのものです。</p>',
    )
    passed, failures = translation_quality_audit.audit(epub, target_lang="ja")
    assert passed
    assert failures == []
