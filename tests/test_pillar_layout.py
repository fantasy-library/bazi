"""Tests for four-pillar layout parsing and formatting."""

import importlib.util
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("streamlit_app", _ROOT / "streamlit_app.py")
_mod = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_mod)

SAMPLE = """
己 丙 丙 甲     傷 比 -- 梟
五行分數 {'金': 1, '木': 10, '水': 16, '火': 22, '土': 11}   八字強弱： 32 通常>29爲強，需要參考月份、坐支等 【身強】
溼度分數 13 正爲暖燥，負爲寒溼，正常區間[-6,6] 拱： ['丑']
巳 子 寅 午     比 官 梟 劫  13  溼度[-6,6] 拱：['丑'] 四柱：己巳 丙子 丙寅 甲午
"""


def test_parse_bazi_pillar_layout():
    cols = _mod.parse_bazi_pillar_layout(SAMPLE)
    assert cols is not None
    assert [c["pillar"] for c in cols] == ["己巳", "丙子", "丙寅", "甲午"]
    assert cols[0]["gan_shen"] == "傷"
    assert cols[2]["gan_shen"] == "日主"
    assert cols[3]["zhi_shen"] == "劫"


def test_format_pillar_chart_text_contains_aligned_pillars():
    cols = _mod.parse_bazi_pillar_layout(SAMPLE)
    text = _mod.format_pillar_chart_text(cols)
    assert "【四柱一覽】" in text
    assert "己巳" in text
    assert "甲午" in text


def test_prepend_pillar_chart_once():
    out = _mod.prepend_pillar_chart_to_output(SAMPLE.strip())
    assert out.count("【四柱一覽】") == 1


def test_pillar_html_header_aligns_with_row_labels():
    cols = _mod.parse_bazi_pillar_layout(SAMPLE)
    html = _mod.render_pillar_chart_html(cols)
    assert '<th class="bz-corner"></th>' in html
    assert html.index("bz-corner") < html.index("年柱")


def test_user_context_block_optional_fields():
    empty = _mod.format_user_context_block([], "", _mod._USER_CONTEXT_BLANK, "", _mod._USER_CONTEXT_BLANK)
    assert empty == ""
    text = _mod.format_user_context_block(
        ["在職（受僱）"],
        "",
        "交往中",
        "遠距",
        "遇到困難或壓力，想找出路",
    )
    assert "Q1." in text and "Q2." in text and "Q3." in text
    assert "不參與排盤計算" in text