#!/usr/bin/env python3
"""Smoke tests for validate_prompt_pack.py edge cases."""
from validate_prompt_pack import check_profile

BASE = (
    "CHARACTER VOICE AND PRONOUNS\n- Keep POV as declared in <NOVEL_PROFILE>.\n"
    "SOURCE FIDELITY AND CONTEXT PRIORITY\n- Facts first.\n"
    "<NOVEL_PROFILE>\nTitle: Test\nGenre:\nMurim\nSetting:\nZhongyuan\n"
    "Translation Style:\nCrisp\nNarrative Voice:\n3rd\nDialogue Style:\nFormal\n"
    "Worldbuilding / Hierarchy Priorities:\n- Sects\nNaming Conventions:\n- full-han-viet\n"
    "Pronoun / Address Conventions:\n- Scene-local\nAvoid:\n- Raw Hangul\n"
    "</NOVEL_PROFILE>\nFINAL CHECK\n- Check.\n"
)

errs: list[str] = []
check_profile(BASE, errs, allow_long=False, max_words=400)
assert not any("NOVEL_PROFILE wrapper" in e for e in errs), f"False positive on prose mention: {errs}"

errs_dup: list[str] = []
check_profile(BASE + "\n<NOVEL_PROFILE>\n</NOVEL_PROFILE>\n", errs_dup, allow_long=False, max_words=400)
assert any("NOVEL_PROFILE wrapper must appear exactly once" in e for e in errs_dup), f"Expected duplicate error: {errs_dup}"

print("test_validator_smoke: PASS")
