import json
import re
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"
NESTED_APP = APP.parent / "bazi-master" / APP.name
BASIS = "【讀盤依據與不確定性】"
UNKNOWN = "本次已勾選「不清楚出生時辰」"
USE_HOUR = "按所附排盤的時柱直接解讀"
PLAIN_LANGUAGE = "先用白話說結論和實際影響"
OPEN_EXAMPLES = "例子只示範思路，不是選材清單"
EXAMPLE_LABEL = "只示範具體程度，請另選情境："
def _attachment_label_for_topic(topic: str) -> str:
    if topic == "流年預演":
        return "八字排盤、流月表及參考評論"
    return "八字排盤及參考評論"


EXAMPLE_DETAILS = {
    "基礎分析": "先確認誰拍板",
    "數據版圖": "做得出來",
    "流年預演": "可取消的場地",
    "家庭總論": "週四前確認",
    "戰略分析": "離開演只剩半小時",
    "健康解讀": "試一週把它們留到隔天",
    "進學之道": "合上筆記做一道同型題",
    "職涯規劃": "看是否少一次補件",
    "天象解讀": "同一條路先被水截斷",
    "情感解碼": "下次能早點確定嗎",
    "財富戰略": "先核對訂金何時入帳",
    "RPG 裝備": "跨一格，但用完不能再接其他行動",
}


def clipboard_text(panel):
    frame, = panel.get("iframe")
    match = re.search(r'const (copy\w*Text) = (".*?");\s*\n', frame.proto.srcdoc)
    if not match or f"clipboard.writeText({match[1]})" not in frame.proto.srcdoc:
        raise AssertionError(f"Missing copy-button payload for {panel.label}")
    return json.loads(match[2])


class AnalysisPromptStyleTests(unittest.TestCase):
    def test_sidebar_prompts_use_plain_language_and_open_examples_in_both_apps(self):
        for path in (APP, NESTED_APP):
            with self.subTest(app=path.parent.name):
                app = AppTest.from_file(str(path), default_timeout=45).run()
                self.assertFalse(app.exception)
                self.assertEqual(len(app.sidebar.expander), 12)
                for panel in app.sidebar.expander:
                    with self.subTest(panel=panel.label):
                        topic = panel.label.split(" ", 1)[1].replace("家族分析", "家庭總論")
                        copy = clipboard_text(panel)
                        displayed, = [md.value for md in panel.markdown if PLAIN_LANGUAGE in md.value]
                        for text in (displayed, copy):
                            self.assertEqual(text.count(PLAIN_LANGUAGE), 1)
                            self.assertIn("八字術語只在有助核對時使用", text)
                            self.assertIn(OPEN_EXAMPLES, text)
                            self.assertNotIn("請準備好，現在請接收", text)
                            self.assertNotIn("[同上]", text)
                            self.assertNotIn("[填入]", text)
                            example, = [line for line in text.splitlines() if EXAMPLE_LABEL in line]
                            self.assertIn(EXAMPLE_DETAILS[topic], example)
                            if "戰略分析" in panel.label:
                                self.assertEqual(text.count("人物鏡像："), 1)
                                self.assertIn("會先做哪一步", text)
                                self.assertIn("再改變一個關鍵條件", text)
                                self.assertIn("不限時代、地域或媒介", text)
                                self.assertIn("列出姓名與出處", text)
                                self.assertIn("那一次他遇到什麼限制、實際怎麼選", text)
                                self.assertIn("哪個條件不同而不能照搬", text)
                                self.assertIn("沒把握就省略", text)
                                for section in ("優勢與卡點", "六維角色面板", "生存攻略", "近三年策略"):
                                    self.assertIn(section, text)
                                for filler in ("吐槽一招棋", "教練口令", "下一場見真章", "魔鬼教練"):
                                    self.assertNotIn(filler, text)
                                for anchor in ("楊修", "布蕾妮", "三國演義", "權力遊戲", "哈利波特"):
                                    self.assertNotIn(anchor, text)
                            elif "天象解讀" in panel.label:
                                self.assertIn("自選能表現場景的媒介或畫風", text)
                                self.assertNotIn("A majestic sun", text)
                            elif "RPG 裝備" in panel.label:
                                self.assertIn("名稱與效果自行創作", text)
                                self.assertNotIn("破軍長矛", text)

    def test_new_year_updates_planning_ranges_but_not_selected_forecast_year(self):
        class TestClock(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(*clock_date, 12, tzinfo=tz)

        for path in (APP, NESTED_APP):
            clock_date = (2026, 12, 31)
            with self.subTest(app=path.parent.name), patch("datetime.datetime", TestClock):
                app = AppTest.from_file(str(path), default_timeout=45).run()
                app.number_input(key="liunian_year_input").set_value(2023)
                for clock_date in ((2026, 12, 31), (2027, 1, 1), (2028, 1, 1)):
                    year, month, day = clock_date
                    with self.subTest(year=year):
                        app.run()
                        self.assertFalse(app.exception)
                        for panel in app.sidebar.expander:
                            copy = clipboard_text(panel)
                            displayed, = [
                                md.value for md in panel.markdown if PLAIN_LANGUAGE in md.value
                            ]
                            for text in (displayed, copy):
                                self.assertIn(f"提示詞產生於西元{year}年{month}月{day}日", text)
                                self.assertIn("若基準年不同，重算「今年」及後續年份與標題", text)
                                if any(topic in panel.label for topic in ("健康解讀", "進學之道")):
                                    self.assertIn(f"{year}–{year + 4}", text)
                                elif "職涯規劃" in panel.label:
                                    self.assertIn("從基準日到該年年底是第一期，再逐年寫後四年", text)
                                    if path == APP:
                                        self.assertIn(f"五年職涯行動（{year}–{year + 4}）", text)
                                elif "數據版圖" in panel.label:
                                    self.assertIn(f"{year}–{year + 9}", text)
                                elif "流年預演" in panel.label:
                                    self.assertIn("本報告選定西元 2023 年", text)
                                    self.assertIn("已選定的流年預演目標年不變", text)
                            if "流年預演" in panel.label:
                                self.assertIn("2023年 (癸卯年) 流月天干地支表", copy)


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

    def test_each_prompt_ends_with_its_own_review_criteria(self):
        markers = {
            "基礎分析": "不把身強寫成身體強壯",
            "數據版圖": "沒有另造分數",
            "流年預演": "[流月對齊]",
            "家庭總論": "不推出誰患病、離開或壽數",
            "戰略分析": "[逐年落地]",
            "健康解讀": "不是醫療診斷",
            "進學之道": "[禁換算]",
            "職涯規劃": "不把命盤寫成已經錄取",
            "天象解讀": "[非預言]",
            "情感解碼": "不預言分手",
            "財富戰略": "不是真實投資",
            "RPG 裝備": "不是固定武器清單",
        }
        self.assertEqual(len(self.app.sidebar.expander), len(markers))
        for panel in self.app.sidebar.expander:
            topic = panel.label.split(" ", 1)[1]
            with self.subTest(topic=topic):
                copy = clipboard_text(panel)
                self.assertEqual(copy.count("【角色與任務】"), 1)
                self.assertIn("【資料採用與真實性原則（最高優先）】", copy)
                self.assertIn("【獨立評審驗收標準】", copy)
                self.assertIn("紅線 3/3、品質至少 2/3", copy)
                self.assertIn("最多迭代 5 輪", copy)
                self.assertIn(markers[topic], copy)
                self.assertIn("[白話可讀與術語翻譯]", copy)
                self.assertIn("嚴禁用術語解釋術語", copy)
                self.assertIn("避免一句內括號過多", copy)
                self.assertIn("取用與捨棄", copy)
                self.assertIn("[論證結構]", copy)
                self.assertNotIn("驗收結果（每條標準是否通過", copy)
                self.assertIn(_attachment_label_for_topic(topic), copy)
                self.assertTrue(
                    copy.rstrip().endswith("選取有用內容加以演繹，取其精華，去其糟粕。）")
                )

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
