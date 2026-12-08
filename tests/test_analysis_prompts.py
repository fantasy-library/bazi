import json
import re
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"
BASIS = "【讀盤依據與不確定性】"
UNKNOWN = "本次已勾選「不清楚出生時辰」"
USE_HOUR = "按所附排盤的時柱直接解讀"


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
        for panel in panels:
            with self.subTest(panel=panel.label, unknown=unknown):
                copy = clipboard_text(panel)
                self.assertEqual(UNKNOWN in copy, unknown)
                self.assertEqual(USE_HOUR in copy, not unknown)
                self.assertEqual(copy.count(BASIS), 1)
                self.assertIn("只有命盤也直接完成本題", copy)
                self.assertIn("不列缺少的個人資料", copy)
                self.assertNotIn("報告末行寫「假設與不確定性：」", copy)
                self.assertNotIn("醜時", copy)
                self.assertNotIn("{analysis_basis}", copy)
                body, = [md.value for md in panel.markdown if BASIS in md.value]
                displayed = body
                if "流年預演" in panel.label:
                    displayed += "\n\n" + panel.markdown[-1].value
                if "財富戰略" in panel.label:
                    self.assertIn("等級判定硬門檻", copy)
                    self.assertIn("非真實投資建議", copy)
                # The copy buttons strip bold and heading markers; ignore layout whitespace.
                plain = re.sub(r"\*\*([^*]+)\*\*", r"\1", displayed)
                plain = re.sub(r"^#{1,4}\s+", "", plain, flags=re.MULTILINE)
                self.assertEqual(plain.split(), copy.split())

    def test_hour_state_in_each_display_and_copy(self):
        self.app.selectbox(key="hour_input").select(0)
        self.app.selectbox(key="minute_input").select(10)
        self.app.button(key="calculate_bazi_button").click().run()
        self.assertFalse(self.app.exception)
        self.assertIn("00:10", self.app.session_state["bazi_output"])
        self.assertIn("早子時", self.app.session_state["bazi_output"])
        self.assertNotIn("不清楚出生時辰", self.app.session_state["bazi_output"])
        self.assert_prompts(unknown=False)
        self.app.checkbox(key="unknown_hour_input").check().run()
        self.assert_prompts(unknown=True)
        self.app.button(key="calculate_bazi_button").click().run()
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)
        self.assertTrue(any("不清楚出生時辰" in item.value for item in self.app.info))
        self.assertIn("不清楚出生時辰", self.app.session_state["bazi_output"])
        self.assert_prompts(unknown=True)
        self.app.checkbox(key="unknown_hour_input").uncheck().run()
        self.assert_prompts(unknown=False)

    def test_domain_templates_do_not_reintroduce_an_intake_form(self):
        obstacles = {
            "基礎分析": "列兩三個不預設答案的問題",
            "流年預演": "回顧：當時可查什麼紀錄",
            "家庭總論": "已知現況／仍待詢問",
            "戰略分析": "沒有重播，就先要重播",
            "健康解讀": "沒有紀錄，就留下問題",
            "職涯規劃": "未回覆仍可交付待核草案",
            "天象解讀": "時柱只有在已核實時才可進入主畫面",
            "情感解碼": "用戶沒有描述，就給一個問題",
            "財富戰略": "候選不足時先詢問",
            "RPG 裝備": "先問偏好",
        }
        for name, old_instruction in obstacles.items():
            with self.subTest(topic=name):
                panel, = [p for p in self.app.sidebar.expander if name in p.label]
                self.assertNotIn(old_instruction, clipboard_text(panel))

    def test_academic_prompt_does_not_require_a_learning_history(self):
        panel, = [p for p in self.app.sidebar.expander if "進學之道" in p.label]
        for text in (panel.markdown[-1].value, clipboard_text(panel)):
            self.assertIn("預設輸入只有命盤", text)
            self.assertIn("運段｜關鍵干支作用｜學習傾向｜較合適的做法", text)
            self.assertIn("只有命盤時直接畫學運單軌圖", text)
            self.assertIn("不把盤面傾向換算成確切學位", text)
            self.assertNotIn("沒有學習經歷就交付回顧提問", text)
            self.assertNotIn("實際事件及來源／原先盤面讀法／符合、不符或未知", text)
            self.assertNotIn("[本人所述或待詢]", text)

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
