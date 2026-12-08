import json
import re
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"
BASIS = "【讀盤依據與不確定性】"
UNKNOWN = "本次已勾選「不清楚出生時辰」"


def clipboard_text(panel):
    frame, = panel.get("iframe")
    match = re.search(r'const (copy\w*Text) = (".*?");\s*\n', frame.proto.srcdoc)
    if not match or f"clipboard.writeText({match[1]})" not in frame.proto.srcdoc:
        raise AssertionError(f"Missing copy-button payload for {panel.label}")
    return json.loads(match[2])


class AnalysisPromptTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(APP), default_timeout=45).run()
        self.assertFalse(self.app.exception)

    def assert_prompts(self, unknown):
        panels = self.app.sidebar.expander
        self.assertEqual(len(panels), 12)
        regular = 0
        for panel in panels:
            with self.subTest(panel=panel.label, unknown=unknown):
                copy = clipboard_text(panel)
                self.assertEqual(UNKNOWN in copy, unknown)
                self.assertEqual("有時柱不代表已核實" in copy, not unknown)
                self.assertNotIn("醜時", copy)
                self.assertNotIn("{analysis_basis}", copy)
                if "財富戰略" in panel.label:
                    self.assertIn("等級判定硬門檻", copy)
                    self.assertIn("假設與不確定性聲明", copy)
                    displayed = panel.markdown[-1].value
                else:
                    regular += 1
                    body, = [md.value for md in panel.markdown if BASIS in md.value]
                    self.assertIn("假設與不確定性：", body)
                    displayed = body
                    if "流年預演" in panel.label:
                        displayed += "\n\n" + panel.markdown[-1].value
                # The copy buttons strip bold and heading markers; ignore layout whitespace.
                plain = re.sub(r"\*\*([^*]+)\*\*", r"\1", displayed)
                plain = re.sub(r"^#{1,4}\s+", "", plain, flags=re.MULTILINE)
                self.assertEqual(plain.split(), copy.split())
        self.assertEqual(regular, 11)

    def test_hour_state_in_each_display_and_copy(self):
        self.assert_prompts(unknown=False)
        self.app.checkbox(key="unknown_hour_input").check().run()
        self.assert_prompts(unknown=True)
        self.app.button(key="calculate_bazi_button").click().run()
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)
        self.assertTrue(any("不清楚出生時辰" in item.value for item in self.app.info))
        self.assert_prompts(unknown=True)
        self.app.checkbox(key="unknown_hour_input").uncheck().run()
        self.assert_prompts(unknown=False)

    def test_selected_year_and_its_twelve_solar_months_travel_together(self):
        for year, pillar in [(2023, "癸卯"), (2030, "庚戌")]:
            with self.subTest(year=year):
                self.app.number_input(key="liunian_year_input").set_value(year).run()
                self.assertFalse(self.app.exception)
                panel, = [p for p in self.app.sidebar.expander if "流年預演" in p.label]
                text = clipboard_text(panel)
                self.assertIn(f"本報告選定西元 {year} 年", text)
                self.assertIn(f"{year}年 ({pillar}年) 流月天干地支表", text)
                rows = [line for line in text.splitlines() if line.startswith(f"{pillar}年 ")]
                self.assertEqual(len(rows), 12)
                self.assertRegex(rows[0], rf"立春 \({year}年2月")
                self.assertRegex(rows[-2], rf"大雪 \({year}年12月.*小寒 \({year + 1}年1月")
                self.assertRegex(rows[-1], rf"小寒 \({year + 1}年1月.*立春 \({year + 1}年2月")


if __name__ == "__main__":
    unittest.main()
