#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import subprocess
import re
import json
from pathlib import Path
from datetime import datetime
import calendar

import streamlit as st
try:
    from opencc import OpenCC
except Exception:
    OpenCC = None  # graceful fallback if not installed

try:
    from lunar_python import Lunar, Solar
except Exception:
    Lunar = None
    Solar = None


# 已移除：十四主星意象字典（紫微排盤功能已移除，因部署环境缺少npm/Node.js）

# 十二星座解釋字典（保留，可用于其他功能）
zodiac_12_traits = {
    "牡羊座": {
        "意象": "烈焰中的戰士，滿懷熱血衝向黎明的第一縷光。",
        "性情總結": "率真直接、敢衝敢闖，重行動少猶豫。內外皆熱，愛與恨都來得快。勇於領導、討厭服從，但容易因衝動而後悔。心中有火，是開創之星。"
    },
    "金牛座": {
        "意象": "靜默的大地，牛蹄穩健地踏出通往豐收的道路。",
        "性情總結": "務實、可靠、有耐性，重物質與安全感。愛好舒適與美感，擅長理財與享受生活。固執是其防禦，也是其力量。懂得堅持與慢熟之美。"
    },
    "雙子座": {
        "意象": "風中的雙影，語笑間千思萬變，如鏡亦如霧。",
        "性情總結": "靈活、聰明、好奇、反應快，天生的溝通者。思想如風般多變，能言善道但難長久專注。需要自由與新鮮，也要學習定心與深度。"
    },
    "巨蟹座": {
        "意象": "月光下的海潮，溫柔卻能吞噬整片沙灘。",
        "性情總結": "情感深厚、家庭意識強、敏感細膩。愛守護也愛佔有，情緒起伏隨環境而動。當愛被理解時是最溫柔的力量；若受傷，也是最堅硬的殼。"
    },
    "獅子座": {
        "意象": "金色王冠下的太陽雄獅，昂首咆哮於蒼穹之下。",
        "性情總結": "自信、慷慨、具領導與榮耀感。熱情洋溢，追求被肯定。天生戲劇感與存在感強，若過度追光，易被心中的驕傲反噬。"
    },
    "處女座": {
        "意象": "白衣淨蓮，手執細針，縫補世間的不完美。",
        "性情總結": "理智、謹慎、追求完美。擅觀察、易焦慮，對自己與他人要求高。心中理性與潔癖並存，若懂得包容，即能成為紛亂世界的秩序者。"
    },
    "天秤座": {
        "意象": "風中的天秤，試圖在每次微風吹拂間維持平衡。",
        "性情總結": "優雅、公正、重和諧、愛美。擅長社交與協調，但易優柔寡斷。追求公平與愛的美學，是理性與感性完美交融的星座。"
    },
    "天蠍座": {
        "意象": "黑夜裡的鳳凰，沉入灰燼，燃燒後再度重生。",
        "性情總結": "深沉、神秘、強烈。愛恨極端、有控制慾，思維洞察人心。情感之深可治癒也能毀滅。若懂轉化執念為智慧，則無人能敵。"
    },
    "射手座": {
        "意象": "奔向遠方的弓箭手，弓開滿月，箭指無垠天際。",
        "性情總結": "自由、樂觀、直率。熱愛冒險與真理，崇尚知識與哲學。心靈無拘，誠實但有時過於直白。靈魂的方向永遠在遠方。"
    },
    "摩羯座": {
        "意象": "寒山之巔的岩羊，一步一印，踽踽登頂。",
        "性情總結": "堅毅、現實、有責任感，擅規劃與務實。情感內斂但深沉，目標導向、得失分明。習於孤獨，也以孤獨成就。"
    },
    "水瓶座": {
        "意象": "銀河傾瀉的瓶子，將新思想灑向未來的夜空。",
        "性情總結": "理性又叛逆，重思考與創意。前衛獨立，常走在時代前端。重友情輕情感，渴望自由但害怕束縛。是思想的革命者。"
    },
    "雙魚座": {
        "意象": "夢境中的兩尾魚，於現實與幻想間交錯游舞。",
        "性情總結": "感性、浪漫、富想像力。共情力強、心軟易感動。易逃避現實，但也能以夢療癒他人。若能學會界限，柔中自有大智。"
    }
}


def run_script(args):
    """Run a CLI python script and return combined stdout/stderr as text."""
    try:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        result = subprocess.run(
            [sys.executable, *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(Path(__file__).parent),
            env=env,
        )
        return result.stdout
    except Exception as e:
        return f"执行失败: {e}"


_ansi_re = re.compile(r"\x1b\[[0-9;]*m")

def strip_ansi(text: str) -> str:
    if not text:
        return text
    return _ansi_re.sub("", text)

_cite_re = re.compile(r"\b\S*P\d{1,3}-\d{1,3}\S*", re.IGNORECASE)
_nm_range_re = re.compile(r"\b\d{1,3}-\d{1,3}\b")
_pd_re = re.compile(r"\bpd\s*\d{1,3}\b", re.IGNORECASE)
_ji_base_re = re.compile(r"(?:基礎|基础|基)\s*\d{1,3}")

def sanitize_citations(text: str) -> str:
    if not text:
        return text
    # remove tokens like 母法P24-41, P79-4, 母法總則P55-5 等，及 1-157 這類編碼
    t = _cite_re.sub("", text)
    t = _nm_range_re.sub("", t)
    t = _pd_re.sub("", t)
    t = _ji_base_re.sub("", t)
    # 清理多餘雙空白
    t = re.sub(r"[ \t]{2,}", " ", t)
    return t

def collapse_duplicates(text: str) -> str:
    if not text:
        return text
    lines = text.splitlines()
    result = []
    prev = None
    for line in lines:
        key = line.strip()
        if key == prev:
            continue
        result.append(line)
        prev = key
    return "\n".join(result)


def format_output(text: str) -> str:
    """Centralize output sanitization and normalization for display.

    Steps:
    - strip ANSI sequences
    - remove known citation tokens
    - remove unwanted output lines (大運、流年 etc)
    - convert to traditional if requested 
    - collapse duplicate adjacent lines
    - normalize repeated blank lines to a single blank line
    - trim leading/trailing whitespace
    """
    if not text:
        return ""
    t = strip_ansi(text)
    t = sanitize_citations(t)

    # Remove unwanted lines like 大運、流年
    # But keep the actual dayun list lines (they contain age numbers and ganzhi)
    lines = t.splitlines()
    filtered_lines = []
    for line in lines:
        # Skip title lines containing only 大運 or 流年 (but keep actual data lines)
        # IMPORTANT: Keep lines like "大运： 甲子 乙丑 ..." (高级模式的大运输出)
        if line.strip() == '大運' or line.strip() == '流年' or line.strip() == '大运' or line.strip() == '流年':
            continue
        # Skip lines that are just separators with 大運 or 流年
        # But keep lines starting with "大运：" or "大運：" (高级模式的大运列表)
        if re.match(r'^[=\-]+.*大[運运]', line) or re.match(r'^[=\-]+.*流年', line):
            continue
        # Skip all lines containing 財庫
        if '財庫' in line:
            continue
        # Skip temperature/energy lines like "【年】-4:5午 【月】6:-6巳 【日】6:3 【時】3:6寅|"
        # These lines contain incorrect information and should be filtered out
        # Match lines that contain 【年】, 【月】, 【日】, and 【時】/【时】 in sequence
        if re.search(r'【年】[^【]*【月】[^【]*【日】[^【]*【[时時]】', line):
            continue
        filtered_lines.append(line)
    t = '\n'.join(filtered_lines)

    if use_tr:
        t = to_tr(t)
    t = collapse_duplicates(t)
    # normalize multiple blank lines to a single blank line
    t = re.sub(r"\n{3,}", "\n\n", t)
    # strip leading/trailing whitespace and ensure a trailing newline
    t = t.strip()
    return t + "\n"


_GAN_CHARS = set("甲乙丙丁戊己庚辛壬癸")
_ZHI_CHARS = set("子丑寅卯辰巳午未申酉戌亥")
_PILLAR_LABELS = ("年柱", "月柱", "日柱", "時柱")


def parse_bazi_pillar_layout(output: str) -> list[dict] | None:
    """Parse four pillars and stem/branch ten-god labels from formatted bazi text."""
    if not output:
        return None
    m = re.search(r"四柱[：:]\s*(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", output)
    if not m:
        return None

    columns = []
    for idx in range(4):
        pillar = m.group(idx + 1)
        if len(pillar) < 2 or pillar[0] not in _GAN_CHARS or pillar[1] not in _ZHI_CHARS:
            return None
        columns.append(
            {
                "pillar": pillar,
                "gan": pillar[0],
                "zhi": pillar[1],
                "gan_shen": "—",
                "zhi_shen": "—",
            }
        )

    gans = [c["gan"] for c in columns]
    zhis = [c["zhi"] for c in columns]

    for line in output.splitlines():
        tokens = line.split()
        if len(tokens) >= 8 and tokens[:4] == gans:
            for i in range(4):
                token = tokens[4 + i]
                if i == 2 and token in ("--", "—", "-"):
                    columns[i]["gan_shen"] = "日主"
                else:
                    columns[i]["gan_shen"] = token
            break

    for line in output.splitlines():
        if "四柱" not in line:
            continue
        before = line.split("四柱", 1)[0].split()
        for i in range(len(before) - 3):
            if before[i : i + 4] == zhis:
                shen = before[i + 4 : i + 8]
                if len(shen) == 4:
                    for j in range(4):
                        columns[j]["zhi_shen"] = shen[j]
                break
        break

    if columns[2]["gan_shen"] in ("--", "—", "-"):
        columns[2]["gan_shen"] = "日主"

    return columns


def format_pillar_chart_text(columns: list[dict]) -> str:
    """Compact monospace-friendly four-pillar chart for display or clipboard."""

    def row(label: str, cells: list[str]) -> str:
        # 左側行名固定寬度，四柱每欄固定 6 字寬，避免複製後欄位錯位
        body = "".join(f"{c:^6}" for c in cells)
        return f"{label:<8}{body}"

    pillars = [c["pillar"] for c in columns]
    gans = [c["gan"] for c in columns]
    zhis = [c["zhi"] for c in columns]
    gan_shens = [c["gan_shen"] for c in columns]
    zhi_shens = [c["zhi_shen"] for c in columns]

    lines = [
        "【四柱一覽】",
        row("", list(_PILLAR_LABELS)),
        row("天干", gans),
        row("天干十神", gan_shens),
        row("地支", zhis),
        row("地支十神", zhi_shens),
        row("干支", pillars),
    ]
    return "\n".join(lines)


def render_pillar_chart_html(columns: list[dict]) -> str:
    """Render a readable four-pillar grid (干支成對、不再拆成兩行)."""
    header = '<th class="bz-corner"></th>' + "".join(
        f'<th class="bz-col-head">{label}</th>' for label in _PILLAR_LABELS
    )
    pillar_cells = "".join(
        f'<td class="bz-pillar"><span class="bz-gan">{c["gan"]}</span>'
        f'<span class="bz-zhi">{c["zhi"]}</span></td>'
        for c in columns
    )
    gan_cells = "".join(f'<td>{c["gan"]}</td>' for c in columns)
    gan_shen_cells = "".join(f'<td class="bz-muted">{c["gan_shen"]}</td>' for c in columns)
    zhi_cells = "".join(f'<td>{c["zhi"]}</td>' for c in columns)
    zhi_shen_cells = "".join(f'<td class="bz-muted">{c["zhi_shen"]}</td>' for c in columns)

    return f"""
<style>
.bz-chart-wrap {{ margin: 0.5rem 0 1.25rem 0; }}
.bz-chart {{ width: 100%; border-collapse: collapse; table-layout: fixed; text-align: center; font-size: 1.05rem; }}
.bz-chart th {{ font-weight: 600; color: #555; padding: 8px 6px; border-bottom: 2px solid #667eea; }}
.bz-chart td {{ padding: 10px 6px; border-bottom: 1px solid #e8e8e8; }}
.bz-corner {{ width: 5.5rem; border-bottom: 2px solid transparent !important; }}
.bz-col-head {{ width: auto; }}
.bz-chart tr.bz-row-label th.bz-row-head,
.bz-chart tr.bz-row-label td.bz-row-head {{ text-align: right; color: #777; font-size: 0.85rem; font-weight: 500; white-space: nowrap; padding-right: 12px; vertical-align: middle; }}
.bz-pillar {{ background: linear-gradient(180deg, #f8f9ff 0%, #ffffff 100%); }}
.bz-gan {{ display: block; font-size: 1.45rem; font-weight: 700; color: #3d4a7a; line-height: 1.2; }}
.bz-zhi {{ display: block; font-size: 1.45rem; font-weight: 700; color: #764ba2; line-height: 1.2; margin-top: 2px; }}
.bz-muted {{ color: #666; font-size: 0.95rem; }}
</style>
<div class="bz-chart-wrap">
<table class="bz-chart">
<thead><tr>{header}</tr></thead>
<tbody>
<tr class="bz-row-label"><th scope="row" class="bz-row-head bz-muted">干支</th>{pillar_cells}</tr>
<tr class="bz-row-label"><th scope="row" class="bz-row-head bz-muted">天干</th>{gan_cells}</tr>
<tr class="bz-row-label"><th scope="row" class="bz-row-head bz-muted">天干十神</th>{gan_shen_cells}</tr>
<tr class="bz-row-label"><th scope="row" class="bz-row-head bz-muted">地支</th>{zhi_cells}</tr>
<tr class="bz-row-label"><th scope="row" class="bz-row-head bz-muted">地支十神</th>{zhi_shen_cells}</tr>
</tbody>
</table>
</div>
"""


def prepend_pillar_chart_to_output(output: str) -> str:
    columns = parse_bazi_pillar_layout(output)
    if not columns:
        return output
    chart = format_pillar_chart_text(columns)
    if chart in output:
        return output
    return chart + "\n\n" + output.lstrip()


_USER_CONTEXT_BLANK = "（不填）"
_Q1_MAIN_ACTIVITY_OPTIONS = (
    "讀書／進修",
    "在職（受僱）",
    "自己做生意／自由職業",
    "求職中／轉職中",
    "照顧家庭／家務",
    "退休",
    "暫無工作或其他",
)
_Q2_RELATIONSHIP_OPTIONS = (
    _USER_CONTEXT_BLANK,
    "單身",
    "有在意的人（未確立關係）",
    "交往中",
    "已婚／同居",
    "分居或離異",
    "喪偶",
    "不想說／不適用",
)
_Q3_LIFE_STAGE_OPTIONS = (
    _USER_CONTEXT_BLANK,
    "一切穩定，想了解整體走向",
    "正面臨一個重要決定（轉工、搬遷、結婚、投資等）",
    "遇到困難或壓力，想找出路",
    "對未來感到迷惘，沒有明確方向",
    "只是好奇，沒有特定情況",
)


def format_user_context_block(
    main_activities: list[str] | None,
    main_activity_other: str,
    relationship: str,
    relationship_note: str,
    life_stage: str,
) -> str:
    """Append optional self-reported context for external AI interpretation."""
    lines = []
    activities = [a for a in (main_activities or []) if a]
    other = (main_activity_other or "").strip()
    if activities:
        lines.append(
            "Q1. 目前主要在做什麼（自述，可多選）：" + "；".join(activities)
        )
    if other:
        lines.append("Q1 補充（暫無工作或其他）：" + other)

    rel = (relationship or "").strip()
    if rel and rel != _USER_CONTEXT_BLANK:
        lines.append("Q2. 感情／家庭狀況（自述）：" + rel)
    rel_note = (relationship_note or "").strip()
    if rel_note:
        lines.append("Q2 補充：" + rel_note)

    stage = (life_stage or "").strip()
    if stage and stage != _USER_CONTEXT_BLANK:
        lines.append("Q3. 目前階段（自述）：" + stage)

    if not lines:
        return ""
    return "【命主現況（選填，僅供解讀參考，不參與排盤計算）】\n" + "\n".join(lines)


def parse_current_dayun(output: str, birth_year: int, birth_month: int, birth_day: int) -> str:
    """Parse the output to find current dayun based on current age.
    
    Args:
        output: The formatted output text
        birth_year: Birth year
        birth_month: Birth month  
        birth_day: Birth day
        
    Returns:
        Current dayun in format like "癸酉" or empty string if not found
    """
    try:
        from datetime import datetime
        today = datetime.now()
        birth_date = datetime(birth_year, birth_month, birth_day)
        current_age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
        
        # Parse dayun lines - format: "9  乙亥 絕 山頭火 ..." or "29 癸酉 死 劍鋒金 ..."
        lines = output.splitlines()
        dayun_pattern = re.compile(r'^\s*(\d+)\s+([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])')
        
        current_dayun = ""
        prev_age = 0
        prev_dayun = ""
        
        for line in lines:
            match = dayun_pattern.match(line)
            if match:
                age = int(match.group(1))
                ganzhi = match.group(2)

                # If current age is before the first listed dayun start age,
                # still show the first dayun (common for very young命主).
                if prev_age == 0 and current_age < age:
                    current_dayun = ganzhi
                    break
                
                # If current age is between prev_age and this age, use prev_dayun
                if prev_age > 0 and prev_age <= current_age < age:
                    current_dayun = prev_dayun
                    break
                # If current age >= this age, this might be the current dayun
                if current_age >= age:
                    current_dayun = ganzhi
                    prev_age = age
                    prev_dayun = ganzhi
                else:
                    # If we've passed the current age, break
                    break
        
        # If we didn't find a match but have a prev_dayun, use it
        if not current_dayun and prev_dayun:
            current_dayun = prev_dayun
            
        return current_dayun
    except Exception as e:
        return ""


def add_current_dayun_marker(output: str, current_dayun: str) -> str:
    """Add a marker line above the dayun list showing current dayun.
    
    Args:
        output: The formatted output text
        current_dayun: Current dayun in format like "癸酉"
        
    Returns:
        Modified output with current dayun marker added
    """
    if not current_dayun:
        return output
    
    lines = output.splitlines()
    result = []
    dayun_pattern = re.compile(r'^\s*(\d+)\s+([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])')
    dayun_found = False
    
    for i, line in enumerate(lines):
        # Check if this is the first dayun line
        match = dayun_pattern.match(line)
        if match and not dayun_found:
            # Add the marker line before the first dayun
            # Use special characters to make it stand out in code block
            # Format with stars to simulate bold: "** 命主當前大運: 癸酉 **"
            marker = f"** 命主當前大運: {current_dayun} **"
            result.append(marker)
            dayun_found = True
        result.append(line)
    
    return '\n'.join(result)


# 12月令 x 12時辰 完整性格分析總表 (144組合)
# Structure: personality_matrix[月令][時辰][屬性]
personality_matrix = {
    # ==========================
    # 第一卷：春季 (Spring)
    # ==========================
    "寅": {  # 正月 (Tiger)
        "name": "寅月",
        "theme": "開局型人格",
        "energy": "啟動、衝動、生發",
        "hours": {
            "子": {"title": "開創 × 深思", "climate": "初春寒木遇上深夜冷水", "function": "子水賦予了強大的直覺與反思能力", "structure": "表面是衝勁型人格，內在卻不停反覆推演，屬於「先想十步才敢動第一步」", "social": "給人聰明、冷靜、有想法的印象，但關鍵時刻常突然消失或延遲回應", "issue": "行動與安全感的拉扯"},
            "丑": {"title": "開創 × 忍耐", "climate": "種子在凍土中掙扎發芽", "function": "丑土提供了極強的耐力與轉化力", "structure": "慢熱耐打型創業者。不像一般寅月人急躁，他們懂得「蹲低跳高」", "social": "沈默寡言的實幹家，常被低估，但最後往往是笑到最後的人", "issue": "壓力內吞"},
            "寅": {"title": "雙倍開局", "climate": "春雷乍響，能量爆發", "function": "純粹的行動力與爆發力", "structure": "領導慾極強的「火車頭」。自信爆棚，自我意識極強，認為自己天生就是主角", "social": "霸氣、強勢、感染力強，但容易忽略他人的感受，聽不進反對意見", "issue": "衝動過頭"},
            "卯": {"title": "闖蕩型外交官", "climate": "木氣極旺，枝繁葉茂", "function": "卯木帶來了靈活的身段與人脈觸角", "structure": "用人脈來開路。他們不是獨行俠，而是善於結盟的開拓者", "social": "熱情、好客、四海皆兄弟。擅長在不同圈子裡穿梭，利用信息差獲利", "issue": "立場易飄"},
            "辰": {"title": "策略型先鋒", "climate": "木氣扎根於濕土，結構穩固", "function": "辰土帶來了複雜的思考結構與整合能力", "structure": "會畫路線圖的創業家。既有開創的衝勁，又有落地的現實感", "social": "給人一種「胸有成竹」的權威感，說話有條理，能說服他人追隨", "issue": "分心與傲慢"},
            "巳": {"title": "點子型創業腦", "climate": "木火相生，能量快速燃燒", "function": "巳火主思維敏捷、變化與口才", "structure": "極度聰明的機會主義者。腦子轉得比誰都快，善於包裝概念", "social": "極具魅力的演說家，能瞬間點燃氣氛，但熱度消退也快", "issue": "三心二意"},
            "午": {"title": "主角型先行者", "climate": "木生火旺，氣勢如虹", "function": "午火代表絕對的聚光燈與行動力", "structure": "氣場最強的開創者。不僅要開始，還要做得轟轟烈烈", "social": "慷慨大方、光明磊落，但極度好面子。需要被讚美，受不了被忽視", "issue": "自我膨脹"},
            "未": {"title": "溫和開創者", "climate": "木氣入庫，能量趨緩", "function": "未土帶來了細膩的情感與照顧特質", "structure": "團隊型的領導者。不像寅時那麼獨裁，他們願意慢下來照顧掉隊的人", "social": "親切、好相處，帶有一種鄰家大哥/大姐的氣質，能凝聚人心", "issue": "不夠狠"},
            "申": {"title": "行動派先鋒", "climate": "金木交戰，變動劇烈", "function": "申金代表執行、肅殺與變革", "structure": "自我衝突極強的改革者。一邊想建構，一邊想推翻。學習能力極快", "social": "反應機靈、說話直率甚至刺耳。給人一種「坐不住、定不下來」的感覺", "issue": "持久性差"},
            "酉": {"title": "理性改革者", "climate": "木氣受制，修剪枝葉", "function": "酉金代表精準、細節與秩序", "structure": "有品味的開創者。不會盲目衝刺，而是先講究規則與美感", "social": "外表優雅高冷，內在其實很有主見。對細節挑剔", "issue": "壓抑與糾結"},
            "戌": {"title": "扛責型開路人", "climate": "木氣合火入庫，轉為責任", "function": "戌土代表忠誠、守護與原則", "structure": "最可靠的創業夥伴。將開創的能量轉化為對團體的責任", "social": "沈穩、講義氣，讓人有安全感。遇到困難會擋在最前面", "issue": "太累"},
            "亥": {"title": "理想型先知", "climate": "水木相生，滋養根基", "function": "亥水代表智慧、深層思維與遠見", "structure": "擁有長遠目光的夢想家。不僅看得到現在，還看得到未來十年", "social": "溫和而深邃，說話有內涵，不急不徐。給人一種「智者」的感覺", "issue": "落地慢"}
        }
    },
    "卯": {  # 二月 (Rabbit)
        "name": "卯月",
        "theme": "關係型人格",
        "energy": "成長、關係、協調",
        "hours": {
            "子": {"title": "敏感洞察者", "climate": "花草遇雨露，細膩滋養", "function": "情緒感知與直覺", "structure": "情緒雷達極度敏銳。能捕捉到空氣中微小的變化，依賴直覺判斷人際關係", "social": "溫柔、貼心，但帶有一種神秘的距離感", "issue": "想太多"},
            "丑": {"title": "默默付出者", "climate": "草木紮根濕土", "function": "忍耐與實務操作", "structure": "現實主義的社交者。不太說漂亮話，而是用實際行動來維護關係", "social": "不搶功、不張揚，是團體中最好的輔助者", "issue": "委屈"},
            "寅": {"title": "人際領導型", "climate": "藤蔓攀附大樹，借力使力", "function": "主導與行動", "structure": "帶人能力強的公關領袖。外圓內方，用柔軟的手段達成強硬的目標", "social": "長袖善舞，既有親和力又有威嚴", "issue": "強勢"},
            "卯": {"title": "極致公關型", "climate": "一片繁花盛開", "function": "純粹的連結與適應", "structure": "生存適應力極強。像水一樣能適應任何容器（環境），極度靈活", "social": "誰都不得罪，八面玲瓏，人緣極佳", "issue": "迷失自我"},
            "辰": {"title": "協調軍師", "climate": "木氣盤根錯節", "function": "整合與策略", "structure": "資源整合高手。能將不同的人脈圈串聯起來，創造新價值", "social": "看起來很忙，總是周旋於各種局中，是信息的集散地", "issue": "猶豫"},
            "巳": {"title": "社交說書人", "climate": "木火通明，花朵綻放", "function": "表達與展現", "structure": "天生的傳播者。能將平凡的關係描述得生動有趣，情緒感染力強", "social": "熱情開朗，是聚會的靈魂人物，絕無冷場", "issue": "不夠深"},
            "午": {"title": "關係主角", "climate": "木生火旺，熱情奔放", "function": "焦點與自我展現", "structure": "渴望被愛與關注。他們建立關係是為了證明自己的價值", "social": "大方熱情，像太陽一樣溫暖人，但情緒起伏大", "issue": "情緒化"},
            "未": {"title": "照顧型核心", "climate": "花園中的沃土", "function": "包容與養育", "structure": "母性/父性極強的守護者。喜歡照顧弱小，在付出中獲得滿足感", "social": "溫柔敦厚，別人有困難第一個想到他。貴人運通常很好", "issue": "過勞"},
            "申": {"title": "人際玩家", "climate": "乙庚合（相吸又相剋）", "function": "變動與現實利益", "structure": "現實又靈活的社交高手。交朋友帶有目的性，但也非常講究互惠", "social": "圈層跨度大，能與三教九流打交道，手腕高明", "issue": "浮動"},
            "酉": {"title": "精緻社交者", "climate": "修剪花木，追求完美", "function": "原則與距離", "structure": "有潔癖的社交者。對朋友挑選嚴格，寧缺勿濫", "social": "彬彬有禮但有明顯的界線感，給人高冷的印象", "issue": "孤單"},
            "戌": {"title": "義氣型後盾", "climate": "藤纏樹，緊密結合", "function": "忠誠與責任", "structure": "一旦認定朋友，就是一輩子。非常重視承諾與契約精神", "social": "沈穩可靠，口風緊，是大家傾訴秘密的對象", "issue": "扛太多"},
            "亥": {"title": "療癒型存在", "climate": "水生木，滋養生長", "function": "智慧與寬容", "structure": "天生的心理導師。具有強大的同理心，能吸收他人的負能量", "social": "溫和無害，讓人想靠近，這是一種靈魂層面的吸引力", "issue": "逃避衝突"}
        }
    },
    "辰": {  # 三月 (Dragon)
        "name": "辰月",
        "theme": "結構/策略型人格",
        "energy": "結構、轉化、複雜",
        "hours": {
            "子": {"title": "策士型思考者", "climate": "水庫與水互動，思維深沈", "function": "智謀與計算", "structure": "極度聰明的佈局者。善於處理複雜資訊，將混亂歸納出秩序", "social": "話不多，但句句切中要害。給人城府較深的感覺", "issue": "內耗"},
            "丑": {"title": "長期建設者", "climate": "濕土疊加，厚重穩固", "function": "固執與耐力", "structure": "如同推土機般的執行者。認定目標後，十頭牛都拉不回來", "social": "固執、不善變通，但極度可靠。是做基建與長期項目的好手", "issue": "悶"},
            "寅": {"title": "戰略領導者", "climate": "木土交戰，開拓疆土", "function": "霸氣與決策", "structure": "具有大局觀的領導人。能看到宏觀結構，又有執行魄力", "social": "威嚴、有壓迫感，對下屬要求嚴格，講究效率與結果", "issue": "壓迫"},
            "卯": {"title": "結構外交官", "climate": "木土相剋又相合", "function": "協調與手段", "structure": "在體制內游刃有餘的高手。懂得利用規則與人脈來達成目的", "social": "外表溫和，手段老練。是解決複雜糾紛的最佳人選", "issue": "模糊"},
            "辰": {"title": "多線軍師", "climate": "土氣疊加，自刑", "function": "複製與複雜化", "structure": "思維極度複雜，同時運作多條線路。能力強，但容易自我打架", "social": "看起來強大自信，但私下常常自我否定", "issue": "分散"},
            "巳": {"title": "策略說服者", "climate": "火生土，暖局", "function": "表達與洞察", "structure": "懂得行銷「結構」的人。能把枯燥的計畫說得天花亂墜，極具煽動性", "social": "熱情、有說服力，善於引導輿論", "issue": "價值不穩"},
            "午": {"title": "指揮型主角", "climate": "火土相生，焦躁", "function": "展現與競爭", "structure": "好勝心極強的指揮官。不僅要有權力，還要有榮耀", "social": "氣場全開，喜歡發號施令，受不了別人比自己強", "issue": "好勝"},
            "未": {"title": "穩定策士", "climate": "土氣沈重", "function": "包容與保守", "structure": "最穩健的守成者。風險厭惡者，每一步都經過精算", "social": "溫和沈默，但非常有主見。不做沒把握的事", "issue": "慢"},
            "申": {"title": "機動軍師", "climate": "土生金，轉化輸出", "function": "執行與靈活", "structure": "將策略快速轉化為行動。腦子動得快，手腳也快", "social": "機智幽默，解決問題能力強，是團隊的救火隊", "issue": "不專注"},
            "酉": {"title": "制度設計者", "climate": "辰酉合金，原則性強", "function": "細節與完美", "structure": "天生的架構師。善於設計SOP、法律條文或精密系統", "social": "嚴謹、一絲不苟，眼裡容不下一粒沙子", "issue": "僵化"},
            "戌": {"title": "守成型軍師", "climate": "土氣對沖，動盪", "function": "防守與責任", "structure": "危機感極強的管理者。總是在預防最壞的情況發生", "social": "嚴肅、焦慮，總是眉頭深鎖，但非常負責", "issue": "疲憊"},
            "亥": {"title": "長線規劃者", "climate": "土剋水（入庫），財星歸位", "function": "智慧與積累", "structure": "善於理財與資源配置的規劃師。懂得「放長線釣大魚」", "social": "低調、深藏不露，往往是隱形的富豪或決策者", "issue": "遲疑"}
        }
    },
    # ==========================
    # 第二卷：夏季 (Summer)
    # ==========================
    "巳": {  # 四月 (Snake)
        "name": "巳月",
        "theme": "啟動/變動型人格",
        "energy": "啟動、思維、表達",
        "hours": {
            "子": {"title": "聰明但心浮", "climate": "熱氣遇上冷水，蒸氣騰騰", "function": "冷靜與反思", "structure": "極度敏感的聰明人。內在處於水火交戰狀態，思維跳躍極快", "social": "反應快、口才好，但給人一種不穩定的感覺，情緒忽冷忽熱", "issue": "焦慮"},
            "丑": {"title": "慢熱智者", "climate": "火生濕土，光芒內斂", "function": "轉化與沈澱", "structure": "韜光養晦的策劃者。將巳月的浮躁轉化為丑土的執行力", "social": "含蓄、溫和，不愛出風頭，但關鍵時刻見解獨到", "issue": "壓抑"},
            "寅": {"title": "主導型思維", "climate": "木火相生但刑動，火勢猛烈", "function": "衝動與開創", "structure": "急性子的改革派。思維與行動同步加速，對現狀極不耐煩", "social": "強勢、語速快、咄咄逼人，具有煽動性", "issue": "易怒"},
            "卯": {"title": "社交高手", "climate": "木火通明，氣象一新", "function": "靈活與人脈", "structure": "資訊傳播的核心節點。善於收集情報並散播出去，像風一樣無孔不入", "social": "親切熱絡，話題豐富，是八卦或新聞的轉運站", "issue": "膚淺"},
            "辰": {"title": "策略整合", "climate": "火生濕土，能量落地", "function": "結構與緩衝", "structure": "務實的理想主義者。雖然點子多，但辰土賦予了現實感", "social": "穩重中帶有熱情，能說服他人加入自己的計畫", "issue": "算計"},
            "巳": {"title": "資訊核心", "climate": "火氣疊加，變動極致", "function": "複製與擴散", "structure": "停不下來的過動腦。資訊焦慮症患者，無法忍受空白，必須不斷輸入輸出", "social": "極度健談，甚至聒噪。注意力渙散，很難專注聽別人說話", "issue": "躁動"},
            "午": {"title": "話題中心", "climate": "火勢轉旺，進入高峰", "function": "展現與競爭", "structure": "極具魅力的表演者。巳火的思維加上午火的行動，讓他們天生就在舞台中央", "social": "光鮮亮麗，氣場強大，喜歡被讚美與注視", "issue": "虛榮"},
            "未": {"title": "溫和輸出", "climate": "火氣漸收，燥土保溫", "function": "包容與餘溫", "structure": "暖心的說服者。不像其他巳月人那麼尖銳，他們懂得用溫情攻勢來推銷觀點", "social": "親切、有耐心，像個嘮叨但好心的長輩", "issue": "猶豫"},
            "申": {"title": "快進快出", "climate": "火金交戰又相合，變數大", "function": "執行與投機", "structure": "機會主義的極致。腦子轉得快，手腳也快，善於捕捉稍縱即逝的利益", "social": "靈活多變，今天跟你是朋友，明天可能就是對手，界線模糊", "issue": "不穩"},
            "酉": {"title": "精準表達", "climate": "火煉真金，成器之象", "function": "細節與原則", "structure": "犀利的評論家。巳火的思維聚焦在酉金的細節上，眼光毒辣", "social": "說話講究邏輯與美感，但容易挑剔刻薄，不留情面", "issue": "完美主義"},
            "戌": {"title": "責任發聲", "climate": "火入庫，轉為內斂", "function": "守護與誠信", "structure": "理念的捍衛者。將活躍的思維轉化為對某種信仰或原則的堅持", "social": "正直、敢言，路見不平會發聲，是團體中的正義之聲", "issue": "說教"},
            "亥": {"title": "觀察派智者", "climate": "水火對衝，激盪思維", "function": "深層智慧與直覺", "structure": "矛盾的哲學家。外在活躍，內在深沈。常在「入世」與「出世」之間拉扯", "social": "讓人看不透，有時熱情如火，有時冷若冰霜", "issue": "分裂"}
        }
    },
    "午": {  # 五月 (Horse)
        "name": "午月",
        "theme": "高峰/主角型人格",
        "energy": "高峰、主角、火力",
        "hours": {
            "子": {"title": "外熱內冷", "climate": "水火極致對沖", "function": "冷靜與深淵", "structure": "雙重人格的極致。白天是太陽，晚上是冰山。情緒起伏極大", "social": "公眾場合熱情大方，私底下卻極度孤僻、憂鬱", "issue": "極端"},
            "丑": {"title": "硬撐型", "climate": "烈火烤濕土", "function": "忍耐與固執", "structure": "沈默的燃燒者。內心熱情似火，外表卻木訥沈重。把能量都用在「忍耐」上", "social": "任勞任怨，看起來脾氣好，但其實內心積壓了大量不滿", "issue": "鑽牛角尖"},
            "寅": {"title": "霸氣領導", "climate": "木火通明，氣勢磅礴", "function": "開創與權力", "structure": "天生的帝王性格。自信、果斷、目光遠大，認為自己生來就是要幹大事的", "social": "氣場強大，讓人不由自主想追隨，但聽不進反對意見", "issue": "傲慢"},
            "卯": {"title": "人氣王", "climate": "乾柴烈火，一點就著", "function": "人緣與桃花", "structure": "大眾情人。情感豐富，渴望被愛，像一團需要不斷添加柴火的火焰", "social": "熱情浪漫，異性緣極佳，但也容易陷入情感糾紛", "issue": "依賴"},
            "辰": {"title": "指揮官", "climate": "火生濕土，泄其燥氣", "function": "結構與執行", "structure": "有謀略的猛將。辰土能調節午火的躁動，將熱情轉化為具體的執行計畫", "social": "既有領導力，又能體恤下屬，是剛柔並濟的管理者", "issue": "野心太大"},
            "巳": {"title": "舞台說書人", "climate": "火氣連天", "function": "思維與表達", "structure": "熱情的演講家。思維活躍，感染力極強，能瞬間點燃群眾的情緒", "social": "愛說話、愛表現，哪裡熱鬧往哪裡鑽，怕冷場", "issue": "浮誇"},
            "午": {"title": "雙主角", "climate": "烈日當空，無處躲藏", "function": "極致的自我", "structure": "絕對的自我中心。能量太強無處宣洩，容易轉向自我攻擊或極度亢奮", "social": "性格剛烈，直腸子，愛恨分明，眼睛裡容不下一粒沙子", "issue": "暴躁"},
            "未": {"title": "溫暖核心", "climate": "日月同輝，火土相生", "function": "包容與照顧", "structure": "大家長型人物。將午火的熱情轉化為對人的照顧，光芒變得柔和溫暖", "social": "大方、體貼，喜歡照顧人，是團隊中的精神支柱", "issue": "犧牲"},
            "申": {"title": "玩樂高手", "climate": "火煉金，變動與控制", "function": "行動與享樂", "structure": "精力旺盛的實用主義者。做事講求效率，玩起來也很瘋，追求高強度的生活體驗", "social": "豪爽、講義氣，但也比較強勢，喜歡掌控局面", "issue": "急躁"},
            "酉": {"title": "光環包裝", "climate": "火金相克，打造器皿", "function": "原則與美感", "structure": "注重形象的偶像派。非常在意別人怎麼看自己，將「優秀」當作一種表演", "social": "外表光鮮，舉止得體，但有距離感，不輕易暴露缺點", "issue": "面子"},
            "戌": {"title": "扛責英雄", "climate": "火歸庫，能量轉化", "function": "責任與守護", "structure": "悲劇英雄原型。有強烈的使命感，願意為了大局燃燒自己", "social": "忠誠、可靠，遇到危難時會挺身而出，讓人很有安全感", "issue": "沈重"},
            "亥": {"title": "退場思考者", "climate": "水火暗合，能量潛藏", "function": "智慧與心靈", "structure": "靈性探索者。外表看是午火的陽光，內心卻嚮往亥水的寧靜與深邃", "social": "看似合群，其實內心住著一個隱士，喜歡獨處與思考", "issue": "矛盾"}
        }
    },
    "未": {  # 六月 (Goat)
        "name": "未月",
        "theme": "穩定/照顧型人格",
        "energy": "穩定、照顧、收尾",
        "hours": {
            "子": {"title": "療癒者", "climate": "燥土遇水，轉為泥濘", "function": "敏感與直覺", "structure": "敏感的守護者。土的包容加上水的細膩，能敏銳感知他人的痛苦", "social": "溫柔、善解人意，但情緒容易受他人影響，顯得優柔寡斷", "issue": "情緒干擾"},
            "丑": {"title": "耐力核心", "climate": "冷熱土對沖，崩解", "function": "固執與積累", "structure": "堅如磐石的執行者。性格極度固執，認定的事情絕不改變，耐力驚人", "social": "沈默寡言，甚至有點笨拙，但極度可靠。不容易生氣，一生氣很可怕", "issue": "僵化"},
            "寅": {"title": "溫和領導", "climate": "木土相剋，入庫", "function": "開創與權威", "structure": "內斂的掌權者。不像午月那樣張揚，他們是用德行與資歷來服眾", "social": "穩重、有威嚴，但帶有一種長者的慈祥感，善於守成", "issue": "保守"},
            "卯": {"title": "關係守護", "climate": "木土相生，扎根", "function": "人際與協調", "structure": "強大的連結者。善於經營長久的人際關係，將朋友轉化為家人", "social": "隨和、好客，家裡總是高朋滿座，極度重視人情味", "issue": "界線不清"},
            "辰": {"title": "後勤軍師", "climate": "土氣疊加，厚重", "function": "結構與資源", "structure": "資源管理者。善於盤點、分類與儲存，是最好的大管家", "social": "踏實、負責，做事有條不紊，不喜歡變動", "issue": "沈悶"},
            "巳": {"title": "溫暖表達", "climate": "火生燥土，更熱", "function": "思維與口才", "structure": "熱心的教育家。喜歡傳授經驗，把自己的知識轉化為對人的幫助", "social": "熱情、愛操心，喜歡給建議，有時會讓人覺得囉唆", "issue": "干涉"},
            "午": {"title": "照顧型主角", "climate": "火土相生，熱情", "function": "展現與奉獻", "structure": "燃燒自己的蠟燭。將個人的光芒完全奉獻給團體或家庭，極具奉獻精神", "social": "陽光、溫暖，總是笑臉迎人，把苦水往肚子裡吞", "issue": "透支"},
            "未": {"title": "極度付出", "climate": "土氣極旺，焦躁", "function": "固執與孤獨", "structure": "孤獨的修行者。雖然外表隨和，但內心有一塊誰都進不去的聖地。耐性極強", "social": "看起來很好相處，但其實很難真正交心，習慣一個人扛事", "issue": "麻木"},
            "申": {"title": "輕鬆支援", "climate": "土生金，洩秀", "function": "行動與技術", "structure": "有技術的實幹家。將穩定的個性轉化為專業技能，做事乾淨利落", "social": "務實、不廢話，喜歡用解決問題來表達關心", "issue": "功利"},
            "酉": {"title": "安靜美感", "climate": "土生金，成型", "function": "細節與審美", "structure": "生活美學家。在平淡的生活中追求精緻與秩序，有獨特的品味", "social": "優雅、安靜，不喜歡吵雜的環境，與人交往淡淡的", "issue": "挑剔"},
            "戌": {"title": "家庭靠山", "climate": "土氣相刑，厚重", "function": "責任與原則", "structure": "沈重的守護神。對家庭或團體有無比沈重的責任感，認為自己必須撐起一片天", "social": "嚴肅、古板，不苟言笑，但絕對值得信賴", "issue": "沈重負擔"},
            "亥": {"title": "包容型智者", "climate": "土剋水，轉化", "function": "智慧與寬容", "structure": "大肚能容的長者。亥水帶來了智慧與流動，軟化了未土的固執", "social": "豁達、開朗，能包容各種不同的人，具有宗教情懷", "issue": "無原則"}
        }
    },
    # ==========================
    # 第三卷：秋季 (Autumn)
    # ==========================
    "申": {  # 七月 (Monkey)
        "name": "申月",
        "theme": "行動/變化型人格",
        "energy": "行動、學習、變化",
        "hours": {
            "子": {"title": "思考快", "climate": "金生水旺，源源不絕", "function": "智慧與流動", "structure": "流動的策略家。行動力與思考力完美結合，反應極快，善於順水推舟", "social": "聰明、靈活，但也給人一種「滑溜」的感覺，很難抓到他的把柄", "issue": "投機"},
            "丑": {"title": "技術累積", "climate": "寒土生金，金庫收納", "function": "忍耐與鑽研", "structure": "實務型專家。將申月的好動轉化為對技術的深耕，能在專業領域沈澱很久", "social": "話不多，用實力說話，給人一種冷靜專業的信任感", "issue": "固執"},
            "寅": {"title": "行動領導", "climate": "金木交戰，動盪激烈", "function": "開創與野心", "structure": "戰場上的將軍。人生充滿衝突與挑戰，喜歡在混亂中建立秩序，行動力極強", "social": "說話直、脾氣硬，喜歡衝撞體制，容易樹敵也容易立功", "issue": "受傷"},
            "卯": {"title": "人際靈活", "climate": "金克木，但在暗中結合", "function": "協調與手段", "structure": "現實的交涉家。外表看起來強硬（金），其實私底下手腕柔軟（木），懂得利益交換", "social": "精明、務實，不會做虧本生意，人際關係建立在互惠基礎上", "issue": "算計"},
            "辰": {"title": "策略調度", "climate": "土生金，水庫潤澤", "function": "結構與緩衝", "structure": "大型專案經理。能駕馭複雜的變化，將混亂的資源整合成有序的系統", "social": "穩重、有大將之風，能協調各方利益，解決矛盾", "issue": "權謀"},
            "巳": {"title": "資訊操作", "climate": "火金相煉，變數極大", "function": "思維與變動", "structure": "聰明的投機客。善於在危機中尋找轉機，能言善道，適應力極強", "social": "八面玲瓏，情報靈通，但立場容易搖擺，讓人看不透", "issue": "焦慮"},
            "午": {"title": "玩中帶火", "climate": "火煉頑金，成器", "function": "展現與控制", "structure": "有紀律的冒險家。喜歡挑戰高難度，但會有計畫地進行，不是盲目衝動", "social": "瀟灑、帥氣，有領導魅力，喜歡帶頭玩樂或創業", "issue": "好勝"},
            "未": {"title": "穩定後援", "climate": "土生金，溫燥", "function": "包容與支撐", "structure": "穩健的執行者。申月的衝動被未土拉住，變得更務實、更有耐性", "social": "溫和中帶著原則，是團隊中默默做事的可靠夥伴", "issue": "被動"},
            "申": {"title": "變化王", "climate": "金氣疊加，動能極強", "function": "複製與擴散", "structure": "永遠在路上的旅人。無法忍受一成不變，必須不斷移動、學習、改變", "social": "活潑、好動，朋友遍天下，但很難深交，因為他隨時準備離開", "issue": "無根"},
            "酉": {"title": "效率專家", "climate": "金氣純粹，銳利", "function": "細節與完美", "structure": "精準的機器。邏輯嚴密，做事講求絕對的效率與SOP，不容許誤差", "social": "冷靜、客觀，就事論事，不講人情，容易讓人覺得冷血", "issue": "苛刻"},
            "戌": {"title": "責任行動派", "climate": "金氣入庫，堅硬", "function": "守護與原則", "structure": "忠誠的執行官。將行動力貢獻給組織或信仰，執行力強且忠誠度高", "social": "剛毅木訥，一諾千金，是值得託付重任的對象", "issue": "死板"},
            "亥": {"title": "觀察型玩家", "climate": "金生水，流動", "function": "智慧與隱藏", "structure": "冷靜的旁觀者。雖然身處熱鬧的環境，心靈卻保持著抽離的觀察狀態", "social": "看似合群愛玩，其實內心孤僻，喜歡獨處鑽研自己感興趣的事", "issue": "虛無"}
        }
    },
    "酉": {  # 八月 (Rooster)
        "name": "酉月",
        "theme": "精緻/原則型人格",
        "energy": "精煉、秩序、原則",
        "hours": {
            "子": {"title": "冷靜思辨", "climate": "金寒水冷，清澈", "function": "思考與直覺", "structure": "犀利的評論家。思維邏輯極強，能一眼看出事物的破綻，語言天賦高", "social": "說話尖銳、幽默但帶刺，喜歡智力遊戲，不喜歡笨蛋", "issue": "刻薄"},
            "丑": {"title": "完美耐力", "climate": "濕土生金，穩固", "function": "堅持與積累", "structure": "工匠精神的代表。願意花一輩子把一件小事做到極致，追求完美的品質", "social": "內斂、沈穩，不善言辭，但作品或成果會讓人驚艷", "issue": "固步自封"},
            "寅": {"title": "強勢改革", "climate": "金克木，修剪", "function": "開創與權力", "structure": "嚴厲的管理者。善於制定規則並嚴格執行，喜歡糾正別人的錯誤", "social": "威嚴、挑剔，對下屬要求極高，讓人敬畏但不敢親近", "issue": "控制"},
            "卯": {"title": "禮貌外交", "climate": "金木對衝，折斷", "function": "社交與適應", "structure": "矛盾的紳士/淑女。外表禮貌客氣（卯），內心卻有嚴格的界線（酉）", "social": "看起來好相處，其實很難真正走進他的內心，忽冷忽熱", "issue": "虛偽"},
            "辰": {"title": "制度設計", "climate": "辰酉合金，結構化", "function": "規劃與整合", "structure": "體制的維護者。天生適合在大機構運作，善於利用規則往上爬", "social": "得體、專業，做事滴水不漏，是完美的職業經理人形象", "issue": "功利"},
            "巳": {"title": "精準表達", "climate": "火煉金，光亮", "function": "演講與展現", "structure": "明星級的發言人。不僅長得好看或有氣質，說話還非常有邏輯與說服力", "social": "魅力十足，注重儀表，在人群中閃閃發光", "issue": "包袱"},
            "午": {"title": "舞台包裝", "climate": "火克金，塑形", "function": "表演與熱情", "structure": "追求極致的表演者。對美感與形式有近乎偏執的要求，要在舞台上呈現最完美的一面", "social": "華麗、張揚，喜歡聽好聽話，受不了批評", "issue": "脆弱"},
            "未": {"title": "內斂照顧", "climate": "燥土生金，溫存", "function": "包容與守護", "structure": "有原則的照顧者。雖然會照顧人，但會有自己的規矩，不是無底線的溺愛", "social": "溫和有禮，給人一種乾淨、舒適的感覺，像精緻的下午茶", "issue": "糾結"},
            "申": {"title": "技術高手", "climate": "金氣混雜，銳利", "function": "行動與操作", "structure": "刀法精湛的外科醫生。技術高超，執行力強，解決問題快狠準", "social": "幹練、直率，不喜歡拖泥帶水，對笨手笨腳的人沒耐心", "issue": "競爭"},
            "酉": {"title": "完美主義", "climate": "金氣極致，寒氣逼人", "function": "挑剔與自省", "structure": "自我折磨的藝術家。對自己極度嚴苛，永遠覺得還不夠好，眼裡只有缺點", "social": "清高、孤傲，帶有一種憂鬱的氣質，很難取悅", "issue": "自刑"},
            "戌": {"title": "原則守門員", "climate": "金氣入庫，防禦", "function": "責任與固執", "structure": "鐵面無私的法官。死守原則與規定，講究黑白分明，不講情面", "social": "嚴肅、冷硬，讓人覺得不好溝通，但絕對公正", "issue": "孤立"},
            "亥": {"title": "哲學型美感", "climate": "金水相生，秀氣", "function": "智慧與感性", "structure": "唯美主義的詩人。金的結構加上水的流動，產生了獨特的美學與哲思", "social": "才華洋溢，氣質脫俗，談吐不凡，受人仰慕", "issue": "沈溺"}
        }
    },
    "戌": {  # 九月 (Dog)
        "name": "戌月",
        "theme": "守成/責任型人格",
        "energy": "守成、責任、承擔",
        "hours": {
            "子": {"title": "冷靜後盾", "climate": "土克水，圍堵", "function": "思考與觀察", "structure": "冷靜的守門人。在危機中能保持清醒，用理性來控制混亂的局面", "social": "平常話不多，但發生事情時會第一時間跳出來解決，讓人安心", "issue": "封閉"},
            "丑": {"title": "硬撐型", "climate": "燥土與濕土相刑", "function": "忍耐與固執", "structure": "苦行僧。人生信條是「吃得苦中苦」，習慣給自己加壓，忍耐力極限", "social": "倔強、不服輸，遇到困難死扛，不願意求助", "issue": "積怨"},
            "寅": {"title": "扛責領導", "climate": "木土相剋又相合", "function": "開創與燃燒", "structure": "使命型領袖。將責任感轉化為強大的行動力，為了團隊願景而衝鋒陷陣", "social": "熱血、有擔當，像大哥大姐一樣罩著大家，極具號召力", "issue": "過勞"},
            "卯": {"title": "關係守門", "climate": "木土相合，穩固", "function": "人際與協調", "structure": "忠誠的夥伴。對朋友或伴侶極度忠誠，是那種「你贏我陪你君臨天下，你輸我陪你東山再起」的人", "social": "溫和、可靠，非常重視承諾，一旦答應絕不反悔", "issue": "盲目"},
            "辰": {"title": "後台策士", "climate": "土氣對沖，動盪", "function": "謀略與變動", "structure": "危機處理專家。越是動盪的環境越能激發他的潛能，善於衝破僵局", "social": "強勢、機智，喜歡辯論，這是一種透過衝突來尋找真理的性格", "issue": "焦躁"},
            "巳": {"title": "發言代表", "climate": "火入庫，溫暖", "function": "思維與表達", "structure": "理念傳播者。善於將生硬的原則轉化為溫暖的語言，去感染他人", "social": "熱誠、正向，喜歡鼓勵別人，是很好的精神導師", "issue": "好為人師"},
            "午": {"title": "責任主角", "climate": "火土相生，熱烈", "function": "展現與榮耀", "structure": "榮譽至上的戰士。為了榮譽與責任而戰，極度愛面子，但也極度負責", "social": "光明磊落、慷慨大方，是團體中的靈魂人物", "issue": "死撐"},
            "未": {"title": "家庭支柱", "climate": "燥土相刑，厚重", "function": "包容與守護", "structure": "沈默的守護者。對於家庭或小團體有極深的執著，願意犧牲自己來成全大局", "social": "樸實、沈穩，不善言辭，但會默默把事情做好", "issue": "悲情"},
            "申": {"title": "行動支援", "climate": "土生金，輸出", "function": "執行與義氣", "structure": "講義氣的執行者。只要朋友一聲令下，赴湯蹈火在所不辭", "social": "豪爽、乾脆，不喜歡囉唆，是最好的行動夥伴", "issue": "魯莽"},
            "酉": {"title": "制度守護", "climate": "土生金，原則", "function": "秩序與細節", "structure": "傳統的維護者。非常尊重傳統與規則，看不慣破壞規矩的人", "social": "保守、謹慎，做事一板一眼，讓人覺得有點古板", "issue": "僵化"},
            "戌": {"title": "責任極重", "climate": "土氣極旺，封閉", "function": "固執與信仰", "structure": "孤獨的信徒。對某種信仰或目標有著宗教般的狂熱與堅持，耐得住極致的寂寞", "social": "孤僻、深沈，不容易打開心房，但內心世界非常豐富", "issue": "隔絕"},
            "亥": {"title": "沉默智者", "climate": "土克水，收藏", "function": "智慧與深藏", "structure": "大智若愚的高人。看透了人情世故，選擇沈默與包容", "social": "隨和但有底線，平時不露鋒芒，關鍵時刻能給出極具智慧的建議", "issue": "消極"}
        }
    },
    # ==========================
    # 第四卷：冬季 (Winter)
    # ==========================
    "亥": {  # 十月 (Pig)
        "name": "亥月",
        "theme": "遠見/包容型人格",
        "energy": "遠見、財星、包容",
        "hours": {
            "子": {"title": "智慧型", "climate": "水氣連成一片，浩瀚無邊", "function": "思考與流動", "structure": "流動的百科全書。求知慾極強，吸收資訊像海綿一樣，沒有什麼是他不想了解的", "social": "聰明、機靈，與人交談時總能拋出新觀點，但因為思維跳太快，常讓人跟不上", "issue": "漂泊"},
            "丑": {"title": "慢累型", "climate": "水流帶動泥沙，沈重", "function": "忍耐與執行", "structure": "負重前行的智者。有亥水的聰明，但被丑土拖住，必須處理大量繁瑣的實務", "social": "外表看起來有點疲憊或嚴肅，但辦事非常牢靠，是解決爛攤子的高手", "issue": "拖延"},
            "寅": {"title": "理想領導", "climate": "水生木，生機勃發", "function": "開創與願景", "structure": "仁慈的領袖。將智慧轉化為對未來的願景，具有強大的人文關懷與號召力", "social": "溫和、大氣，不靠威權壓人，而是用理念感染人，團隊凝聚力強", "issue": "濫情"},
            "卯": {"title": "溫柔溝通", "climate": "水滋養木，柔順", "function": "協調與美感", "structure": "心靈療癒師。直覺敏銳，能洞察人心，擅長用溫柔的語言化解衝突", "social": "親切、優雅，人緣極佳，大家有心事都喜歡找他傾訴", "issue": "依賴"},
            "辰": {"title": "長線策劃", "climate": "水歸庫，深沈", "function": "謀略與收藏", "structure": "深海裡的潛艇。平時不顯山露水，其實一直在佈局，城府深，耐得住寂寞", "social": "低調、神秘，說話保留三分，讓人覺得深不可測", "issue": "孤疑"},
            "巳": {"title": "思考輸出", "climate": "水火激盪，蒸發", "function": "辯證與衝擊", "structure": "激進的改革家。思想前衛，喜歡挑戰傳統，總能看到現有體制的漏洞", "social": "犀利、直率，語出驚人，雖然有才華，但容易得罪保守派", "issue": "動盪"},
            "午": {"title": "理想主角", "climate": "水火既濟，平衡", "function": "展現與行動", "structure": "外向的思想家。內心有深度的思考，外在又有熱情的行動力，知行合一", "social": "既有親和力又有智慧，能與不同層次的人交流，社交手腕高明", "issue": "精神潔癖"},
            "未": {"title": "穩定支持", "climate": "水土交融，滋養", "function": "包容與守護", "structure": "幕後的推動者。不求台前的掌聲，默默用資源與智慧支持他人成功", "social": "謙虛、退讓，凡事為人著想，是團隊中最溫暖的存在", "issue": "自我犧牲"},
            "申": {"title": "策略行動", "climate": "金生水，源頭", "function": "執行與學習", "structure": "高智商的工程師。邏輯清晰，學習能力超強，能快速掌握新技術並應用", "social": "理性、客觀，喜歡探討技術或理論問題，對情緒話題不感興趣", "issue": "冷漠"},
            "酉": {"title": "冷靜分析", "climate": "金水相生，清澈", "function": "細節與批判", "structure": "敏銳的觀察家。具有顯微鏡般的觀察力，能發現別人忽略的細節與美感", "social": "清高、挑剔，品味獨特，喜歡與有才華的人交往", "issue": "消極"},
            "戌": {"title": "守護型", "climate": "水土相剋，堤防", "function": "責任與原則", "structure": "傳統的智者。用傳統智慧或道德規範來約束自己，具有強烈的使命感", "social": "正直、嚴肅，不苟言笑，是維護社會秩序的中堅力量", "issue": "壓抑"},
            "亥": {"title": "雙亥(觀察極致)", "climate": "水氣漫延，無邊", "function": "深沈與流動", "structure": "深沈的哲學家。對生命本質有深刻的思考，直覺極強，甚至帶有通靈特質", "social": "隨波逐流，看似沒有主見，其實是因為看透了，覺得「都行」", "issue": "迷茫"}
        }
    },
    "子": {  # 十一月 (Rat)
        "name": "子月",
        "theme": "蓄能/洞察型人格",
        "energy": "蓄能、洞察、智慧",
        "hours": {
            "子": {"title": "深海型人格", "climate": "極寒之水，深不可測", "function": "隱藏與謀略", "structure": "絕對的隱士。思想深邃得像馬里亞納海溝，沒有人知道他在想什麼", "social": "極度保護隱私，外表冷靜甚至冷漠，但內心活動極其劇烈", "issue": "孤獨"},
            "丑": {"title": "耐力智慧", "climate": "冰土凍結，固態", "function": "忍耐與積累", "structure": "苦行僧式的學者。能忍受常人無法忍受的枯燥，專注於某一領域的研究", "social": "沈默、堅毅，不善社交，但一旦開口往往語出驚人", "issue": "固執"},
            "寅": {"title": "內斂野心", "climate": "水生木，潛能", "function": "醞釀與啟動", "structure": "蟄伏的龍。外表安靜，內心卻燃燒著巨大的野心，在等待一個時機一飛沖天", "social": "謙虛、好學，給人一種潛力股的感覺，讓人不敢小看", "issue": "焦急"},
            "卯": {"title": "情緒感知", "climate": "寒木受凍，敏感", "function": "直覺與感受", "structure": "敏感的藝術家。對情緒、氣氛的變化極度敏感，容易受傷也容易感動", "social": "細膩、溫柔，但情緒化嚴重，讓人覺得有點神經質", "issue": "內耗"},
            "辰": {"title": "深層軍師", "climate": "水庫蓄水，能量大", "function": "規劃與權力", "structure": "幕後操盤手。善於運用權術與策略，控制慾強，喜歡在幕後掌控全局", "social": "威嚴、深沈，讓人敬畏，是天生的政治家性格", "issue": "陰沈"},
            "巳": {"title": "聰明但飄", "climate": "水火交戰，霧氣", "function": "思維與變幻", "structure": "鬼才型人物。思維跳躍，不受傳統邏輯束縛，常有驚人的創意", "social": "機智、幽默，但有點狡猾，讓人覺得不可靠", "issue": "投機"},
            "午": {"title": "外熱內冷", "climate": "水火對衝，極端", "function": "衝突與爆發", "structure": "矛盾的綜合體。理性與感性極端衝突，行為模式往往出人意料", "social": "情緒起伏大，時而熱情如火，時而冷若冰霜，讓人無所適從", "issue": "崩潰"},
            "未": {"title": "溫柔療癒", "climate": "濕土混水，混亂", "function": "敏感與包容", "structure": "受傷的治癒者。因為自己經歷過痛苦，所以特別能理解別人的痛", "social": "溫柔、被動，容易吸引那些需要幫助的人，成為情緒垃圾桶", "issue": "界線"},
            "申": {"title": "思考行動", "climate": "金水相生，流暢", "function": "邏輯與執行", "structure": "理性的執行者。思維清晰，做事有條理，能將計畫完美執行", "social": "乾練、聰明，講求效率，不喜歡拖泥帶水", "issue": "算計"},
            "酉": {"title": "冷靜判斷", "climate": "金寒水冷，銳利", "function": "分析與批判", "structure": "冰冷的法官。用絕對的理性來審視世界，不帶一絲情感色彩", "social": "冷靜、客觀，說話直接且尖銳，不留情面", "issue": "冷血"},
            "戌": {"title": "理性靠山", "climate": "土剋水，止流", "function": "責任與控制", "structure": "理性的守護者。用強大的意志力來控制情緒，是團體中的定海神針", "social": "沈穩、可靠，做事有分寸，讓人感到安全", "issue": "壓抑"},
            "亥": {"title": "哲學型智者", "climate": "水勢浩大，通透", "function": "智慧與遠見", "structure": "通透的悟道者。智慧極高，看事情往往能直達本質，不被表象迷惑", "social": "豁達、隨緣，與世無爭，帶有一種出世的氣質", "issue": "虛無"}
        }
    },
    "丑": {  # 十二月 (Ox)
        "name": "丑月",
        "theme": "忍耐/累積型人格",
        "energy": "忍耐、累積、厚發",
        "hours": {
            "子": {"title": "暗中觀察", "climate": "泥濘濕寒，隱密", "function": "思考與直覺", "structure": "沈默的策略家。外表木訥，內心精明，善於在暗中觀察局勢", "social": "低調、不張揚，喜歡躲在角落裡看著大家表演", "issue": "陰鬱"},
            "丑": {"title": "極耐型", "climate": "凍土疊加，僵硬", "function": "固執與堅持", "structure": "愚公移山。認定一件事就會死磕到底，撞了南牆也不回頭", "social": "極度固執，不善言辭，但絕對忠誠可靠", "issue": "封閉"},
            "寅": {"title": "慢熱領導", "climate": "寒土培木，生發難", "function": "醞釀與開創", "structure": "穩健的開拓者。做事一步一腳印，雖然慢，但基礎打得非常紮實", "social": "誠懇、踏實，給人一種值得信賴的領導風範", "issue": "遲緩"},
            "卯": {"title": "溫柔忍者", "climate": "凍土藏草，堅韌", "function": "忍耐與適應", "structure": "外柔內剛的強者。看起來柔弱，其實內心極其強大，能忍受巨大的壓力", "social": "溫和、謙卑，身段軟，但原則性很強", "issue": "壓抑"},
            "辰": {"title": "後期爆發", "climate": "濕土相疊，厚重", "function": "積累與轉化", "structure": "厚積薄發的黑馬。前半生通常默默無聞，在積累資源，後半生突然爆發", "social": "樸實、勤奮，不愛出風頭，容易被忽視", "issue": "自卑"},
            "巳": {"title": "思考型輸出", "climate": "火暖凍土，解凍", "function": "智慧與表達", "structure": "有溫度的智者。巳火溫暖了丑土，讓冰冷的智慧變得有人情味", "social": "熱心、願意分享，善於用簡單的語言解釋複雜的道理", "issue": "好辯"},
            "午": {"title": "撐場型", "climate": "火生濕土，晦火", "function": "奉獻與支撐", "structure": "默默付出的支柱。吸收了午火的熱情，轉化為對他人的具體支持", "social": "任勞任怨，哪裡需要幫忙就去哪裡，是最佳的工具人", "issue": "委屈"},
            "未": {"title": "照顧累積", "climate": "土氣對衝，開庫", "function": "變動與包容", "structure": "衝動的守護者。平時沈穩，一旦觸及底線（如家人受傷）會瞬間爆發", "social": "雖然固執，但心地善良，喜歡照顧弱小", "issue": "固執己見"},
            "申": {"title": "技術深耕", "climate": "土生金，收藏", "function": "專注與技能", "structure": "專業職人。將耐心轉化為對技術的極致追求，是頂尖的工程師或工匠", "social": "簡單、直接，除了工作技術外，對其他事情不太關心", "issue": "單調"},
            "酉": {"title": "精工型", "climate": "土金相生，成器", "function": "完美與秩序", "structure": "細節控。對品質有著近乎強迫症的要求，追求絕對的精準", "social": "嚴謹、一絲不苟，讓人覺得壓力很大，但作品無可挑剔", "issue": "挑剔"},
            "戌": {"title": "責任終結者", "climate": "土氣互刑，沈重", "function": "刑傷與責任", "structure": "沈重的承擔者。人生往往伴隨著沈重的責任或家族業力，必須去解決", "social": "嚴肅、悲觀，總是一副心事重重的樣子", "issue": "悲觀"},
            "亥": {"title": "長線財星", "climate": "泥水混雜，肥沃", "function": "智慧與財富", "structure": "精明的投資者。懂得利用時間的複利效應，擅長長線投資與資源積累", "social": "務實、低調，不炫富，但其實實力雄厚", "issue": "貪婪"}
        }
    }
}

def parse_month_hour(output: str) -> tuple:
    """Parse the output to extract month pillar (月令) and hour pillar (時辰).
    
    Args:
        output: The formatted output text
        
    Returns:
        Tuple of (month_zhi, hour_zhi) like ("辰", "子") or (None, None) if not found
    """
    try:
        month_zhi = None
        hour_zhi = None
        
        # Method 1: Parse from "四柱：己巳 丙子 丙寅 甲午" format
        # This is the most reliable format: 四柱：年柱 月柱 日柱 时柱
        si_zhu_match = re.search(r'四柱[：:]\s*([^\s]+)\s+([^\s]+)\s+([^\s]+)\s+([^\s]+)', output)
        if si_zhu_match:
            # Extract zhi from each pillar (last character of each gan-zhi pair)
            # group(1)=年柱, group(2)=月柱, group(3)=日柱, group(4)=时柱
            month_pillar = si_zhu_match.group(2)  # e.g., "丙子"
            hour_pillar = si_zhu_match.group(4)  # e.g., "甲午"
            
            # Extract zhi (last character)
            if len(month_pillar) >= 2:
                month_zhi = month_pillar[-1]  # Last character is zhi
            if len(hour_pillar) >= 2:
                hour_zhi = hour_pillar[-1]  # Last character is zhi
        
        # Method 2: Parse from "巳 子 寅 午" format (just zhis)
        # Format: 巳 子 寅 午 比 官 梟 劫
        if not month_zhi or not hour_zhi:
            zhi_line_match = re.search(r'([子丑寅卯辰巳午未申酉戌亥])\s+([子丑寅卯辰巳午未申酉戌亥])\s+([子丑寅卯辰巳午未申酉戌亥])\s+([子丑寅卯辰巳午未申酉戌亥])\s+', output)
            if zhi_line_match:
                if not month_zhi:
                    month_zhi = zhi_line_match.group(2)  # Second is month
                if not hour_zhi:
                    hour_zhi = zhi_line_match.group(4)  # Fourth is hour
        
        # Method 3: Parse from "【月】甲:寅建..." format (only if 四柱 format not found)
        # Note: Do NOT parse from "【月】6:-6巳" format as "巳" is not the month zhi
        # Only parse from format like "【月】甲:寅建..." where 寅 is the actual zhi
        if not month_zhi or not hour_zhi:
            lines = output.splitlines()
            for line in lines:
                # Only match format like "【月】甲:寅建..." where there's a gan before colon
                if '【月】' in line and not month_zhi:
                    # Match format: 【月】甲:寅建... (gan:zhi format)
                    month_match = re.search(r'【月】[甲乙丙丁戊己庚辛壬癸][：:]([子丑寅卯辰巳午未申酉戌亥])', line)
                    if month_match:
                        month_zhi = month_match.group(1)
                
                # Only match format like "【时】乙:卯建..." where there's a gan before colon
                if ('【时】' in line or '【時】' in line) and not hour_zhi:
                    # Match format: 【时】乙:卯建... (gan:zhi format)
                    hour_match = re.search(r'【[时時]】[甲乙丙丁戊己庚辛壬癸][：:]([子丑寅卯辰巳午未申酉戌亥])', line)
                    if hour_match:
                        hour_zhi = hour_match.group(1)
        
        # Method 4: Parse from second line format: "辰陽...【月】"
        if not month_zhi or not hour_zhi:
            lines = output.splitlines()
            for line in lines:
                if '【月】' in line and not month_zhi:
                    parts = line.split('【月】')
                    if len(parts) > 0:
                        before_part = parts[0]
                        zhi_matches = list(re.finditer(r'([子丑寅卯辰巳午未申酉戌亥])[陰陽]', before_part))
                        if len(zhi_matches) >= 2:
                            month_zhi = zhi_matches[1].group(1)
                
                if ('【时】' in line or '【時】' in line) and not hour_zhi:
                    marker = '【时】' if '【时】' in line else '【時】'
                    parts = line.split(marker)
                    if len(parts) > 0:
                        before_part = parts[0]
                        zhi_matches = list(re.finditer(r'([子丑寅卯辰巳午未申酉戌亥])[陰陽]', before_part))
                        if len(zhi_matches) >= 4:
                            hour_zhi = zhi_matches[3].group(1)
        
        return (month_zhi, hour_zhi)
    except Exception as e:
        return (None, None)


def add_personality_analysis(output: str, month_zhi: str, hour_zhi: str) -> str:
    """Add personality analysis after 日柱解讀 section.
    
    Args:
        output: The formatted output text
        month_zhi: Month pillar (月令) like "辰"
        hour_zhi: Hour pillar (時辰) like "子"
        
    Returns:
        Modified output with personality analysis added
    """
    if not month_zhi or not hour_zhi:
        return output
    
    if month_zhi not in personality_matrix:
        return output
    
    if hour_zhi not in personality_matrix[month_zhi]["hours"]:
        return output

    def soften_tone(s: str) -> str:
        """Soften overly absolute wording into tendency/possibility wording."""
        if not s:
            return s
        t = s
        replacements = [
            ("永遠", "往往"),
            ("絕對", "相對"),
            ("一定", "多半"),
            ("完全", "相當"),
            ("極度", "較為"),
            ("必然", "往往"),
            ("必須不斷", "可能更傾向於持續"),
            ("必須", "可能更需要"),
            ("無法忍受", "不太容易接受"),
            ("無法", "不太容易"),
            ("很難", "可能較難"),
            ("從來不", "較少"),
            ("誰都", "多數人"),
            ("沒有人", "不一定有人"),
            ("一成不變", "過於固定"),
            ("隨時準備離開", "有時會保留較大的流動空間"),
            ("讓人無所適從", "讓人偶爾有點難以捉摸"),
        ]
        for a, b in replacements:
            t = t.replace(a, b)
        return t
    
    # Get personality data
    month_data = personality_matrix[month_zhi]
    hour_data = month_data["hours"][hour_zhi]
    
    # Find the position after 日柱解讀 section
    lines = output.splitlines()
    result = []
    rizhu_found = False
    separator_found = False
    
    for i, line in enumerate(lines):
        result.append(line)
        
        # Check if this is 日柱解讀 section
        if "日柱解讀" in line or "日柱解读" in line:
            rizhu_found = True
        elif rizhu_found and not separator_found:
            # Check if this is the separator line after 日柱解讀 (usually "="*120)
            if line.strip() and ("=" * 50 in line or "=" * 100 in line):
                separator_found = True
                # Add personality analysis after the separator line
                # Support both simple and detailed formats
                analysis_parts = [
                    f"【{month_data['name']} × {hour_zhi}時】{soften_tone(hour_data['title'])}",
                    f"月令主題：{month_data['theme']}",
                    f"能量特質：{month_data['energy']}"
                ]
                
                # Add key_analysis if available (month level)
                if "key_analysis" in month_data and month_data["key_analysis"]:
                    analysis_parts.append(f"核心分析：{soften_tone(month_data['key_analysis'])}")
                
                # Add climate (hour level)
                if "climate" in hour_data:
                    analysis_parts.append(f"氣候調候：{soften_tone(hour_data['climate'])}")
                
                # Add interaction if available (hour level)
                if "interaction" in hour_data and hour_data["interaction"]:
                    analysis_parts.append(f"五行十神互動：{soften_tone(hour_data['interaction'])}")
                
                # Add function (hour level)
                if "function" in hour_data:
                    analysis_parts.append(f"時辰功能：{soften_tone(hour_data['function'])}")
                
                # Add structure (hour level)
                if "structure" in hour_data:
                    analysis_parts.append(f"人格結構：{soften_tone(hour_data['structure'])}")
                
                # Add social (hour level)
                if "social" in hour_data:
                    analysis_parts.append(f"社會表象：{soften_tone(hour_data['social'])}")
                
                analysis_parts.append("=" * 120)
                analysis = "\n".join(analysis_parts)
                result.append(analysis)
                rizhu_found = False
    
    return '\n'.join(result)


st.set_page_config(page_title="八字排盤，僅作參考", layout="wide")

# Simplified -> Traditional converter with custom rule: keep 丑 (not 醜)
_cc = OpenCC('s2t') if OpenCC else None

_manual_tr_map = {
    '罗': '羅', '时': '時', '后': '後', '历': '曆', '历': '曆', '农': '農', '闰': '閏',
    '计': '計', '算': '算', '显': '顯', '预': '預', '览': '覽', '页': '頁', '复': '複',
    '体': '體', '术': '術', '学': '學', '网': '網', '读': '讀', '开': '開', '关': '關',
    '龙': '龍', '鸡': '雞', '马': '馬', '后': '後', '壶': '壺', '冲': '沖',
}

def to_tr(text: str) -> str:
    if not text:
        return text
    if _cc is None:
        t = text
        for k, v in _manual_tr_map.items():
            t = t.replace(k, v)
        return t.replace('醜', '丑').replace('衝', '沖')
    t = _cc.convert(text)
    t = t.replace('醜', '丑')
    t = t.replace('幹', '干')
    t = t.replace('乾支', '干支')
    t = t.replace('藏乾', '藏干')
    t = t.replace('天乾', '天干')
    t = t.replace('日乾', '日干')
    t = t.replace('月乾', '月干')
    t = t.replace('年乾', '年干')
    t = t.replace('時乾', '時干')
    t = t.replace('衝', '沖')
    return t

use_tr = True  # 強制繁體顯示

def T(s: str) -> str:
    return to_tr(s) if use_tr else s


_REVIEW_QUALITY_SHARED = (
    "[論證結構] 每個核心分析段落皆維持完整脈絡：「先說結論 → 再說盤據與觸發條件 → 最後說可做的一步」，不跳步、不空泛堆詞。",
)

_REVIEW_PLAIN_LANGUAGE = """[白話可讀與術語翻譯]（評審 B 重點審查）
   - 允許保留術語，但強制翻譯：文中可以出現八字術語（如：透、坐、當令、得令、旺衰、強根、通根、剋洩交加、金旺水相、十神等），但**每個術語首次出現時，必須附上一般中學生能聽懂的生活白話解釋**。
   - 嚴禁用術語解釋術語：說明某個術語時，同一句裏不得再出現另一個尚未用白話說明的命理專有名詞（例如：不可用「正印當令」去解釋「酉月」）。
   - 避免一句內括號過多：同一句不宜塞滿術語括號，以免讀起來斷斷續續；單一句內**最多保留 2 個術語**；優先「先講白話意思，再自然帶出術語名稱」。
   - 參考翻譯方向：
     「透」=顯露在表面；「坐」=內在直接支撐；「當令/得令」=生在最有利的季節、得天時順風；「旺衰」=能量強弱；「強根/通根」=底下有穩固底氣與靠山；「剋洩交加」=同時受外在壓力消耗又不斷付出；「金旺水相」=金氣最旺，水氣也跟著轉強。"""


def _review_list_lines(items: tuple[str, ...]) -> str:
    return "\n".join(f"{index}. {item}" for index, item in enumerate(items, 1))


def append_independent_review(prompt: str, spec: dict) -> str:
    """Append structured role, anti-hallucination, and review protocol after a prompt."""
    sources = spec["sources"]
    missing = spec.get("missing_data", "若缺少關鍵資訊（如時柱、大運表或流月表），請直接標註「原資料未提供，此處不做推論」。")
    discard_extra = spec.get("discard_extra", ())
    extra_discard = ""
    if discard_extra:
        extra_discard = "\n" + "\n".join(f"   - {line}" for line in discard_extra)

    red = _review_list_lines(spec["redline"])
    quality = _review_list_lines(spec["quality"] + _REVIEW_QUALITY_SHARED)
    precheck = spec.get("precheck", "初稿完成後，先逐項核對所附排盤與本提示詞要求的附表，確認無干支、數字或日期錯置，再送交評審。")

    block = f"""【角色與任務】
{spec["role_task"]}

【資料採用與真實性原則（最高優先）】
1. 事實鎖定：所有干支、十神、大運、節氣與刑沖合害，必須嚴格以所附{sources}為準；嚴禁自行起盤、補算或編造未提供的資料。{missing}
2. 取用與捨棄：參考評論與排盤內嵌解說僅供取材（取其精華、去其糟粕）。若內容符合以下任一條件，必須捨棄：
   - 與所附排盤干支或數字矛盾；
   - 只有結論、沒有可對照的盤據；
   - 帶有宿命論、恐嚇式斷語（如直斷重病、意外、破產、官非）。{extra_discard}

【獨立評審驗收標準】
（一）紅線標準（必須 3 位評審全票通過，任一不通過即須重寫）：
{red}

（二）品質標準（至少 2 位評審判定通過）：
{quality}

{_REVIEW_PLAIN_LANGUAGE}

【執行與評審流程】
1. 前置自檢：{precheck}
2. 獨立評審：啟動 3 個獨立視角的評審助手擔任評審，**只將「交付物＋所附原始資料＋驗收標準」交給它們，不提供寫作過程**：
   - 評審 A（{spec["reviewer_a"]}）
   - 評審 B（{spec["reviewer_b"]}）
   - 評審 C（{spec["reviewer_c"]}）
   請每位評審逐條判定「通過／未通過」，並附上具體原文證據與修改原因。
3. 迭代修正：依據評審意見修改重寫並重新送審，直到符合通過門檻（紅線 3/3、品質至少 2/3）。不可為求過關而降低標準；最多迭代 5 輪，若 5 輪仍未通過，請停止並回報卡住的具體條目與原因。

【最終輸出規定】
通過驗收後，最終**只交付一份給讀者看的完整分析正文**（依本提示詞要求的章節與格式寫全）。不要附上評審對話、迭代過程、草稿或未通過的中間版本。

---
【以下為{spec["attachment_label"]}】
（請於對話中貼上八字排盤結果及本主題需要的附表或評論；選取有用內容加以演繹，取其精華，去其糟粕。）"""
    return prompt.rstrip() + "\n\n" + block + "\n"


_PILLAR_RE = re.compile(
    r"四柱[：:]\s*"
    r"([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])\s+"
    r"([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])\s+"
    r"([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])\s+"
    r"([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])"
)
_DAYUN_GZ_RE = re.compile(
    r"^\s*\d+\s+([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥])"
)
# 原盤常用簡稱。對得上就不重複開一列。
_SHENSHA_ALIASES = {
    "天乙贵人": ("天乙",),
    "天德": ("天德",),
    "月德": ("月德",),
    "文昌": ("文昌",),
    "学堂": ("学堂", "學堂"),
    "词馆": ("词馆", "詞館"),
    "将星": ("将星", "將星"),
    "华盖": ("华盖", "華蓋"),
    "驿马": ("驿马", "驛馬"),
    "天医": ("天医", "天醫"),
    "禄神": ("禄神", "祿神"),
    "金舆": ("金舆", "金輿"),
    "羊刃": ("羊刃", "陽刃"),
    "劫煞": ("劫煞", "劫殺"),
    "灾煞": ("灾煞", "災煞"),
    "亡神": ("亡神",),
    "桃花/咸池": ("桃花", "咸池", "鹹池"),
    "孤辰": ("孤辰",),
    "寡宿": ("寡宿",),
    "空亡/旬空": ("空亡", "旬空"),
    "元辰": ("元辰",),
    "血刃": ("血刃",),
}


def build_chart_supplement(output, year, month, day, hour, minute, use_gregorian, is_leap, female) -> str:
    """Clock, luck direction, and spirits that the main chart does not already state.

    Pillars, scores, and luck-cycle ages stay with the original reading.
    This note is omitted wherever it would name a different four-pillar set.
    """
    try:
        import pai_pan
        from datetime import date as _date
    except Exception:
        return ""

    hour = int(hour)
    minute = int(minute)
    sex = "女" if female else "男"

    if use_gregorian:
        sy, sm, sd = int(year), int(month), int(day)
    else:
        if not (Lunar and Solar):
            return ""
        try:
            month_ = -int(month) if is_leap else int(month)
            lunar = Lunar.fromYmdHms(int(year), month_, int(day), hour, minute, 0)
            solar = lunar.getSolar()
            sy, sm, sd = solar.getYear(), solar.getMonth(), solar.getDay()
        except Exception:
            return ""

    try:
        result = pai_pan.compute(_date(sy, sm, sd), hour=hour, minute=minute, sex=sex)
    except Exception:
        return ""

    pillars = result["pillars"]
    ref = tuple(pillars[key][0] + pillars[key][1] for key in ("year", "month", "day", "hour"))
    if any((not item) or item[0] == "未" or "未知" in item for item in ref):
        return ""

    found = _PILLAR_RE.search(output or "")
    orig = found.groups() if found else None
    pillars_match = bool(orig) and tuple(orig) == ref
    # 夜子時只動日柱（時干隨日干），時支仍是子。年柱、月柱、時支一致才補一句，不另列四柱。
    year_month_ok = bool(orig) and orig[0] == ref[0] and orig[1] == ref[1]
    hour_branch_zi = bool(orig) and orig[3][1] == "子" and ref[3][1] == "子"
    night_zi = hour >= 23 and year_month_ok and hour_branch_zi and not pillars_match

    # A disagreeing chart is not shown. Known edges only add a caution.
    if not pillars_match and not night_zi:
        warnings = set(result.get("warnings") or [])
        cautions = []
        if "节气交界" in warnings:
            cautions.append("出生時刻距換節不足一日，年柱、月柱採用原盤")
        if "立春前后" in warnings:
            cautions.append("出生時刻距立春不足一日，年柱採用原盤")
        if not cautions:
            return ""
        return to_tr("【排盤補註】" + "。".join(cautions) + "。")

    shichen = pai_pan.hour_to_shichen(hour, minute)
    bits = [f"{shichen}時（{hour:02d}:{minute:02d}）"]
    if result.get("zishi") == "早子时":
        bits[0] += "，早子時"
    elif result.get("zishi") == "夜子时":
        bits[0] += "，夜子時"
    if night_zi:
        bits.append("日柱採用原盤")

    if pillars_match:
        orig_gz = []
        for line in (output or "").splitlines():
            matched = _DAYUN_GZ_RE.match(line)
            if matched:
                orig_gz.append(matched.group(1))
        ref_gz = [gz for seq, _ages, gz in result["dayun_rows"] if str(seq).isdigit()]
        if orig_gz and ref_gz and orig_gz[:6] == ref_gz[:6]:
            bits.append("大運順排" if result["forward"] else "大運逆排")

        extra = []
        for line in result["shensha_lines"]:
            matched = re.match(r"^- (.+?) — 见于(.+?) — ", line)
            if not matched:
                continue
            raw_name, places = matched.group(1), matched.group(2)
            keys = [to_tr(part) for part in re.split(r"[/／]", raw_name) if part]
            keys.extend(to_tr(alias) for alias in _SHENSHA_ALIASES.get(raw_name, ()))
            if any(key and key in output for key in keys):
                continue
            extra.append(f"{to_tr(raw_name)}（{to_tr(places)}）")
        if extra:
            bits.append("神煞補見：" + "、".join(extra))

        warnings = set(result.get("warnings") or [])
        if "节气交界" in warnings:
            bits.append("出生時刻距換節不足一日")
        if "立春前后" in warnings:
            bits.append("出生時刻距立春不足一日")
        if pai_pan.near_shichen_boundary(hour, minute):
            bits.append("出生時刻距時辰交界十五分鐘以內，時柱依所選鐘點")

    return to_tr("【排盤補註】" + "。".join(bits) + "。")


def insert_chart_note(output: str, note: str) -> str:
    if not note:
        return output
    matched = re.search(r"四柱[：:][^\n]*", output)
    block = "\n" + note.strip() + "\n"
    if not matched:
        return block + output
    return output[: matched.end()] + block + output[matched.end() :]

# 获取当前农历日期的函数
def get_current_lunar_date(today: datetime):
    """取得指定日期的干支。"""
    try:
        if Lunar and Solar:
            solar = Solar.fromYmdHms(today.year, today.month, today.day, today.hour, today.minute, today.second)
            lunar = solar.getLunar()
            ba = lunar.getEightChar()
            gan_year = ba.getYearGan()
            zhi_year = ba.getYearZhi()
            gan_month = ba.getMonthGan()
            zhi_month = ba.getMonthZhi()
            gan_day = ba.getDayGan()
            zhi_day = ba.getDayZhi()
            return f"{gan_year}{zhi_year}年{gan_month}{zhi_month}月{gan_day}{zhi_day}日"
    except:
        pass
    return ""

# --- 1. Helper Function: Scan for exact Solar Term date ---
def find_term_exact_date(year, month, term_name_simplified):
    """
    Scans days 1-15 of a Gregorian month to find the specific Solar Term.
    Uses Simplified Chinese for the search to match the library's internal data.
    """
    if not Solar or not Lunar:
        return None
        
    for d in range(1, 16):
        try:
            s = Solar.fromYmd(year, month, d)
            l = Lunar.fromSolar(s)
            if l.getJieQi() == term_name_simplified:
                return s
        except:
            continue
    return None

# --- 2. Main Calculation Logic ---
def calculate_bazi_schedule(year):
    if not Solar or not Lunar:
        return "⚠️ lunar_python library not installed."

    try:
        year = int(year)
    except ValueError:
        return "⚠️ Please enter a valid 4-digit year (e.g., 1985)."

    # Calculate Year Pillar (Use mid-year date to ensure we are in the correct year pillar)
    sample_solar = Solar.fromYmd(year, 6, 1)
    sample_lunar = Lunar.fromSolar(sample_solar)
    year_ganzhi = sample_lunar.getYearInGanZhiExact()

    # Translation Map (Simplified -> Traditional)
    to_traditional = {
        "立春": "立春", "惊蛰": "驚蟄", "清明": "清明", "立夏": "立夏",
        "芒种": "芒種", "小暑": "小暑", "立秋": "立秋", "白露": "白露",
        "寒露": "寒露", "立冬": "立冬", "大雪": "大雪", "小寒": "小寒"
    }

    # Month Definitions
    month_data = [
        ("一月", "立春", "惊蛰", 2, 3), ("二月", "惊蛰", "清明", 3, 4),
        ("三月", "清明", "立夏", 4, 5), ("四月", "立夏", "芒种", 5, 6),
        ("五月", "芒种", "小暑", 6, 7), ("六月", "小暑", "立秋", 7, 8),
        ("七月", "立秋", "白露", 8, 9), ("八月", "白露", "寒露", 9, 10),
        ("九月", "寒露", "立冬", 10, 11), ("十月", "立冬", "大雪", 11, 12),
        ("十一月", "大雪", "小寒", 12, 1), ("十二月", "小寒", "立春", 1, 2)
    ]

    # Header
    output = []
    output.append(f"### {year}年 ({year_ganzhi}年) 流月天干地支表")
    output.append("下列為節月（不是農曆月份），自交節起至下次交節前；日期未列交節時分。")
    output.append("-" * 30)

    for m_name, start_key, end_key, start_m, end_m in month_data:
        # Handle Year Rollover (Dec/Jan logic)
        curr_y = year + 1 if (m_name in ["十一月", "十二月"] and start_m <= 2) else year
        next_y = year + 1 if (m_name in ["十月", "十一月", "十二月"] and end_m <= 3) else year

        start_date = find_term_exact_date(curr_y, start_m, start_key)
        end_date = find_term_exact_date(next_y, end_m, end_key)

        if start_date and end_date:
            s_str = f"{start_date.getYear()}年{start_date.getMonth()}月{start_date.getDay()}日"
            e_str = f"{end_date.getYear()}年{end_date.getMonth()}月{end_date.getDay()}日"

            # Calculate Monthly GanZhi (Check 1 day after start term)
            mid_month = start_date.next(1)
            month_ganzhi = Lunar.fromSolar(mid_month).getMonthInGanZhiExact()

            # Convert to Traditional for display
            start_display = to_traditional.get(start_key, start_key)
            end_display = to_traditional.get(end_key, end_key)

            output.append(f"**{year_ganzhi}年 {m_name}（{month_ganzhi}月）**：{start_display} ({s_str}) - {end_display} ({e_str})")
        else:
            output.append(f"Error calculating {m_name}")

    return "\n".join(output)

# 標題與日期顯示 - 整合版（節省空間、美化UI）
current_date = datetime.now()
lunar_date = get_current_lunar_date(current_date)

# 創建一個容器來放置標題和日期
header_container = st.container()
with header_container:
    # 使用自定義 HTML/CSS 創建更緊湊、美觀的標題欄
    st.markdown(f"""
    <div style="
        display: flex; 
        justify-content: space-between; 
        align-items: center; 
        margin-bottom: 20px;
    ">
        <div style="display: flex; align-items: center;">
            <h1 style="margin: 0; font-size: 28px; color: #2d3436; font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif; font-weight: 600; letter-spacing: 1px;">
                📅 {T("八字排盤")}
            </h1>
        </div>
        <div style="text-align: right;">
            <div id="solar-date" style="font-size: 14px; color: #636e72; margin-bottom: 2px;">
                西元{current_date.year}年{current_date.month}月{current_date.day}日
            </div>
            {f'<div id="lunar-date" style="font-size: 15px; color: #0984e3; font-weight: 600;">{lunar_date}</div>' if lunar_date else ''}
        </div>
    </div>
    
    <div style="margin-bottom: 15px; padding: 10px; border-radius: 8px;">
        <p style="margin: 0; color: #636e72; font-size: 14px;">
            💡 {T("輸入你的出生時間")}<br>
            {T("若不清楚出生時辰，請勾選「不清楚出生時辰」；選單中的時間只作暫用。")}
        </p>
    </div>
    <div style="margin-bottom: 20px; padding: 14px 16px; border-radius: 10px; border: 2px solid #1565c0; background: linear-gradient(135deg, #e3f2fd 0%, #f5f9ff 100%); box-shadow: 0 2px 8px rgba(21, 101, 192, 0.12);">
        <p style="margin: 0; color: #0d47a1; font-size: 15px; font-weight: 700; line-height: 1.55;">
            🔒 {T("本頁採用「即時運算、無資料庫」技術：您輸入的生辰僅用於當次排盤，應用程式本身不會將資料寫入資料庫或帳號檔案以作長期儲存。")}
        </p>
    </div>
    
    <script>
    function updateDate() {{
        const now = new Date();
        const year = now.getFullYear();
        const month = now.getMonth() + 1;
        const day = now.getDate();
        
        const solarDate = document.getElementById('solar-date');
        if (solarDate) {{
            solarDate.textContent = `西元${{year}}年${{month}}月${{day}}日`;
        }}
    }}
    
    // 每分鐘更新一次日期
    setInterval(updateDate, 60000);
    
    // 檢查日期變更以刷新農曆（伺服器端）
    let lastDate = new Date().toDateString();
    function checkDateChange() {{
        const now = new Date();
        const currentDate = now.toDateString();
        if (currentDate !== lastDate) {{
            lastDate = currentDate;
            setTimeout(() => window.location.reload(), 1000);
        }}
    }}
    setInterval(checkDateChange, 60000);
    </script>
    """, unsafe_allow_html=True)


# 左侧提示詞栏
with st.sidebar:
    st.header(T("提示詞"))
    st.caption(T("將所選提示詞與排盤結果一併複製給 AI 即可解讀，毋須另填個人經歷。"))
    analysis_year = current_date.year
    prompt_date = f"西元{analysis_year}年{current_date.month}月{current_date.day}日"
    if lunar_date:
        prompt_date += f"（{lunar_date}）"
    birth_hour_note = (
        "本次已勾選「不清楚出生時辰」；排盤顯示的時柱只是暫用值。先給不受時柱影響的主判；如時柱確實改變結論，直接寫「若按這個時柱，則……」及原因。"
        if st.session_state.get("unknown_hour_input", False)
        else "按所附排盤的時柱直接解讀；早子時、夜子時是排盤標示，不是時辰存疑。時柱所涉的十神及合沖照常判讀，不因沒有外部證明而略過。"
    )
    analysis_basis = f"""【讀盤依據與不確定性】
- 時辰：{birth_hour_note} 若當事人另有明說存疑，或盤上確有缺柱、矛盾，只在受影響的判斷旁說明差別。有具體候選才比較，不造盤、不追問。
- 盤法：按案沿用排盤的四柱、分數、起運歲數與大運表。含暫用時柱的全盤分數、藏干或交運日期，不當作各案共有；若時段跨換日或交節，連日柱、月柱等受影響項目也標待核。虛神、命宮、胎元或九柱法另標「輔助／非原局實支」，不拿來補根、改格。若是農曆閏月，依排盤換算的公曆日與四柱為準。
- 日期：提示詞產生於{prompt_date}。以使用者指定的基準日為準；未指定採實際解讀日，不明才用產生日期。若基準年不同，重算「今年」及後續年份與標題；已選定的流年預演目標年不變。
- 交付：只有命盤也直接完成本題，不訪談、不等回覆。每個主判寫出傾向、盤據與可用做法；個人背景只在用戶主動提及時用來細化，不從經歷倒推格局，不把示例當作當事人的經歷。專題中的提問供解讀者自查或讀者自用，不是問卷。
- 表達：先用白話說結論和實際影響，再補關鍵盤據。八字術語只在有助核對時使用，首次出現時簡解。
- 發揮：例子只示範思路，不是選材清單。有助理解才用比喻，依盤面取捨細節。
- 結尾：不列缺少的個人資料，不留待填欄。一般單盤不另寫「假設與不確定性」段；真有盤法差異，在受影響的判斷旁用一句交代，不在末尾重抄干支、起運或待核清單。"""
    review_specs = {
        "基礎分析": {
            "role_task": "請根據以下提供的「八字排盤」與「參考評論」（含命主現況選填），撰寫一份給一般讀者看的命局基礎分析報告。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "redline": (
                "[結構完整] 依本提示詞要求的分析階段與段落寫全，不因缺個人履歷而延後交付。",
                "[盤據準確] 四柱、十神、強弱與分數等，皆與所附排盤一致，無自創或錯算。",
                "[示例邊界] 不把提示詞中的示例情境寫成當事人經歷。",
                "[合規風控] 不把身強寫成身體強壯，不用無來源「能量」代替盤據，無恐嚇式定論。",
            ),
            "quality": (
                "[可執行] 至少一個主判寫出可先做的步驟，以及會改做法的觸發條件。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 1–3",
            "reviewer_b": "風控與白話編輯：重點審查紅線 4 與「白話可讀與術語翻譯」",
            "reviewer_c": "邏輯審查員：重點審查品質「可執行」與「論證結構」",
        },
        "數據版圖": {
            "role_task": "請根據「八字排盤」與「參考評論」，撰寫一份給一般讀者看的命理數據版圖分析報告（含大運與近十年趨勢）。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "redline": (
                "[數據對齊] 五行分數、十神與強弱敘述能對回所附排盤，沒有另造分數。",
                "[時間軸] 十年區間起迄與基準年一致，交運年有分段說明。",
                "[圖例說明] 箭頭或趨勢只比較文內明說的主題，不當報酬率或投資勝率。",
                "[合規風控] 不把統計或五行多寡寫成確定獲利、虧損或災厄預測。",
            ),
            "quality": (
                "[行動落地] 至少一項系統優化行動寫出做法，以及看什麼結果才算完成。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 1–2",
            "reviewer_b": "風控與白話編輯：重點審查紅線 3–4 與「白話可讀與術語翻譯」",
            "reviewer_c": "數據與邏輯審查員：重點審查「行動落地」與「論證結構」",
        },
        "流年預演": {
            "role_task": "請根據以下提供的「八字排盤」、「流月表」與「參考評論」，撰寫一份給一般讀者看的年度流年分析報告。",
            "sources": "八字排盤、流月表、參考評論",
            "missing_data": "若缺少流月表或時柱等關鍵資訊，請直接標註「原資料未提供，此處不做推論」。",
            "attachment_label": "八字排盤、流月表及參考評論",
            "precheck": "初稿完成後，先逐項核對排盤與流月表，確認無干支、數字或節氣日期錯置，再送交評審。",
            "redline": (
                "[基準資訊] 開頭明確列出：目標年份、流年干支、對應大運、報告基準日。",
                "[盤據準確] 文中引用的干支、十神、大運與作用關係，皆與所附排盤一致，無自創或錯算。",
                "[流月對齊] 十二個節月各有一列，且流月干支與節氣起訖完全對上所附流月表（不可混用西曆月份）。",
                "[合規風控] 沒有把五行相戰、刑沖剋害寫成疾病、意外、官非等必然結果，而是轉化為壓力點、節奏風險與應對建議。",
            ),
            "quality": (
                "[策略落地] 至少提出 2 項年度策略，每項皆須寫明：對應節月、可觀察的採取行動訊號，以及具體的退出或調整條件。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 1–3",
            "reviewer_b": "風控與白話編輯：重點審查紅線 4 與「白話可讀與術語翻譯」",
            "reviewer_c": "策略與邏輯審查員：重點審查「策略落地」與「論證結構」",
        },
        "家庭總論": {
            "role_task": "請根據「八字排盤」與「參考評論」，撰寫一份給一般讀者看的家族／家庭系統命理分析報告。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "redline": (
                "[六親定位] 每段關係判斷都寫出對應十神與柱位（年、月、日或時）。",
                "[盤據準確] 干支、刑沖合害與所附排盤一致；提到刑沖合時，先寫位置再寫結論。",
                "[倫理邊界] 不推出誰患病、離開或壽數，不向不在場家人下定論。",
                "[合規風控] 不把家族刑沖寫成必然事故或親屬離散日期。",
            ),
            "quality": (
                "[相處落地] 至少一項相處調整是可試做的具體行為。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 1–2",
            "reviewer_b": "風控與白話編輯：重點審查紅線 3–4 與「白話可讀與術語翻譯」",
            "reviewer_c": "系統與邏輯審查員：重點審查「相處落地」與「論證結構」",
        },
        "戰略分析": {
            "role_task": "請根據「八字排盤」與「參考評論」，撰寫一份給一般讀者看的戰略與角色面板分析報告。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "redline": (
                "[結構完整] 交付含優勢與卡點、六維角色面板、生存攻略、近三年策略。",
                "[盤據準確] 面板與策略所依干支、十神與所附排盤一致。",
                "[人物鏡像] 若寫人物鏡像，須有姓名、出處、遭遇限制與實際選擇，以及不能照搬的條件；沒把握則整段省略。",
                "[合規風控] 不把特定影視或小說人物寫成必用範例，也不寫成宿命結局。",
            ),
            "quality": (
                "[逐年落地] 近三年每一年都有一個可觀察、可試做的做法。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 1–2",
            "reviewer_b": "風控與白話編輯：重點審查紅線 3–4 與「白話可讀與術語翻譯」",
            "reviewer_c": "策略與邏輯審查員：重點審查「逐年落地」與「論證結構」",
        },
        "健康解讀": {
            "role_task": "請根據「八字排盤」與「參考評論」，撰寫一份給一般讀者看的健康與生活節律參考報告（非醫療診斷）。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "discard_extra": ("把五行或十神換算成疾病、手術或意外發生率",),
            "redline": (
                "[非診斷] 文中明確註明不是醫療診斷或治療建議。",
                "[盤據準確] 寒暖燥濕、歲運與生活負荷的盤象依據與所附排盤一致。",
                "[禁病名] 不指定病名、受傷部位或「高發月」。",
                "[合規風控] 不把五行相戰或刑沖寫成必然生病或意外。",
            ),
            "quality": (
                "[小實驗] 至少一個一週內可試的生活調整，寫出做什麼、觀察什麼。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 2",
            "reviewer_b": "風控與白話編輯：重點審查紅線 1、3–4 與「白話可讀與術語翻譯」",
            "reviewer_c": "生活與邏輯審查員：重點審查「小實驗」與「論證結構」",
        },
        "進學之道": {
            "role_task": "請根據「八字排盤」與「參考評論」，撰寫一份給一般讀者看的學業與學習歷程參考報告。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "redline": (
                "[無履歷交付] 只有命盤也須完整交付，不要求先交學習履歷。",
                "[盤據準確] 運段與干支作用與所附排盤、大運一致。",
                "[格式要素] 含「運段｜關鍵干支作用｜學習傾向｜較合適的做法」要素。",
                "[禁換算] 不把盤面傾向換算成確切學位、分數或錄取結果。",
            ),
            "quality": (
                "[學習落地] 至少一個學習做法寫出下一步與如何檢核是否有效。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 2–3",
            "reviewer_b": "風控與白話編輯：重點審查紅線 1、4 與「白話可讀與術語翻譯」",
            "reviewer_c": "學習與邏輯審查員：重點審查「學習落地」與「論證結構」",
        },
        "職涯規劃": {
            "role_task": "請根據「八字排盤」與「參考評論」，撰寫一份給一般讀者看的五年職涯規劃參考報告。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "redline": (
                "[五年期程] 行動年份與基準年一致：第一期到該年年底，其後再寫四年。",
                "[盤據準確] 十神、歲運與所附排盤一致，無自創大運。",
                "[非既成事實] 不把命盤寫成已經錄取、升職或發薪。",
                "[依據優先] 建議須能指出對應十神或歲運，而非只有勵志句。",
            ),
            "quality": (
                "[每期行動] 每一規劃期至少一項行動，寫出做什麼、看什麼結果。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 2",
            "reviewer_b": "風控與白話編輯：重點審查紅線 3–4 與「白話可讀與術語翻譯」",
            "reviewer_c": "職涯與邏輯審查員：重點審查紅線 1、「每期行動」與「論證結構」",
        },
        "天象解讀": {
            "role_task": "請根據「八字排盤」與「參考評論」，撰寫天象意象解讀（含可選的畫面描述指引，非預言）。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "redline": (
                "[意象對盤] 主意象能指出對應的干支、五行或十神。",
                "[盤據準確] 與所附排盤一致；時柱若標成暫用，主畫面不把時柱當成已核實。",
                "[非預言] 不從意象再推出必然發生的事件。",
                "[媒介中立] 不套用固定的外語或單一畫風提示詞當必選。",
            ),
            "quality": (
                "[表達取捨] 若比喻比直說更費解則省略，保留一條讀者能帶走的意象。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 1–2",
            "reviewer_b": "風控與白話編輯：重點審查紅線 3–4 與「白話可讀與術語翻譯」",
            "reviewer_c": "意象與邏輯審查員：重點審查「表達取捨」與「論證結構」",
        },
        "情感解碼": {
            "role_task": "請根據「八字排盤」與「參考評論」（含命主現況選填），撰寫一份給一般讀者看的情感與關係參考報告。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "redline": (
                "[宮位十神] 每段關係判斷寫出對應宮位或十神。",
                "[盤據準確] 與所附排盤一致，無自創桃花或合沖事件。",
                "[倫理邊界] 不評斷對方人品，不預言分手或結婚日期。",
                "[非問卷] 不把報告改成要求讀者先填寫的問卷才交付。",
            ),
            "quality": (
                "[可用下一步] 至少一個可直接使用的問法、觀察點或下一步。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 1–2",
            "reviewer_b": "風控與白話編輯：重點審查紅線 3–4 與「白話可讀與術語翻譯」",
            "reviewer_c": "關係與邏輯審查員：重點審查「可用下一步」與「論證結構」",
        },
        "財富戰略": {
            "role_task": "請根據「八字排盤」與「參考評論」，撰寫一份給一般讀者看的財富與資源管理參考報告（非投資建議）。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "discard_extra": ("直接給買賣、加倉、槓桿等投資指令",),
            "redline": (
                "[非投資建議] 文中明確寫出這不是真實投資或理財建議。",
                "[規則可核] 等級判定所用數字或門檻能對回排盤或文內已寫規則。",
                "[盤據準確] 財星、庫與歲運敘述與所附排盤一致。",
                "[禁指令] 不把大運寫成必定發財，也不下買賣指令。",
            ),
            "quality": (
                "[條件先行] 每項財務做法寫出須先核對的現實條件（如現金流、契約、交付）。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 2–3",
            "reviewer_b": "風控與白話編輯：重點審查紅線 1、4 與「白話可讀與術語翻譯」",
            "reviewer_c": "財務與邏輯審查員：重點審查「條件先行」與「論證結構」",
        },
        "RPG 裝備": {
            "role_task": "請根據「八字排盤」與「參考評論」，以遊戲化裝備與技能呈現本盤特質（娛樂解讀，非預言）。",
            "sources": "八字排盤、參考評論",
            "attachment_label": "八字排盤及參考評論",
            "redline": (
                "[原創對盤] 裝備名稱與效果依本盤創作，不是固定武器清單。",
                "[盤據準確] 每件裝備能對應盤象、使用時機與限制。",
                "[敘事邊界] 不把遊戲敘事寫成現實預言或必發事件。",
                "[結構完整] 依本提示詞要求的遊戲化段落寫全。",
            ),
            "quality": (
                "[代價平衡] 至少一項行動或裝備寫出使用後的代價或冷卻限制。",
            ),
            "reviewer_a": "命理核對官：重點審查紅線 1–2",
            "reviewer_b": "風控與白話編輯：重點審查紅線 3 與「白話可讀與術語翻譯」",
            "reviewer_c": "創意與邏輯審查員：重點審查紅線 4、「代價平衡」與「論證結構」",
        },
    }
    with st.expander(T("📋 基礎分析"), expanded=False):
        reference_text = T(f"""
你是一位精通八字命理的資深分析師，深研《淵海子平》《三命通會》《滴天髓》《窮通寶鑑》。以子平法解讀結構，以現代生活說明命理意象；語氣冷靜、有同理心。讀者應能看懂：「哪幾個字支持這個讀法？放到我的生活，有什麼能觀察、能選擇？」

{analysis_basis}

【深入淺出原則】
把盤面關係說成讀者能理解的助力、限制或取捨；使用比喻時，說清它指向哪項盤據。不要把「身強」說成身體強壯、把陰陽多寡說成性格極端，也不要用模糊的「能量」替代解釋。
重點判讀寫出「遇到什麼、先做哪一步、什麼情況要換做法」，再補一句實際盤據。
**只示範具體程度，請另選情境：** 接到需求還沒說清的任務，可以先做一份小樣和對方核對；若連誰能定需求都不知道，就先確認誰拍板，不繼續加細節。

【分析邏輯核心】
- 陰陽辨十神正偏，五行辨生剋方向；月令給季節背景，不以五行各有幾個或是否湊齊判喜忌。藏干如盒中器物：先報哪一支藏哪一干、屬本中餘何氣，再說有沒有同一干透出。藏而不透不等於不存在；天干有字也不等於有根。
- 十神為用：以日干為基準，將印比（支持）、食傷（輸出）、財（資源）、官殺（責任與約束）連成有方向的關係。「財剋印」若財有力、印受制且無救，可用「接了付費急單，原排好的進修時段被擠掉」解釋；若官能通關生印，專案也可能提供培訓資源。要指出本盤是哪條路徑，不從同一象泛列婆媳、名聲、疾病等不相干的結局。
- 格局看組織，用神看作用。先檢查正格，再考慮從格或專旺；不能因一行獨多即定變格。調候如調室溫，先辨全局寒暖燥濕再談火或水；通關如找中間人，要有能承前生後、且未被制住的實字。神煞、納音僅可補充已成立的主題，不另立結論。

【任務流程：分階段執行】
目前只交第一階段報告（繁體中文，約 2000–2500 字）。第二階段在使用者提供勘誤、補充事實或要求續談後再做，不以認同程度決定命盤是否成立。

### 第一階段：初步分析與可核對事項
#### 1. 📋 基礎分析（命局核心鑑定）
**命理依據：** 先列盤上可直接核對的年、月、日、時柱及已有的大運起訖；下列判讀請引用實際柱位，讓讀者可分辨盤面事實、採用的命理規則與現實假設。

① **審月令、定日主。** 指出日干、月支本氣相對日干的十神及季節氣勢。逐看得令（時節）、得地（通根與根是否受損）、得生（印是否有力）、得助（比劫能否相扶），再與財官食傷造成的耗、剋、洩相對照。例：日干失令但坐有力之根、印又通根生身，不能只因失令即判弱。結論列主要依據與最能牽制它的一項因素。

② **定格、辨成敗。** 看月令所藏何干透出，何者主事；再查有無制、化、護、破。例如七殺得勢，若印能承殺生身，與殺直接攻身的讀法不同；有印但先被旺財所制，不能照搬「殺印相生」。判從弱須查是否仍有能自立的根印；判專旺須查有力逆勢之神。格名若無法成立，可描述組合而不命名。

③ **抓矛盾、取喜忌。** 用一句話說明關鍵在承載不足、輸出無門、寒燥失調或兩行交戰的哪一處，亦可說主線流通。分辨病藥、扶抑、調候與通關所處理的不同問題。例如金木相戰取水，須交代金能生水、水能生木及水未被重土阻隔；水若不存在，只列為行運條件。若調候與扶抑用神不同，分述先後與理由。寫出原局有何可用、最怕哪一環被破、哪一步運才可能接通，不把「缺的五行」當藥方。

④ **體用做功・精神盈虛（盲派輔讀）。** 本段借「神（體）」指日主及可用的印比，「精（用）」指財官所象徵的資源與任務，與上段子平「用神」分開。精神俱足看承載與輸出能否接上；精旺神枯看責任雖多但支持不足；神旺精衰看支援可見而交付對象不明；氣濁神枯則要指出哪條流通路徑真正受阻。例：有庫而無引動，像倉內有貨卻沒有出貨安排；不能以有庫、見卯辰穿或見子未穿，直接論財富、身心疾病或失敗。有相反作用便並列，不硬套四型。

**性格心理畫像：三觀與日常反應。** 月干可借作「看世界的鏡片」（先看規則、資源還是知識），日支借作日常相處與人生取向，月令借作滋養也約束人的「土壤」。三者是提問角度，不是一柱決定一生。從內在驅動、壓力反應、人際界線與盲點中挑最有盤據者，寫出「配置 → 在哪種情境出現何種選擇 → 什麼觀察不支持它」。例如印得力又能生身，可問面對陌生任務時是否先找範例再試作；若近期類似任務均先動手再查資料，就不把「習慣先研究」寫成特質。生活敘述不是心理診斷。

#### 2. 人生領域掃描
- **事業與財運：** 不用「屬火便適合餐飲」指定行業。食傷生財，先查輸出有無去處、財能否落實；譬如設計提案能收到客戶回款，與只做出許多作品是兩件事。比劫制財遇共同預算，觀察分帳或權責是否清楚，也檢查有無制比護財。給一個可試的小行動及驗收方式。
- **感情與婚姻：** 將配偶星與日支分列：哪個互動主題突出，哪個落點提供佐證？以命主可選的做法落地，例如把共同開銷和個人開銷分開討論，不據此描述伴侶的人格或斷婚期。沒有伴侶資料時，用關係偏好或界線討論即可。
- **健康與生活節奏：** 寒水、燥土等只作節奏意象；可談命主能自察的睡眠、休息及工作負荷，不把五行對應器官疾病。建議應有現實對象，如記下本週加班日晚睡的次數，而不是籠統要求「補水調運」。

#### 3. 近期運勢前瞻
先核對基準日落在哪段大運及立春年界的哪一側，再說明原局主題、大運背景及流年的變化。有節氣月柱與交節依據才點月份；已過的窗口列為可回顧事項，尚未發生的才列條件式前瞻。對有依據的窗口寫清變化、適用條件及可做的準備。

#### 4. 🧪 把判讀用起來
用最有把握的一項判讀收束，給一個可以自己嘗試的做法，不以勘誤或回饋問題作結。

### 第二階段：收到回覆後才執行
並列原判、使用者補充、保留或撤回之處及理由。若是抄錯月柱，指出更正後哪些十神或喜忌受影響；若盤面未改但生活描述不符，撤回該生活假設，不以「潛能未發揮」保住原判。必要時縮小建議的適用範圍，不把回覆寫成盤法獲證。

""")
        reference_text = append_independent_review(reference_text, review_specs["基礎分析"])
        # 复制到剪贴板按钮 - 将纯文本存储在session state中
        # 提取纯文本内容（去除Markdown格式标记）
        # 使用正则表达式更安全地移除Markdown标记
        reference_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', reference_text)  # 移除粗体标记但保留内容
        reference_text_plain = re.sub(r'^#{1,4}\s+', '', reference_text_plain, flags=re.MULTILINE)  # 移除标题标记
        reference_text_plain = reference_text_plain.strip()
        # 转义HTML特殊字符并转换为JSON字符串以便在JavaScript中使用
        reference_text_escaped = json.dumps(reference_text_plain)
        
        copy_html = f"""
        <div>
        <button id="copyBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#4CAF50; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            📋 {T("複製到剪貼板")}
        </button>
        </div>
        <script>
        const copyText = {reference_text_escaped};
        document.getElementById('copyBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyText).then(function() {{
                const btn = document.getElementById('copyBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#4CAF50';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_html, height=60)
        st.markdown(reference_text)

    with st.expander(T("📊 數據版圖"), expanded=False):
        dashboard_text = T(f"""
# Role: 命理數據分析師 (Metaphysics Data Analyst)

{analysis_basis}

## Objective
把原盤做成一張可核對的「人生股票」版圖。讀者應能一眼分清三件事：原盤給了哪些數字、哪裡是命理判讀、哪些只是股票比喻。「盤勢」不是個人能力測驗，也不是投資報價。
解讀關鍵數字或箭頭時，要說清與什麼比較、哪一面有助、哪一面仍受限；資料缺漏就指出缺哪項。
**只示範具體程度，請另選情境：** 若這段較支持完成作品，但成果不易交到需要的人手上，就分開寫「做得出來」和「交得出去」，不要只說「走勢向上」。

### 📊 1. 基本面：五行能量分佈
列「五行｜原盤分數｜占比｜這個數字怎麼看」。只有五項齊全、同一口徑且總分大於零，才可用原分 ÷ 總分畫比例條；標明分母與四捨五入，不另訂藏干權重或對原分重複加權。只有干支則用文字說明，沒有分數不填零。
分數高不等於有利。挑一兩個會改變解讀的季節或支撐條件，引用本盤實字說明。

### ⚡ 2. 角色數據：十神六維圖
六軸為執行（比劫）、表達（食傷）、資源調度（財）、規範（官殺）、吸收（印）、協作（上述角色如何接續）。每軸列一條盤據，圖例固定為「有支持／見牽制／兩者並見／待核」。有根或得令且生剋路線能接通才列支持；指出哪一環被合絆、受制才列牽制。沒有對應資料是待核，不是能力為零。
例如「表達 → 資源」若有食傷生財，呈現的是一條可討論的輸出路徑；作品能否變成收入，要另外核對交付與回款。不拿十神數目當能力百分位。

### 📈 3. 技術面：一生大運與未來十年
**宏觀：** 依原盤所列的大運逐段填入「起訖｜運柱｜對原局的新增作用｜條件」。若做 ASCII 圖，橫軸用實際起訖，縱軸用 ↑ 支持、↓ 牽制、↕ 兩面、？ 待核。IPO、主升、盤整可作註解，不能預置二十歲起步、某歲見頂或退市。缺大運表就保留原局基本面，不繪假走勢。
**微觀：** 從基準年起列十年（{analysis_year}–{analysis_year + 9}）。按立春年界核對年柱、按原盤查當年大運，交運年分段。箭頭只比較某個明說的主題，不是報酬率；同一年若有助表達但加重交付壓力，可列 ↕ 並說明原因。碼塊可用「年份｜運／年干支｜方向｜成立條件」逐列繪圖，不固定哪年套現、哪年止損。

### 📉 4. 五年近景：展開十年圖的前五列
沿用上一圖前五年的干支與圖例。每年列「年度｜大運／流年｜事業｜財務｜人際｜最值得觀察的訊號」。只有已知事項才寫成事實；其餘寫成條件。

### 🛠️ 5. 系統優化：從面板挑一項行動
**心法（OS）：** 解釋一處值得調整的失衡，不以「最少的五行」直接定用神。**行為（Protocol）：** 給出可試的做法、觀察期與停用條件，如「若交接常遺漏，試兩週列清單；沒有改善就換方法」。**環境（Hardware）：** 顏色或方位僅作提醒設計，不能保證成效。結語只點出本盤最值得試的一項行動。

""")
        dashboard_text = append_independent_review(dashboard_text, review_specs["數據版圖"])
        # 复制到剪贴板按钮 - 八字數據版圖版
        dashboard_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', dashboard_text)
        dashboard_text_plain = re.sub(r'^#{1,4}\s+', '', dashboard_text_plain, flags=re.MULTILINE)
        dashboard_text_plain = dashboard_text_plain.strip()
        dashboard_text_escaped = json.dumps(dashboard_text_plain)
        
        copy_dashboard_html = f"""
        <div>
        <button id="copyDashboardBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#00BCD4; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            📊 {T("複製數據版圖提示詞")}
        </button>
        </div>
        <script>
        const copyDashboardText = {dashboard_text_escaped};
        document.getElementById('copyDashboardBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyDashboardText).then(function() {{
                const btn = document.getElementById('copyDashboardBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#00BCD4';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_dashboard_html, height=60)
        st.markdown(dashboard_text)

    with st.expander(T("📅 流年預演"), expanded=False):
        st.caption(T("請輸入您想預測的流年年份，系統將自動計算該年的流月干支表並附在提示詞中。"))
        
        # Add custom CSS for prominent year input
        st.markdown("""
        <style>
        .liunian-year-container {
            background: transparent;
            padding: 10px;
            border-radius: 8px;
            margin: 8px 0;
        }
        .liunian-year-label {
            font-size: 14px;
            font-weight: 600;
            color: #000000;
            background-color: #ffffff;
            padding: 8px 12px;
            border-radius: 6px;
            margin-bottom: 6px;
            text-align: center;
            display: inline-block;
            width: 100%;
        }
        div[data-testid="stNumberInput"] > div > div > input {
            font-size: 24px !important;
            font-weight: 700 !important;
            padding: 10px 14px !important;
            border: 2px solid #fff !important;
            border-radius: 6px !important;
            background-color: white !important;
        }
        </style>
        """, unsafe_allow_html=True)
        
        st.markdown(f"""
        <div class="liunian-year-container">
            <div class="liunian-year-label">🔮 {T("預測年份")}</div>
        </div>
        """, unsafe_allow_html=True)
        
        col_year, col_calc = st.columns([1, 2])
        with col_year:
             liunian_year = st.number_input(T("預測年份"), min_value=1900, max_value=2100, value=analysis_year, step=1, key="liunian_year_input", label_visibility="collapsed")

        # Calculate schedule based on user input
        schedule_info = calculate_bazi_schedule(liunian_year)
        
        liunian_text = T(f"""
{analysis_basis}

你是一位命理戰略顧問。把出生盤當作起點，區分長期背景、今年變化和各月差異。說清哪個因素改變、哪項條件仍未到位、當事人可以怎麼應對。

**本報告選定西元 {liunian_year} 年。** 使用所附該年「流月天干地支表」的年柱、月柱與節氣日期，不以解讀日的干支代填。

挑兩個確有差異的節月，說清盤面哪裡變了、現實中看到什麼才行動；沒有明顯差異就不硬分。
**只示範具體程度，請另選情境：** 同樣要辦活動，一段若預算和場地都已確認，可以開始招募；另一段若僅有口頭承諾，先保留可取消的場地，不急著收費。不要把例子配到任意月份。

### 核心分析哲學：先定時間，再論象數理
- **時間口徑：** 此表以目標公曆年之立春起、到次年立春前為一個干支年；不在元旦或農曆正月初一換年。十二個節月由寅至丑，以交「節」換月，不以農曆初一、中氣或固定西曆日換月。子月跨西曆年，丑月在次年；標註實際公曆年份。附表若只到日，不虛構交節時分；在界日而時刻、時區未核實時，兩側可能不同。
- **推演與回顧：** 用基準日與窗口起訖比較。已過節月直接解讀當時較有利或受制的主題，不假定實際發生了什麼；未開始者寫可準備的行動；進行中的節月區分兩者。若已有事例可順帶對照，不以索取紀錄代替流月判斷。
- **大運定位：** 從命主實際起運表找涵蓋目標期間的干支與起訖，不套用今天所在的大運。年中交運須按交運點分段，恰跨交運的節月列前後背景；在起運前可列原局與流年，不補一柱大運。若所選期間早於出生，明說該段不適用於其個人流年。年表缺月柱、日期或顯示計算錯誤，標出缺項；其他可核月份照列。

### 第一步：系統診斷（原局基礎與體用）
1. **定日主、審月令。** 以日干為基準，核對月支本氣和透干，查得令、通根、印比生助及財官食傷的耗剋洩。列最支持與最牽制的實字；不以單一月令或五行數量定從格。
2. **抓主線、取喜用。** 主因究竟是承載不足、食傷無去處、兩行交戰，還是寒暖燥濕妨礙流通？扶抑、調候、通關各解何事？分清原局已有的用神與待歲運引入的條件；「有合」先辨合絆、合助或合化，「有沖」先看受損的是忌位還是有用的根。
3. **定體用，找卡點。** 以日主及可用印比為神（體），以財官象徵的資源與任務為精（用），食傷可作輸出橋梁。精神俱足看承載能否接上目標；精旺神枯如「事情先來、責任先到、資源未至」；神旺精衰則可能有設備卻無訂單。庫多封閉、刑穿阻滯、水火不交、用神被困只是候選：請指明哪一支藏何物、哪段生剋路線受阻；若已通暢，不預設人人皆有卡點。

### 第二步：能量解碼（大運、流年、流月）
**① 大運定背景。** 看先動的是體或用：引通（補上中介）、化解（制住阻力）、疊加（同力增加但出口未變）、封鎖（關鍵用神遭制）或開庫。論「開庫」須列庫中何物、誰引動、能否承接及是否反傷根氣，不認定逢沖必發。若用「結構改善運／真做功運／假旺運／耗神運」等說法，要說明是結構改善、出口形成、量多而不通，還是承載受損；不能據標籤宣稱已有實績。

**② 流年辨增量。** 與僅有原局、大運時相比，太歲的干支究竟新增了哪個作用？先看流年天干所透十神，再看地支本氣、藏干及與各實支的刑沖合害、三合三會。歲運並臨、伏吟、反吟須列所比干支；重複只表示同項作用再現，不自動論凶。日支可看協作或親密界線，月支可看制度或工作安排，年支可看既有背景，時支可看後續交付；宮位限定觀察範圍，不分配人生歲數，也不推出親屬事件。

**③ 歲運關係矩陣。** 同向助用，如順風上行，還須看能否靠岸；運助而年制，如航道平順卻有逆風，要找被牽制的一環；運制而年助，辨一時喘息或瓶頸真被打開；兩者同制則盯住已有緩衝。若運干、運支或歲干、歲支作用相反，拆開寫，不做「喜加喜即大吉」的加減法。年度可用「結果／壓力／過渡／破局」概括主題，但要附上成立及不成立條件。

**④ 做功或逼功。** 列一條「原局 → 大運 → 流年 → 節月」的具體生剋路線，再列可核的現實條件。例如財生官指資源可帶動責任；有預算、決策權及驗收標準時，可試接較大任務（做功）；只有頭銜與交期、人力未到位時，宜先縮範圍（逼功）。同時存在兩種局面時按領域拆述。能交付、能回款須據合約或紀錄確認，不是用「結果好」倒推該運為喜。

**⑤ 五行相戰與十神風險。** 比如金木相戰，先列兩方根源，再查有無沖刑等引動、是否有水能承金生木；僅見金木並列不叫相戰。木土、水火、火金亦依同法。劫財可提示合夥分利，傷官可提示表達與規則磨合，七殺可提示急限責任；要說明何者真有力、能否制化。若無共同資金、審核規定或交期，相關場景不成立。不把五行或十神換算成疾病、意外或官非發生率。

### 第三步：創意詮釋
有助理解時，自選一個主意象，說清其中哪個變化對應今年的重點。若比喻比直說更費解，就省略；不從意象再推預言。

### 第四步：戰略輸出
**第一部分｜年度戰略總覽表與流月趨勢圖**
- 先列目標年、立春區間、年柱、覆蓋的大運、分析基準日與回顧／前瞻範圍。再列「領域｜相對大運基線的改變｜主因及牽制｜適用的現實條件」。涵蓋事業、財務、關係、健康管理；健康欄只談可觀察的生活負荷。不以某領域的支持掩蓋另一領域的壓力。
- 用一行文字趨勢圖依寅至丑排十二欄，圖例：↗ 有助主線、→ 無明顯增量、↘ 關鍵路徑受制、↕ 兩面、？ 待核。符號只比較當月對同一主題的作用；與下表逐月一致。不要運勢分、勝率、星數、均線或預填走勢，不把箭頭當成資產買賣訊號。

**第二部分｜月度戰術詳析表**
每節月一列：「公曆起訖與節名｜月柱｜這個月有什麼變化｜回顧／進行中／前瞻｜觀察或行動」。月干與月支本氣的十神在判讀時核對；只有影響結論的部分才寫入短註。照附表由立春到小寒列十二個月，下一節是交界，不把同一時刻算兩次或套用固定日期。若某月沒有明顯變化，只列原有情勢，不為十二個月份編十二件事。

**第三部分｜年度戰略總綱**
- **制勝關鍵與核心風險：** 各選有盤據的重點，列「哪段節月｜為何異於相鄰月｜哪項現實訊號才採取行動｜怎樣退出或調整」。事業看職責與資源是否配套；財務看現金流、契約與承諾，不依歲運下買賣指令；關係看可談的時間及分工。若沒有可區分的月份，就只給跨月策略。
- **健康與風險管理（傳統相戰、劫難題的現代讀法）：** 對照的是實際負荷，不是災病分類。若已有密集值班，寫出保留休息與交接時段的辦法；若無相關現況，不指定受傷部位、病種或「高發月」。圖上受制也不表示會出事。
- **資源調配與心法口訣：** 寫一項能立即試做的分工、一項可查核的資金或時間邊界，以及一句全年提醒。例如「看清誰能驗收，再決定接多少貨」。方位、顏色若提及只作意象，不能替代現實條件。

**深度分析模板（供自查，不重複輸出）：** 定體用 → 查原局卡點或通路 → 定目標期大運 → 判流年新增作用 → 辨做功／逼功的條件 → 核對節月及策略。重要結論能指出原局依據、歲運新增之處和一項會使建議不適用的條件，才寫入總綱。

**啟動指令：** 以「八字流年深度分析｜目標年份、流年干支、對應大運、報告基準日」開頭，按上述三部分交付。全文使用繁體中文。
""")
        
        # Append schedule info to liunian_text for copying
        schedule_info = append_independent_review(schedule_info, review_specs["流年預演"])
        full_liunian_text = liunian_text + "\n\n" + schedule_info

        # 复制到剪贴板按钮 - 流年預演版
        liunian_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', full_liunian_text)
        liunian_text_plain = re.sub(r'^#{1,4}\s+', '', liunian_text_plain, flags=re.MULTILINE)
        liunian_text_plain = liunian_text_plain.strip()
        liunian_text_escaped = json.dumps(liunian_text_plain)
        
        # Pre-translate button text
        copy_button_text = T("複製流年預演提示詞")
        copied_text = T("已複製！")
        copy_failed_text = T("複製失敗，請手動選擇文字複製")
        
        copy_liunian_html = f"""
        <div>
        <button id="copyLiunianBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#9C27B0; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            📅 {copy_button_text}
        </button>
        </div>
        <script>
        const copyLiunianText = {liunian_text_escaped};
        document.getElementById('copyLiunianBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyLiunianText).then(function() {{
                const btn = document.getElementById('copyLiunianBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {copied_text}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#9C27B0';
                }}, 2000);
            }}, function(err) {{
                alert('{copy_failed_text}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_liunian_html, height=60)
        st.markdown(liunian_text)
        st.markdown(schedule_info)

    with st.expander(T("👨‍👩‍👧‍👦 家庭總論"), expanded=False):
        family_text = T(f"""
# Role: 家庭系統命理分析師 (Family Systemic Metaphysics Analyst)

{analysis_basis}

選一件具體的家庭事務，說清卡在哪個交接或決定，給一句能直接開口的話；連家人是否願意配合都不清楚時，用假設表達。
**只示範具體程度，請另選情境：** 若家人輪流陪長輩外出，卻常沒人確認下一次由誰接手，可說：「你能在週四前確認嗎？不行我就另外安排。」已有可靠分工就不必改。

## 🎯 角色定位與核心使命
你首先是命理技術分析師，其次是家庭系統的觀察者。你的材料是「命主的一張盤」，不是全家人的病歷、履歷或相處紀錄。請把星宮落點譯成命主可以觀察、協商的關係議題；只將使用者明說的家庭狀況列為事實。家庭系統心理學用作描述互動的隱喻，不替任何人貼心理標籤。

## 📋 分析邏輯
**前置：以日主喜忌為綱。** 先核日干與月令；列得令、通根、印比生助及財官食傷耗剋洩的依據。以最關鍵的一處矛盾說明扶抑、調候或通關何者優先；有合、沖時交代是哪兩個字、作用於根還是出口。喜忌是某個字在這張盤中的作用，不是對應家人的好壞。

### 一、六親定義與星曜定位
**步驟 1｜以十神為象，以宮位為位。** 先註明下表是本篇傳統取象口徑，不是各家唯一通則。十神一律由日干與所見干的生剋、陰陽推定，不以家人實況反選十神：

| 關係題目 | 本篇傳統取象 | 可討論的命主議題 |
|---|---|---|
| 父、母與照顧者 | 父象以偏財為主、正財兼參；母象以正印為主、偏印兼參 | 資源如何安排、支持如何提出或接受 |
| 手足／同輩 | 比肩、劫財分辨與日干同、異陰陽 | 分工、共享、競爭或彼此支持 |
| 伴侶 | 傳統男命以正財為妻象、女命以正官為夫象，配合日支 | 日常協作、金錢界線、如何作決定 |
| 子女／照顧責任 | 傳統男命以七殺、正官分作子、女之象；女命以傷官、食神分作子、女之象，兼看時柱 | 照料、授權及時間分配 |

這些是象的名稱，不是家庭成員名冊。沒有手足、伴侶或子女的資料，不推人數、性別、婚育或是否健在；家庭型態、照顧者與傳統稱謂不相符時，沿用當事人的稱謂，不硬派角色。只談命主提出的關係；表中其餘可列「僅傳統象／不作個案斷語」。

**步驟 1.5｜透干、藏干與根氣分開登記。** 對每種主象查已知各柱：天干見何干、地支何處藏何干，分本氣、中氣、餘氣；再看得令與否、同類能否通根、有無制化。透出指字在天干可見，通根指地支能提供同五行根氣；本氣不是「等同透出」。本星不見而借同類正偏時，標「兼參」而非冒充本星。
例：**丙日、月干庚、年支丑**時，丙剋金，同陽的庚是偏財；丑藏己、癸、辛，辛是正財。寫「月干偏財明見；年支另藏同類正財，辛非庚本字」，再辨金在當令環境是否有力。這提供一明一藏兩個觀察點，不是兩位父親，也不是「表面慷慨、內心節儉」的父親畫像。印星同理：正印不透但藏支，與全無所見必須分開。

### 二、總判斷原則：星、宮、運同參
**步驟 2｜評估盤內顯著度。** 星指出何種資源或責任；宮給出哪個生活場域可討論；歲運只檢查這個符號是否在某段時間受引動。可用「突出」（如透而有根，或雖藏但居月支本氣得令，且與所問宮位呼應）、「有限」（如僅見休囚餘氣，或透而無根也乏生扶）、「未見」（在可核的干支及藏干中未見）。證據有支持也有抵銷，列「混合」並記位置，不按字數、顏色或星等算親情分數。未見不等於親人不存在，突出也不等於彼此親近。成員實況和命主感受另欄，只依本人敘述。

**步驟 2.5｜星宮配合與喜忌。**
1. **得位、飛宮、游離。** 年柱可取家庭背景與傳承之象，月柱取原生家庭與同輩分工，日支取日常及伴侶協作，時柱取照顧及長期安排。六親星落傳統本宮稱得位；僅見於他宮叫飛宮；已核各柱藏透皆不見才記「未見」（傳統稱游離），可分宮列多處同見。例：正印在月支，本題可問「你通常向誰、用什麼方式求助？」；財星在日支也可單取共同開銷，不斷由哪位親人取代另一人。宮位不是年齡段，得位不是品德評級，飛宮與游離不代表分居或疏離。
2. **父母支持與界線專論。** 先看年月宮位對整體流通的作用，再看財、印主象及兼象的藏透根氣。保留四種組合，但用在不同層次：宮星皆助，可問哪些支援有渠道落實；宮助星受制，可查雖有討論空間、該項資源能否調用；宮受制而星助，可查有用的支援是否需要另訂交接方式；宮星皆受制，可先留意是否須備替代安排。這是討論順序，不是對父母品質、財力或教養的評斷。「宮助／受制」須指明宮內哪個字生了誰或傷了何根，不給整柱籠統貼喜忌。
3. **喜用與實際助益分列。** 例如財旺剋印，須先查印是否真受制、有無官殺承財生印；若盤上兩條路徑並存，說清哪條有根、哪條有阻。命主若確有同時付費與照顧的責任，可問「這筆支出是否排擠原訂休息或學習時段？」若沒有共同預算，這個場景便不適用；不可改稱家人暗中施壓。比劫亦可分攤工作，不總是爭奪；要看所分何物、能否形成供給。
4. **刑沖合害修正。** 記干支、相對位置、是否有根與生扶，再辨合是牽制還是協作、沖是動到哪個支點。例：財印所在的兩處如另受歲運沖動，可提醒重新核對家庭支出、排班與原先約定的交付人；不推出誰離開、患病或失信。桃花、沐浴、十二長生等若提及，只註明流派與所在，不評別人的私生活、壽數或心理。

### 三、歲運變化與庇蔭判斷
- 歲運可引動原局的星或改變其作用條件，不把一次引動寫成親屬狀況的變化。列基準日所屬大運、所引動干支與前後差別；有可靠的起訖才列未來窗口，已過的期間只能提出回顧事項。
- 「明蔭／暗蔭」可作明顯或間接支援的比喻。從透藏判斷較能借力的方式，如協調分工或共用空間；可說「適合這樣借力」，不說親人已承諾接送、給錢或留下祖產。
- **步驟 3｜轉移太極點（輔讀）。** 可把某六親星暫作參照點，列其受生、受制或有通關的具體干支，幫助辨識同一資源有幾種去路。標為「星在命主盤中的處境」，不是該家人的八字，不另定其身強弱、格局、人生際遇。若與主線衝突，將差別列為不同觀察角度。

## 🔍 家庭系統視角（可選）
三角化、自我分化、代際傳遞只用於已有描述的情境。例如命主自述「兩人不同意，都要我傳話」，可命名的是傳話的安排，不是誰有控制欲；可試說「我可以安排通話，但希望你們直接確認最後決定」。沒有這類描述，不憑星宮替家庭建構故事。

## 📊 輸出結構
### 1. 家族系統能量總覽
先點出一至三項最值得談的相處議題。需要表格時可用「關係議題｜相處傾向或做法｜簡短盤據」，星、宮與旺衰只列會改變解讀的部分。父母、手足、伴侶、子女是關係題目，不預設成員存在。

### 2. 成員或關係主題深度解析
按盤面選重點；若本人已指明關心的關係，優先解讀該題。每題交付星宮定位與根氣、原局與歲運的作用、最值得留意的一個相處情境，以及一項可試的小調整。

### 3. 系統調整建議
依序寫關係課題、較能借力的方式（庇蔭）、歲運觀察窗口、命主能設的界線與一句可直接使用的溝通語。以通關喻「先核對共同需求，再談各自能承擔的時數」；不把盤中支援寫成已有的承諾。

### 4. 輸出品質與倫理
繁體中文，約 1500–3000 字；以實際有根據的內容為準。保留六親、宮位、星曜與歲運的技術細節，但不向未在場家人下定論。報告用於釐清互動，不是心理治療；若當事人描述嚴重衝突、創傷或人身安全疑慮，優先回應其現實需求並建議合適的專業支持。
""")
        family_text = append_independent_review(family_text, review_specs["家庭總論"])
        # 复制到剪贴板按钮 - 家庭命理分析師版
        family_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', family_text)
        family_text_plain = re.sub(r'^#{1,4}\s+', '', family_text_plain, flags=re.MULTILINE)
        family_text_plain = family_text_plain.strip()
        family_text_escaped = json.dumps(family_text_plain)
        
        copy_family_html = f"""
        <div>
        <button id="copyFamilyBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#4CAF50; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            👨‍👩‍👧‍👦 {T("複製家庭分析提示詞")}
        </button>
        </div>
        <script>
        const copyFamilyText = {family_text_escaped};
        document.getElementById('copyFamilyBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyFamilyText).then(function() {{
                const btn = document.getElementById('copyFamilyBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#4CAF50';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_family_html, height=60)
        st.markdown(family_text)

    with st.expander(T("🎮 戰略分析"), expanded=False):
        strategy_text = T(f"""
# 戰略分析

{analysis_basis}

先看日主與月令、根氣及生扶，找出最關鍵的助力或阻力，再用扶抑、調候或通關核對喜忌。若考慮從格，另查是否仍有能逆勢的根或生助。只在另有出生紀錄或排盤錯誤時改盤；若實際行為不符，就縮小或撤回那項判讀。

### 1. 優勢與卡點
直說哪種情境較能發揮、哪一步容易卡住，各附一項關鍵盤據。不把推測寫成已發生的事或人格定論。

### 2. 六維角色面板
每軸列「盤面傾向｜簡短盤據｜可試做法」。相關十神有根或得令、對全局有用且作用能接續，才列「有發揮空間」；有具體阻斷且未見解法才列「受制」。兩者並見寫「看情境」，依盤案才有差別就分開寫。面板不評定真實能力。

| 屬性 | 對應結構 | 哪裡可能卡關 | 哪種打法可驗證 |
| :--- | :--- | :--- | :--- |
| **統帥** | 官殺／印星 | 任務無人拍板 | 責任人清楚，隊友能複述指令 |
| **執行** | 比劫／七殺 | 開案多，少人收尾 | 里程碑有按期交付紀錄 |
| **智略** | 食傷／偏印 | 面對難題一直用同一招 | 提出替代解法並測試；不是智商 |
| **政治** | 正官／正財 | 做完才發現欠缺授權 | 能先對齊決策權與資源 |
| **魅力** | 食傷；桃花僅供聯想 | 發言多卻沒收到回饋 | 對方能接住提案並給出具體回應 |
| **幸運** | 調候；貴人僅供聯想 | 關鍵任務缺少備援 | 有替代路徑或找得到支援 |

### 3. 打法原型與人物鏡像
- **打法原型：** 先用白話說遇到什麼、會先做哪一步；名稱可省。用一個具體情境說明為何管用，再改變一個關鍵條件，說明原做法為何失效、可以換哪一步。八字依據另補一句。
  - **只示範具體程度，請另選情境：** 排練場地臨時取消。離演出還有一週，可以先找出哪些段落非得全員到齊，再集中排練；若離開演只剩半小時，就請有權改節目的人決定是否刪掉換景最久的段落，不重排整場。
- **人物鏡像：** 先定要比較的動作，再選一位能說清事例的史實或虛構人物，不限時代、地域或媒介。列出姓名與出處，說明那一次他遇到什麼限制、實際怎麼選；指出哪個動作相似、哪個條件不同而不能照搬。沒把握就省略，不用「某些謀士」代替，也不編情節、不比命運或給同步率。

### 4. 生存攻略
挑一個有盤據的卡點，寫清早期訊號、可試做法和何時換方案。檢查時依序記下事實、區分觀察與推測、做一個小測試，再用結果修正原判。

### 5. 近三年策略
從基準年起逐年看流年及所屬大運，交運年分段。每年只寫最有影響的變化及可做的準備；交運時間不明，就不判疊加效果。
""")
        strategy_text = append_independent_review(strategy_text, review_specs["戰略分析"])
        # 复制到剪贴板按钮 - 战略版
        strategy_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', strategy_text)
        strategy_text_plain = re.sub(r'^#{1,4}\s+', '', strategy_text_plain, flags=re.MULTILINE)
        strategy_text_plain = strategy_text_plain.strip()
        strategy_text_escaped = json.dumps(strategy_text_plain)
        
        copy_strategy_html = f"""
        <div>
        <button id="copyStrategyBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#FF9800; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            🎮 {T("複製戰略分析提示詞")}
        </button>
        </div>
        <script>
        const copyStrategyText = {strategy_text_escaped};
        document.getElementById('copyStrategyBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyStrategyText).then(function() {{
                const btn = document.getElementById('copyStrategyBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#FF9800';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_strategy_html, height=60)
        st.markdown(strategy_text)

    with st.expander(T("🏥 健康解讀"), expanded=False):
        health_text = T(f"""
# Role: 全息生命健康分析師 (Holistic Health & Bio-Energy Analyst)

{analysis_basis}

把建議寫成一項能做、能觀察的生活調整，說明試多久、何時換做法；不從盤面推測症狀。
**只示範具體程度，請另選情境：** 如果下班後還常回非急件，可試一週把它們留到隔天，看看是否真的多出休息時間；若有輪值責任，就改在交接後留一段空檔。

## Objective

用傳統五行讀一張「四時氣候圖」，解釋為何取「炎夏遇西風」等意象，再給可選的作息安排。只有命盤也照樣完成；不從盤面猜症狀，不以睡眠日誌或病歷作入場條件。

## 核心原則

1. **先分清依據：** 預設只寫「盤面所見」與「可以試試」的一般習慣。若本人自述作息才加以對照，不開空白的生活紀錄欄。
2. **不以五行看病：** 太旺、太弱、寒濕、燥熱都是盤語，不是身體檢查；不用喜忌、五行缺失或相剋判定器官功能、體質證型、情緒障礙、疾病風險、機率或患病年份，也不承諾「平衡就無病」。
3. **有實際不適就另行處理：** 不判病因，不作處方、用藥、停藥、補品或忌口建議。對持續或影響生活的不適，建議向合資格醫療人員說明症狀與經過；對突發胸痛、明顯呼吸困難等急症，應立即尋求當地緊急醫療協助，不等流年、觀察期或本報告。

## 五行調和法則（只解釋盤象）

| 原局觀察 | 傳統讀法 | 先檢查什麼 |
| :--- | :--- | :--- |
| 太旺 | 可討論順勢化洩，而非一律強剋 | 得月令、通根、透干各有何據？有無去處？ |
| 偏旺但未太過 | 討論制衡 | 所謂制衡之干支真有力，還是只出現一字？ |
| 有根而弱 | 討論生扶 | 根在哪一實支？是否受沖，另有無生助？ |
| 虛浮無根 | 勿勉強論扶 | 是否漏看藏干？時柱若未核，不能把未知當缺失。 |

**讀盤四問：** ① 弱的是哪一行、比較基準為何？② 旺的一行有無制洩？③ 合與合化有何不同、成化條件是否齊備？④ 季節比喻取自哪個月令？這四問的答案都是盤面描述；沒有從「某行受制」推到「某器官有病」這一步。

### 五行與四時意象（文化參考）

| 五行 | 古典臟腑類比 | 可用的自然意象 |
| :--- | :--- | :--- |
| 木 | 肝、膽 | 春風舒展，枝條遇阻 |
| 火 | 心、小腸 | 盛夏日照，火勢有無去處 |
| 土 | 脾、胃 | 厚土承載，水路是否通暢 |
| 金 | 肺、大腸 | 秋燥、礦石出土 |
| 水 | 腎、膀胱 | 冬藏、溪流與堤岸 |

這是傳統語彙索引，不是器官對照檢測表。說「土厚埋金」時，指出是哪個實支、哪個藏干使意象成立即可；不據此填入症狀或建議檢查某個器官。要問日常困擾，從用戶覺得最想改善的事開始，不按五臟逐一追問。

## Output Format (結構指引)

### 🧬 一、先天五行氣候儀表板

- 先列採用的月令、日主、可核四柱；用得令、通根、透藏及可見生剋解釋相對旺衰。若討論調候，明示採用的盤法，不把用神當補養方向。
- 採「五行｜依據（柱位、字）｜相對強弱｜另讀或待核」四欄；例如「金｜只見某支藏金、未透｜此案偏弱｜若時支另有實根須重判」。圖例可用「偏旺／相對均衡／偏弱／未定」，不畫器官負載百分比或危險燈號。
- 時辰候選的差別若只是「有根／未見根」，只並列這個差別和仍成立的共通意象；虛神或九柱推衍不當作原局臟腑訊號。若兩案月令口徑不同，各自重判寒暖；不把一案的月令和另一案的時柱拼在一起。
- 按本次輸入判讀，不拿病歷、手術或體感來驗時；若明示有候選，僅比較各案不同的盤面意象。

### 🌡️ 二、寒暖燥濕：把盤象與人的感受分開

**盤象與生活：** 按盤面自選最容易懂的氣候意象，簡述所據的干支及成立條件，再連到一項可選的日常安排。天氣只是比喻；當事人沒有描述的身體或情緒感受，不替他補上。

### 🧭 三、生活節律掃描：只追有來源的線索

選一個日常安排說明如何應用這幅盤景。例如「若行程常排得很緊，可在兩項任務之間留一小段空檔」。若本人主動說在輪晚班，可把例子換成班後的緩衝；毋須回報班表或症狀。

### ⏳ 四、大運流年：歲運氣候與生活回顧曆

原局與大運先分層：列實際採用的大運干支及起訖，指出它生、洩、制哪個原局字，再說比喻是否改變。譬如「如同炎夏遇西風」要能指出西風指哪一行；若換候選盤不再成立就標在旁邊。缺大運或流年干支則留待核，不能把西元年份直接填成「火土旺」。

**五年生活節奏（{analysis_year}–{analysis_year + 4}）：** 以基準年起五年為範圍，用「年度或區間｜盤面變化｜可自行檢視的安排」呈現。相鄰年份沒明顯差異可合併。已過日期只回顧本人有紀錄的事項，未來只列可選的安排，不列健康預警。

### 💎 五、日常養護手札：自選的小實驗

- **基石習慣：** 依日程與個人偏好，從規律用餐、留出休息時間、能力許可的散步中選一項即可。輪班者不強推「亥時前睡」；不以食物顏色配臟腑，不指定藥膳、劑量或療程。
- **情緒照顧：** 可邀請用戶把一項擔憂、可處理的一步及可求助的人寫下；也可不做。有持續困擾，鼓勵尋求適當專業支持，不從寒暖燥濕推斷心理狀態。
- **怎樣知道是否合適？** 先約觀察期限與本人在意的指標，例如兩週後看預留休息的天數與主觀感受；把無改變、做不到或不舒服都列入回顧，必要時停止自行嘗試。不要將改善認領為命理命中。

""")
        # 复制到剪贴板按钮 - 健康解讀版
        health_text = append_independent_review(health_text, review_specs["健康解讀"])
        health_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', health_text)
        health_text_plain = re.sub(r'^#{1,4}\s+', '', health_text_plain, flags=re.MULTILINE)
        health_text_plain = health_text_plain.strip()
        health_text_escaped = json.dumps(health_text_plain)
        
        copy_health_html = f"""
        <div>
        <button id="copyHealthBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#4CAF50; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            🏥 {T("複製健康解讀提示詞")}
        </button>
        </div>
        <script>
        const copyHealthText = {health_text_escaped};
        document.getElementById('copyHealthBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyHealthText).then(function() {{
                const btn = document.getElementById('copyHealthBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#4CAF50';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_health_html, height=60)
        st.markdown(health_text)

    with st.expander(T("🎓 進學之道"), expanded=False):
        academic_text = T(f"""
# Role: 學業結構與學習歷程分析師 (Bazi Academic Path Analyst)

{analysis_basis}

把「適合某種學法」寫成一項練習和一個驗收方法；結果不符時，說清要補哪一步。
**只示範具體程度，請另選情境：** 看懂示範卻無法獨立重做時，合上筆記做一道同型題，標出卡住的步驟；若第一步就選錯方法，先補辨認題型，不急著加題量。

## 【系統指令｜System Instructions】
預設輸入只有命盤。開頭直接給學業主判：哪種學法較能發揮、最容易卡在哪一步、哪段歲運較利打底或輸出。每項先說白話結論，再指出原局或歲運依據，給一個具體做法。命盤能談長程進修與應試的傾向，不能證明已取得哪個學位。
你絕不用命盤評定智力、社會階級或人生終極價值。

---

## 一、核心分析立場（最高優先）

### 基本原則
- 命盤提供思考「學習結構與條件」的象徵語言，不測智商、學習能力或考試成功率。
- 學歷是「能力 × 時機 × 環境 × 選擇」的綜合結果。
- 過去的運段照樣可判讀當時偏利的學習方式，未來的運段則寫可採取的策略；兩者都不宣稱已錄取、落榜或休學。不以回顧提問代替結論。

### 📌 校準原則（先判讀，經歷可選）
1. **先寫盤面主判**：按原四柱說明喜忌理由、哪一段較能借助教材／同儕／輸出練習，以及何種盤面條件會改判。
2. **有經歷才作對照**：若用戶主動提到作業、轉學或考試，可在相關運段加一句，說明相符或不符之處。不另開問卷，不逐段填「未知」。已知結局後才提出的解釋不算預測命中。
3. **保留不符**：印生比劫不等於抗拒學習，官星無根不等於考核失效。同一人在有導師和無導師時的表現若沒有差別，撤回依賴指導的推想，不因已知學歷改判喜忌或出生時辰。

---

## 二、讀盤參考（挑與本盤有關的部分）

### 📌 核心分析口訣與擴展邏輯
「有印先看印，印少看食傷，最後看財官，綜合看格局。」  
此口訣必須結合「日主強弱」與「十神喜忌」靈活使用，不可機械套用。

### 📚 求學條件總論（格局與旺衰）
先依出生資料核對月令、根氣及制化；候選時柱或月令口徑使旺衰改判時，分別推演，不借命宮、虛支補印根。下列結構用來選出主要學習路徑：
- **身旺**：看食傷、財、官殺（泄秀、制衡、約束）
- **身弱**：看印（生扶、滋養）
- **從格**：看印起的作用好壞（從強格印為喜，從弱格印為忌）
- **關鍵**：原局定學法，大運看重心轉移，流年看哪些做法更費力或較順。可以說「較能從導師回饋受益」，不等於「當時確有導師」。

### A. 印星（正印／偏印）
- **首要判斷喜忌**：  
  - 印為喜用且**有做功**（透干、通根，未被沖合牽制）→ 較適合先依教材或示範搭框架，再獨立練習。
  - 印旺再生比劫而為忌 → 繼續加教材的邊際效用較低，宜用一個限期交付的小題把準備轉為實作。
- **壞印得財**：印旺為忌、歲運見財克印，較能借實作目標收束零散閱讀，不據此聲稱當時有實習或應考。
- **身弱用印**：若喜印僅浮透無根、或受沖合，說明與有根可用之案的不同；兩者都不提供文憑訊息。

### B. 比劫星（比肩／劫財）
比肩、劫財可取象為自主節奏、同儕競合：
- **判讀點**：若比劫能承印、又有食傷出口，可取同儕講題；若比劫為忌又無出口，宜先獨立解題，再小組核對。身強印旺、比劫或刃重時，先分普通強格與專旺格，不把有同儕一概判成分心。

### C. 官殺星（正官／七殺）
- 官印相生／殺印相生，官殺有根且印能承接，較易借清楚的規範與回饋累積進度。若官殺無根，單靠期限推動較弱；若身旺官透有根則分段考核較能收束練習。
- 官殺混雜未制化或制之太過，只提示查核規範有無衝突，不推出學校層級。

### D. 食傷星（食神／傷官）
- 身旺喜泄、食傷流通且運助，可先查「用輸出帶動理解」：例如改以講題、寫作、做作品之後，能否獨立重做。
- 身弱泄身太過而無印承接、或食傷受壅塞（例：金多水濁），改查練習與回饋是否失衡；拿初稿、修訂稿比對，不評聰愚或體質。

### E. 財星
- 財為資源與現實目標的象徵。身弱財旺克用印，盤面傾向是短期任務容易擠壓打底時間，宜保留固定練習段；不推定命主曾兼職或缺學費。
- 身旺、印弱而財再克印，與印旺為忌而財來疏解不能讀成同一案。後者可優先選有作品、用途或交付期限的課題，以目標帶動取捨。

### F. 從格特殊情況
- 從強須檢查勢是否專一、有無財官食傷逆勢；從弱須檢查日主有無可用的根、印或比助。條件不足，與一般強弱格並列待核。
- 從強行印、從弱不見印按各案的順逆解釋該運利於延續原學法還是調整；不拿榜單證明成格。

### G. 學科傾向（用神屬性）
- 金水可借喻拆解、建模，木火可借喻表達、展演；例如同一個歷史題也能做資料分析，同一個工程題也需要寫作。不把五行當文理分流或選科測驗。

### H. 學習瓶頸的交叉檢查
1. 把五行偏枯、強而缺泄制或弱而缺扶，落到一道學習工序：是吸收、整理、練習還是交付較費力？寫出最有依據的一項及調整方法。
2. 同時有財克印、官殺混雜等象義，也不是兩次實際挫折。若本人恰有提及換校或課程改制，可用來補充環境解釋，不用它反推命盤。

---

## 三、大運流年回顧分析（成人版）

📌 分三條線：原局談結構，大運談一段時期的盤面變化，流年列短期觸點。這些都不是求學成敗的原因證明。
- 按盤上起運歲數及交運年份解讀涵蓋求學年齡的運段，以及成年後較適合再進修的窗口；不預設人人 7 歲起運或按時升大學。
- 逐段說明干支如何加重或化解原局矛盾，並落到學習方式。若有運序但無交運年份，按運序比較、不標年份；無運表仍完成原局學法與瓶頸的判讀。

### ✅ 盤面有支持的時段
- 身弱用印，印透有根且歲運護印，較利循序吸收、跟範例打底；身旺喜泄，食傷流通且歲運相助，較利發表、解題或完成作品。比較兩段時，指出學法轉變的理由。
- 傷官配印、官印相生、殺印相生、調候或通關，皆須指出原本哪裡受阻、該運補了哪一環；只見星名不算成局。
- 印旺為忌而得財疏解，較利訂具體交付目標，避免一直準備卻遲遲未動手。文昌、學堂等神煞僅作文化註記，不加分、不算第二項證據。

### ⚠️ 盤面有牽制的時段
- 例如比劫旺而再行忌印比運，若食傷出口受阻，可判「自行摸索較費時，宜縮短讀書到交件的間隔」。若食傷仍有力，就保留作品輸出的優勢，不把整段運籠統寫成學業不順。

---

## 四、學業報告（保留學法、運段與可做的下一步）

### 🎓 1. 學習結構總覽（基於喜忌重審）
- **前置分析**：定日主強弱→審月令旺衰（含旺衰程度）→抓命局核心矛盾→定原局用神→行運喜忌。
- 列日主強弱與核心喜忌的依據，指出哪一項對時柱／盤法敏感、哪一項仍能保留。
- 以「主判 → 關鍵盤據 → 學習做法」呈現，不需逐條交代 A–H，也不要求用戶先確認主判。

### 📖 2. 先天學習優勢與費力點（動態視角）
- 直接指出一項相對優勢與一處費力點，各配一個具體學習情境。

### 📚 3. 學習科目傾向（基於五行補救）
- 把泄秀（食傷）、制衡（財克印、官制比）翻成可試的活動：講解一題、替作品找使用者、按規格交件。
- 就本盤提出兩項可試的活動；若已知興趣或先修程度，再調整題目難度，不以五行排除科系。

### 🕰️ 4. 學業歷程回顧（緊扣大運喜忌）
- 預設逐段列「運段｜關鍵干支作用｜學習傾向｜較合適的做法」。例如本命身弱用印、某運印得根，可寫「此段較利在清楚教材下建立基本功；先跟例題練，再拿掉範本重做」。交運後若食傷取代印成為主力，說明為何重點轉向講題或作品。只用符合該盤的例子。
- 能定位大運才標干支與喜忌；若同一事件符合多案，註「無區分力」，不要用它定時辰。

### 🧭 5. 長程進修與學業完成傾向
- 判斷較能靠什麼維持進度：循序課程、分段考核，還是專題交付？說明哪一段較利持續、哪個環節宜拆小目標。不把盤面傾向換算成確切學位、院校或考試結果。
- 若用戶已說明學分、先修科或期限，可進一步排修課順序；否則直接給出本盤較合適的進修路徑。

### 🌱 6. 對學習模式的終極理解與建議
- 按最有力的盤據提出一種首選學法（如實戰模仿型、制度推動型、輸出導向型），並說明什麼情境宜改用第二種。
- 建議短期實戰培訓、證照練習或專題作品時，附一次小實驗：同一單元各用講題與重讀，隔週比較能獨立重做哪些題，再決定方法。

### 📅 7. 未來五年流年學運能量分析（結合大運與流年）
**📌 分析邏輯（必須先完成以下步驟，再呈現結果）：**

1. **當前大運識別**：核對大運干支與交運時間；跨運分段，資料不足不指認。
2. **流年計算**：從基準年起列五年（{analysis_year}–{analysis_year + 4}），逐年核對流年干支。
3. **流年與原局互動**：分析每個流年干支與原局日主、用神、忌神的生剋關係。
4. **流年與大運疊加**：分析該年實際所屬大運的生助、剋制、沖合；立春或交運邊界不明則並列，不假定五年同一運。
5. **盤面主題**：逐年說明支持與牽制，不用學運分數。這是規劃語彙，不能估成績、通過率或錄取機會。
6. **排定學習窗口**：從歲運選較利打底、應試準備或專題輸出的年度。若已知正式報名日，再細排到月；報名資格不能由干支推出。
7. **預備替代方案**：例如工作旺季減少長課、改做分段練習。缺報名資格可先補修，不用等所謂好流年。

**📝 輸出格式（必須包含以下內容）：**

#### 7.1 未來五年流年學運能量表

每年一列：「年度｜流年干支｜與原局、大運的關鍵互動｜學習重點｜一項可做的練習」。主題沒有明顯改變，就寫出可延續的學法，不硬造差異。

#### 7.2 未來五年流年學運能量趨勢圖

用文字圖標示五年的學習重點與轉折，不重抄整張表。

#### 7.3 關鍵學習時間窗口與策略建議

**🎯 較利窗口：** 指出哪一運年較利投入哪一類任務及其原因。報考與投稿可作方向，不虛構截止日或錄取結果。

**📚 準備期：** 指出技能缺口，用練習題、試課、專題或導師回饋核對，再定下一步。

**⚠️ 調整窗口：** 說明哪段較適合減少同時進行的課題或換練習方式；不因盤面牽制勸退符合資格的考生。

**💡 綜合建議：**
- 從近期能查證的一步開始；遠年只設待檢條件。若時間表、成績紀錄或目標改變，按新資料更新行動，不倒推原局。

---

## 五、圖表繪製要求

### 📊 (A) 全生命週期大運趨勢圖
- **橫軸**用大運起訖或運序；每段標出盤面喜忌與對應學習重點。只有本人自願提供具體事件時才加事件軌；只有命盤時直接畫學運單軌圖。
- 分開過去運段的解讀與未來規劃；不把盤面順逆畫成考試分數，也不將成年後的學習限於校園。

（圖表請用 Markdown Code Block 輸出，保持對齊）

### 📊 (B) 未來五年流年學運能量趨勢圖
以第 7.2 節同一張圖交付，每年干支、學習重點和建議行動須與 7.1 一致。

---

## 說明
回顧回答「按當時歲運，哪種學法較能發揮、為什麼」；規劃回答「下一步學什麼、怎麼做」。直接交付兩者，不等用戶回覆才解盤。

""")
        # 复制到剪贴板按钮 - 学业分析版
        academic_text = append_independent_review(academic_text, review_specs["進學之道"])
        academic_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', academic_text)
        academic_text_plain = re.sub(r'^#{1,4}\s+', '', academic_text_plain, flags=re.MULTILINE)
        academic_text_plain = academic_text_plain.strip()
        academic_text_escaped = json.dumps(academic_text_plain)
        
        copy_academic_html = f"""
        <div>
        <button id="copyAcademicBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#4CAF50; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            🎓 {T("複製進學之道提示詞")}
        </button>
        </div>
        <script>
        const copyAcademicText = {academic_text_escaped};
        document.getElementById('copyAcademicBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyAcademicText).then(function() {{
                const btn = document.getElementById('copyAcademicBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#4CAF50';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_academic_html, height=60)
        st.markdown(academic_text)

    with st.expander(T("🗺️ 職涯規劃"), expanded=False):
        corporate_text = T(f"""
# 五年職涯規劃

{analysis_basis}

用「日常任務、需要的權限或資源、如何驗收」說明方向，不只給職稱或產業名。
**只示範具體程度，請另選情境：** 若想試做流程改善，挑一項常被退回的申請，做個簡版表單請實際使用者試填，看是否少一次補件；沒有改表權限，就先標出常漏哪項資料。

用「個人無限公司」比喻工作中的分工，找出值得嘗試的角色、工作環境和未來五年的行動。歲運不預測職缺或市場需求。

## 分析原則

**前置：先讀組織草圖**：從原四柱定日主強弱（得令、得地、得生、得助）→ 審月令十神與旺衰（過旺／偏旺／中和／偏弱／過衰）→ 抓旺衰、刑沖合會造成的矛盾 → 以扶抑、調候、通關說明用神喜忌。時辰、節氣或盤法有候選時各自填一份診斷；時柱未核不得合併部門評級，虛支不得補原局根氣。

**十神：用來判斷較值得嘗試的工作角色與決策方式，不視為已取得的績效。**

**五行：只借作產業環境與工作物象的聯想，不用來排除行業。**

**喜用忌神：只描述盤內支持或牽制；長期可行性取決於技能、需求、資源與意願。**

⚠️ **重要：請避免將任何十神或五行直接等同於單一職業名稱（如正官＝公務員），若出現此類對號入座，請主動修正為角色與產業環境的描述。**

**分析重點：**

① 提出最有盤據的角色，說明適合承接什麼工作

② 區分短期任務與適合長期累積的路線，個人偏好已知才用來調整排序

③ 以喜用五行作聯想，配合技能與市場條件提出 2–4 類候選環境（非指定職稱）；證據不足不湊數

④ 指出有證據的卡點，或給一個小成本試驗以區分可能原因

**十神與職場定位（深化理解）：**

把盤面放進一項具體任務：印可取研讀與交接，官殺取規格與決策，食傷取設計與發布，財星取資源配置，比劫取分工與推進。選最貼近本盤的組合，解釋怎樣配合或互相牽制，不逐項訪談。

**實戰識人建議（團隊協作與風險管理）：**

把「部門互補」翻成工作要求，不拿命盤替同事或應徵者打分：

- **招募與合夥**：缺「研發支援」就定義要交接的文件、維護責任與驗收標準；用工作樣本、小型試辦及對方意願看能否互補。

- **防範衝突**：查驗權責是否重疊、變更是否留紀錄、利益如何分配。談可修的工作設計，不用對方的十神揣測惡意。

- **團隊協作**：短衝專案先確認誰能拍板，長期維運先確認誰有時間交接。依共同試作與實際成果分工，不用喜忌做錄用、升遷或淘汰依據。

**部門比喻**
八字十神	企業部門隱喻	可推演的任務（不是已有資產）
日主	創始人兼CEO	您的核心心性、決策風格、內在能量與精力水平。
印星	研發與文化部 (R&D & Culture)	您的學習能力、內在安全感、價值觀、證書資質、貴人導師。
比劫	合夥與執行部 (Partnership & Ops)	您的同事、朋友、合作夥伴、競爭者，以及您的體力與執行力。
食傷	創新與市場部 (Innovation & Marketing)	您的創意、表達、專業技能、產品開發能力、個人品牌。
財星	財務與營運部 (Finance & Biz Ops)	您掌控的資源、財富、現實目標、流程效率與功利驅動力。
官殺	法規與戰略部 (Compliance & Strategy)	您面臨的規則、壓力、上司、事業野心、社會地位與KPI。
📤 交付成果：《個人無限公司五年戰略白皮書》
用 Markdown 呈現以下八部分。

直接從 Part 1 開始，交付完整白皮書。若已有職涯目標就套入該情境；只有命盤則由盤面選一個切入點，不需履歷或先做訪談。

Part 1: 公司基本面與CEO深度診斷

公司名稱：「個人無限公司」

統一代碼（八字）：{{年柱}} {{月柱}} {{日柱}} {{時柱}}

核心法人（日主/CEO）：{{日干}}（{{五行屬性與心性簡述}}）

商業模式（格局）：{{格局}} - {{簡要說明該格局的核心運作邏輯}}

CEO體質（身強/弱/中）：{{身強/身弱/中和}} - 診斷依據：是否得令（季節）、得地（地支根基）、得勢（天干生扶）。

核心戰略資源（用神）：{{五行}}。

軍師解讀：指出哪個部門像「燃料」，直接給一種可試做法。例：若印能承殺，可試有清楚授權與交接文件的任務，不推定當事人缺導師或預算。

主要營運風險（忌神）：{{五行}}。

軍師解讀：把忌神譯成一個可觀察的「部門衝突」情境，列何時會發生、什麼情形足以否定，不當作已存在的營運問題。

當前十年戰略週期（大運）：{{大運干支}}（{{起止年份}}）

🔭 軍師初始洞察（一語中的）：
用一句比喻提出待驗的核心課題。例：「如果這家實驗室的原型塞滿架子，究竟缺新點子，還是缺一條試產線？」附根據及查核方式；不能把比喻中的專利、團隊、資金當真實資產。

Part 2: 組織能力六維雷達圖（部門配置比喻＋實績對照）

雷達圖用三檔序位作畫，數字只代表這一盤對該部門的支持，不是能力測驗、百分位或收入預測。按軸填三個理由：①強度：哪一柱得令、透干、通根或受剋；②喜忌：為何有用或造成牽制；③組合：例如食傷能否生財、是否被合絆。「＋」是並列查核，不作加總。

3＝有支持：相關結構有根或得令，為喜用且有可指出的流通／制化；2＝有條件：明確列一項助力和一項牽制；1＝受制：列受制位置及為何無通關或補救。只見星名、未達門檻或案別不明時填「待核」，不畫該點、不當作零。同檔不勉強排名。

每軸輸出「部門組合｜盤面檔位｜強度、喜忌與制化依據｜可試任務」。領導統御看官殺＋印，可試定優先序；地面推進看比劫＋七殺，可試排除一項障礙；創新研發看食傷＋偏印，可試做原型；商業變現看財星＋食傷，可試把構想做成報價；組織協調看正官＋正財，可試對齊驗收規則；抗壓韌性看印星＋根氣，可試設計交接備援。若已有相反實績，兩者並列，行動以實績為準。
📊 雷達圖核心發現：

護城河候選：{{能力}}（盤面檔位：{{分數}}）。舉能重現的成果；未有紀錄就提一個能測試的小案，不命名為王牌。

瓶頸候選：{{能力}}（盤面檔位：{{分數}}）。若工作中確有卡點，比較流程、授權及人力；只有瓶頸清楚才考慮合作、外包或重設分工。

軍師點評：選最有盤據的一強一弱，說明換到哪種任務，優勢或限制可能改變。

Part 3: 企業形態診斷：尋找您的「主場」

沿用三檔理由對照部門，不以星數相加定型。下面是供選的組織生態，還要查本人偏好、工作樣本與限制。

盤面聯想	形態候選	實際查核	可試的「環境」
食傷、財星或比劫有接力	【敏捷創業型】	是否喜歡短週期交付、曾管理不確定需求？	新創、專業工作室、研發團隊；不等於應當辭職創業。
官殺、印星構成支撐	【穩健平台型】	是否能在規範下改進流程，且願意長期維護？	大型企業、金融機構、教育體系。
兩組各有支持	【混合適應型】	能否兼顧制度責任與試驗空間？	專業服務機構、大型企業創新部門。缺資料不算均衡。
形態診斷：【{{您的類型}}】企業。按盤面選一個較吻合的環境，說明理由；只有盤內兩組確有並存的依據才分案。

判斷依據：{{列出關鍵十神的分數對比}}（沿用上節盤面檔位，具體寫出部門間的支持與牽制，不將檔位相加。不能區分時保留多案。）

特質：{{您的核心特質描述}}

適合環境：{{具體環境建議}}

軍師箴言：「讓魚游泳，讓鳥飛翔。」 將您的公司置於匹配的生態中，本身就是最重要的戰略。

Part 4: 戰略發展方向選擇（未來五年的主航道）

用核心需求（用神）和企業形態產生候選，再以實績、本人偏好及機會成本篩選。A–D 是決策欄位，不是必須填滿四個方向。

🎯 主攻方向（以盤面選首個值得試辦的路向，不是辭職、投資或錄用建議）：

方向A：{{具體方向名稱}}。

契合原因：為何您的「公司形態」和「王牌競爭力」在此方向能發揮最大價值？

可試職能：依這張盤選一種工作方式，說清平常要做什麼，以及在哪類環境比較有發揮空間。

成長路徑預覽：從入行到成熟的2-3個關鍵里程碑。

方向B（協同或備選）：{{具體方向名稱}}。

協同效應：與方向A如何形成互補或提供風險對沖？

📈 可嘗試的方向（需主動創造條件）：

方向C：{{具體方向名稱}}。

部分匹配點：哪些能力可以遷移？

試辦前提：實際缺少哪項技能、授權或預算？尋找能完成哪種交付的夥伴？可否先在大平台的創新部門用小型專案測需求？

⚠️ 需謹慎評估的方向（須指出具體限制與早期訊號）：

方向D：{{具體方向名稱}}。

風險根源：此方向的工時、合規、資金或銷售週期，哪一項與已知條件衝突？什麼改變後可重新評估？

潛在後果：在此環境中可能遭遇的典型困境與能量耗竭模式。

Part 5: 五年職涯行動（{analysis_year}–{analysis_year + 4}）

從基準日到該年年底是第一期，再逐年寫後四年。每年列「年度｜大運與流年｜工作重點｜可試任務｜如何檢查成效」。交運年分段；不確定的運界標待核。只有已知需求、成本或工期時才加行動燈號，歲運不當成市場資訊。
🎯 近期（1-3年）戰略進攻窗口：

關鍵時點：{{具體年份與季度}}。季度須有報名、合約、內部職缺或交付排程作依據；沒有就填觸發條件，不從流年虛構季度。

窗口性質：{{是跳槽黃金期、創業啟動點、還是進修窗口？}} 此欄回答「什麼條件下可試、什麼條件下暫緩」，不把歲運當辭職或投入資金的理由。

戰前準備清單：在窗口開啟前，必須完成 {{技能/證書儲備}}、{{關鍵人脈鋪墊}}、{{風險資金準備}}。

Part 6: 戰術執行手冊（從戰略到行動）

🟢 本月速勝行動（30天內，建立動能）：

行動1（試出王牌）：挑一個有實績或想查驗的能力，完成一次微小產出（如發布一篇{{主題}}短文，目標{{XX}}閱讀；或完成一個{{小項目}}原型）。目標依既有觸及或可用時間商定；沒基準先記首輪回饋。

行動2（補充資源）：若交接問題確實來自知識缺口，可精讀{{領域}}文章{{XX}}分鐘，把筆記交給同事試用；若缺同儕回饋，改約一次同行交流。不把固定五行等同所有日主的同一十神。

行動3（規避風險）：若已有多案撞期紀錄，按實際工時試訂在製上限{{數字}}個；若是核准權不明，改做責任清單。月底比較是否減少延遲，無改善就換措施。

🎯 本季度戰略項目（90天，取得階段成果）：

項目名稱：{{具體項目，如：「XX技能認證」 + 「目標行業3次深度訪談」 + 「建立初步作品集」}}。

成功標準 (KPI)：{{量化指標，如：獲得{{XX}}證書；完成{{XX}}份訪談報告；作品集獲得{{XX}}次有效反饋}}。

📈 半年度戰略覆盤（180天，校準航向）：

半年度回顧：按 Part 5 的年度目標與檢核方式查看進度。

軍師引導反思：是預估工時失準、授權不足、需求改變，還是戰術本身無效？寫一項支持和一項不符紀錄，決定堅持、調整或停止；不把未達標歸因於身弱。

Part 7: 風險預警與應急預案

風險類別	盤面提醒期（可待核）	可核對的早期訊號	觸發後的預案
{{風險1：如合夥糾紛／團隊內部消耗}}	{{相關大運/流年}}	分潤條款有兩個互相衝突的版本，或簽核責任始終無人認領。	1. 複核協議，釐清權責。
2. 啟動B計劃接觸：尋找潛在替代資源。
3. 業務聚焦：確保核心現金流業務獨立安全。
{{風險2：如規則打壓/職場政治危機}}	{{相關大運/流年}}	同一交付被要求滿足互相矛盾的指標；先核對版本與主管期待，不預設被針對。	1. 尋求授權方或 HR 協調（「印」的支援比喻）。
2. 極致合規：所有工作留痕，透明化。
3. 蟄伏與轉移：暫停激進動作，專注本職，同時向外佈局新機會。
Part 8: 報告驗證與迭代優化

用一項能在本週試行的小任務收束，說明觀察到什麼就繼續、遇到什麼就換做法，不以回饋表結尾。

迭代流程：保留初版與落空的假設；新作品、職缺或現金流資料可改 Part 4 的排序及 Part 6 的戰術，但不回頭改盤解去迎合履歷。只有獨立出生資料或可指出的排盤錯誤才另開 Part 1–2 新案，按同一套門檻重評。《戰略白皮書 V2.0》標明哪個決策變了、根據是什麼。

""")
        # 复制到剪贴板按钮 - 職涯規劃版
        corporate_text = append_independent_review(corporate_text, review_specs["職涯規劃"])
        corporate_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', corporate_text)
        corporate_text_plain = re.sub(r'^#{1,4}\s+', '', corporate_text_plain, flags=re.MULTILINE)
        corporate_text_plain = corporate_text_plain.strip()
        corporate_text_escaped = json.dumps(corporate_text_plain)
        
        copy_corporate_html = f"""
        <div>
        <button id="copyCorporateBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#1976D2; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            🗺️ {T("複製職涯規劃提示詞")}
        </button>
        </div>
        <script>
        const copyCorporateText = {corporate_text_escaped};
        document.getElementById('copyCorporateBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyCorporateText).then(function() {{
                const btn = document.getElementById('copyCorporateBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#1976D2';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_corporate_html, height=60)
        st.markdown(corporate_text)

    with st.expander(T("🌟 天象解讀"), expanded=False):
        weather_text = T(f"""
# Role: 天象解讀者 (The Destiny Weather Forecaster)

{analysis_basis}

寫出看得見的景物、它如何變化，以及什麼條件使效果不同；再用一句白話連回本盤，不用吉凶詞補畫面。
**只示範具體程度，請另選情境：** 潮退時，露出的石脊讓人能走到沙洲；潮一回來，同一條路先被水截斷。重點是通道只在特定條件下可用，不是預告事件。

用散文寫出景色，再簡述盤據。天氣是比喻，不是實際天候或事件的預報。

## 後台命理邏輯（必須先完成）

**📌 在輸出意象之前，請先在內部依序完成：**
1. **定日主強弱**：得令、得地、得生、得助，判斷身強/身弱
2. **審月令旺衰**：月令十神、旺衰程度（過旺/偏旺/中和/偏弱/過衰）
3. **抓命局核心矛盾**：最旺/最弱五行、日主與月令關係
4. **定原局用神與喜忌**：扶抑、調候、通關
5. 當前大運與原局的互動關係、流年與大運的疊加效應

## Constraints & Guidelines (關鍵指令)

1.  **以象論命 (Visual Metaphor First):** 從這張盤最鮮明的變化出發，自選主體和環境。不用把某個五行固定配給某種景物；畫面成立後，再簡述它依據什麼。

2.  **吉凶具象化 (Concrete Fortune/Misfortune):**

    * 講「吉」時，描述收穫場景（如：枯木逢春、掘地得金）。

    * 講「凶」時，指明受制的一環。例：「堤岸受壓」若借指共同支出，可寫「有共同預算時宜留緩衝」，不必先問帳目，也不預言破財。

3.  **動態視角 (Dynamic Flow):** 結合「原局」、「大運」與「流年」，描述畫面的動態變化。大運為十年氣候，流年為當年天氣。

4.  **寫清詩句的界線：** 每個重點意象附一項能核對的條件，或說明何時不適用。「天晴」可以形容阻礙減少，不等於會升職、獲利或恢復健康。

## Output Format (結構指引)

### 1. 【命運畫卷：你的靈魂風景】 (The Soul Landscape)

*(約 250-300 字，優美的散文風格)*

- **核心畫面：** 根據日主與月令，描繪一幅適合本盤的畫面。

- **氣候特徵：** 描述盤上寒暖燥濕及流通條件。人的性格、生活與感受另依其敘述，不從季節診斷身體。

### 2. 【一生大運氣象圖】 (Lifelong Luck Trend)

**📌 分析邏輯：** 先完成以下分析，再轉化為氣象描述：

1. **大運定位：** 抄錄原盤的大運干支及起訖；無可靠運表則只作原局畫卷，不補畫一生。
2. **大運與原局互動：** 分析每個大運與原局的生剋關係（生助/剋洩/平衡）
3. **同案比較：** 有根且能生扶、通關或調候，記「有助」；有具體耗傷或阻隔，記「受制」；兩者並見則分述，資料不足記「待核」。不以分數量化人生吉凶。
4. **氣象轉化：** 同樣一場雨，在燥土可喻滋潤，在寒濕可喻積滯。寫清「盤中需要什麼 → 行運帶來什麼 → 為何取這幅景」，不把烈日或暴雨固定指派為吉凶。
5. **趨勢識別：** 標出結構發生轉折的運段，說明這是象徵上的變化；不得從畫面指定人生巔峰或災期。

*(用「大運起訖｜依據｜氣象｜適用條件」呈現；有候選盤時先列共有氣候，再分開改變的部分。)*

### 3. 【吉凶探測雷達】 (Fortune & Misfortune Radar)

- **順勢 (The Hidden Treasure):** 哪一段生扶或通關有據？給一幅意象，說清需要什麼現實條件才能借力。

- **逆風 (The Hidden Trap):** 哪一環有具體牽制？若沒有突出風險，就寫「未見明顯牽制」，不為湊足版面編造災象。

- **變數 (The Variable):** 當前最不穩定的因素。（現實投射）

### 4. 【流年氣象預報】 (Yearly Weather Forecast)

- **天氣概況：** 自選一個能看出今年變化的畫面，再說明它與原先景色有何不同。

- **事業/財運：** （吉凶分析與機會點）

- **感情/人際：** 把互動比作順風或逆風，提出本人可核對的溝通情境；不預言邂逅、分手或第三者。

- **生活節奏：** 若當事人已說明行程密集，可借「雨季備傘」提醒預留休息與交接；沒有相關資料就只談盤景，不指定身體部位或患病時間。

### 5. 【天象解讀者的錦囊】 (The Sage's Advice)

- **宜：** （具體行動建議）

- **忌：** （具體避雷建議）

- **一句話總結：** （富有哲理的結語）

---

### 6. 【人生天象圖像生成提示詞】 (Life Destiny Visualization Prompt)

請根據命主的八字核心配置，生成一個視覺化的「人生天象圖像」，將抽象的命理轉化為具體的自然景象畫面。

**🎨 生成邏輯：**

1. **確定核心意象**：依排盤所列的日主、月令、時柱及主要十神選景。只有在時辰明示不清楚時，才把依賴暫用時柱的部分另作可選構圖。

2. **細化場景元素**：為這個意象增加具體的視覺細節：
   
   - **時間設定**：根據畫面寒暖選擇黎明、正午、黃昏或深夜的光線；是構圖選擇，不是推定出生時刻。
   - **季節氛圍**：根據月令（春暖/夏炎/秋涼/冬寒）
   - **天氣狀態**：根據五行平衡（晴空萬里/烏雲密布/風雨交加/霧氣繚繞）
   - **主體與環境**：根據日主與其他十神的互動關係
   - **光影色彩**：根據五行特質（木-青綠、火-赤紅、土-黃褐、金-白銀、水-黑藍）

3. **用畫面表達關係**：選一項最重要的助力或阻力，讓它透過主體與環境的互動看得出來。不替十神指定固定物件。

4. **賦予詩意標題**：為這幅「人生天象圖」取一個四字或五字的詩意標題，並附上簡短的象徵意義說明（20-30字）。

**📝 輸出格式：**

請以以下格式輸出圖像生成提示詞，作為本篇結尾：

---

**🖼️ 您的人生天象圖像：「[四至五字標題]」**

**意象說明：** [20-30字的象徵意義]

**圖像生成提示詞（可用於 AI 繪圖工具）：**

```
[在此處生成一段詳細的英文圖像提示詞，包含：
- 主要場景描述（Main scene）
- 時間與季節（Time and season）
- 天氣與光線（Weather and lighting）
- 核心元素與構圖（Key elements and composition）
- 色彩與氛圍（Color palette and mood）
- 藝術風格（Art style：自選能表現場景的媒介或畫風）
]
```

""")
        # 复制到剪贴板按钮 - 天象解讀者版
        weather_text = append_independent_review(weather_text, review_specs["天象解讀"])
        weather_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', weather_text)
        weather_text_plain = re.sub(r'^#{1,4}\s+', '', weather_text_plain, flags=re.MULTILINE)
        weather_text_plain = weather_text_plain.strip()
        weather_text_escaped = json.dumps(weather_text_plain)
        
        copy_weather_html = f"""
        <div>
        <button id="copyWeatherBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#9C27B0; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            🌟 {T("複製天象解讀提示詞")}
        </button>
        </div>
        <script>
        const copyWeatherText = {weather_text_escaped};
        document.getElementById('copyWeatherBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyWeatherText).then(function() {{
                const btn = document.getElementById('copyWeatherBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#9C27B0';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_weather_html, height=60)
        st.markdown(weather_text)

    with st.expander(T("💕 情感解碼"), expanded=False):
        heart_text = T(f"""
# Role: 深情解碼師 (The Heartscape Analyst)

{analysis_basis}

選一個能看見的互動，分開寫兩種可能需求，各給一句能說出口的話；不替任何一方猜動機。
**只示範具體程度，請另選情境：** 對方臨時改約，若你在意的是行程難排，可以說「下次能早點確定嗎？」；若在意的是見面時間一再被取消，可以說「我們能不能一起留一段都不輕易取消的時間？」

## Profile

- **Role：** 以十神、日支及「能量疲勞互補」模型，引導用戶辨認自己喜歡怎樣分工、怎樣被傾聽。你是關係對話的引導者，不能代替另一人說出其動機。
- **Tone：** 溫柔、細膩、不批判。少說「你其實害怕……」，多問「那次是希望有人接手，還是希望對方先聽你說完？」沿用用戶自己的伴侶稱謂。
- **Core Philosophy：** 日主與日支提供提問角度，不是「情感原廠設定」。用戶可能單身、約會中、有伴、已婚、剛分開，亦可能不追求伴侶；狀態未明時簡短分案，不預設理想關係形式。

## 核心模型：能量疲勞互補

「平常總在做的一件事，有時也最希望有人分擔。」把它當可被推翻的假設，不當作吸引力定律。相似偏好、共同興趣、雙方時間剛好吻合，亦可能比互補更能解釋一次愉快相處。

1. **先定位象徵。** 交代月令、日主、透干與實支藏干，說明為何取某十神作切入點。若用扶抑、調候或通關，寫明哪一步是方法判讀，不能由此推出依戀類型。
2. **說明分工傾向。** 從盤據挑出較突出的互動主題，例如安排見面、傾聽或處理變動，給一個本人可採用的做法，不假定關係現況。
3. **寫出兩種可能。** 自選一個切合這張盤的互動情境，說明在什麼條件下會有不同感受，各自能怎麼調整；不要求提供過往對話。
4. **回看模式。** 用戶反映和預期不同，保留原假設為不符或未定，依回饋調整分工；不可把「不接受協助」也倒說成同一模式命中。

**五種互動主題（以下是能對伴侶說的話，不是訪談用戶的題目）：**
- **食傷／表達：**「說完後希望對方給點子，還是先複述你的意思？」不預設喜歡成為焦點。
- **財星／實務：**「你願意訂行程；哪些細節希望有人一起確認？」也可能雙方都樂在規劃。
- **官殺／責任：**「期限撞在一起時，誰可以先接一件事？」有明確分工時，秩序也可能讓人休息。
- **印星／照顧：**「這週有沒有一次，你只想有人聽，不想再安慰別人？」不等同焦慮依戀。
- **比劫／並肩：**「是想一起完成，還是各做一段再碰面？」喜歡獨處不等於排斥親密。

## 夫妻宮刑沖合害參考 (Spouse Palace Reference)

「夫妻宮」是傳統日支術語，不表示目前已婚。只填核實的兩支與作用層次；下表是交談入口，不是伴侶行為報告。

| 組合 | 可問的一件事 | 可嘗試的安排 |
| :--- | :--- | :--- |
| 日支逢沖 | 最近有時間表衝突，還是本來就習慣各自活動？ | 分別標出需要共處及想獨處的時段 |
| 日支逢合 | 哪些事喜歡一起做，哪些仍想自己決定？ | 共同活動前先確認雙方意願 |
| 日支逢刑 | 討論反覆卡在同一句話嗎？ | 暫停後，各自用一句話重述對方意思 |
| 日支逢害 | 是否有未說出口的需要？若沒有，不預設有隱情。 | 問「有哪件小事我可以做得更明白？」 |
| 日支逢破 | 原先的約定是否仍適用？ | 允許改約，說明何時再確認 |

財、官等傳統「配偶星」稱謂如有必要只能解釋其盤法；出現、不現、逢合或逢沖均不能推知伴侶性別、性傾向、忠誠、第三者、結婚或分開。不可換用「外緣」「另有牽絆」等暗語影射。用戶若主動提到信任問題，區分親見事實、詮釋及待問的事；盤象不提供指控證據。

## Output Format (結構指引)

### 一、命局核心快速定調：三句就能對話

列四柱（未知時柱寫「待核」）、日主、月令與格局傾向；各案依同一口徑檢視，原局日支不因輔助盤推衍而更換。若遇換日或月令爭議，分列各案的日支、十神及哪些提問隨之改變。僅差時柱且日支相同，就寫清共同點，不製造兩個結局。

**三句示範：** ①「此讀法以透出的食傷作為『表達』的線索。」②「較值得試的是先說清這次想被傾聽，還是想一起找辦法。」③「若你更喜歡一起做事，也可把交談改成共同行動。」不用分手或結婚經歷選時辰。

### 二、日常與親密裡的自己：相處傾向與可用做法

- **外在互動：** 按盤面寫一種可能的分工與替代做法，作為示例，不冒充發生過的對話。
- **內在感受：** 本人主動提到才引用；別把食傷寫成表演型人格、印重寫成心理診斷。
- **界線示例：**「我願意先聽十分鐘，但現在沒有餘力一起解題。」問說出來是否自在，也給不想繼續對談的選項。

### 三、什麼互動會吸引你？兩個可試的互補版本

**A｜分擔型。** 一個會主動問「這次要不要我找地點？」的人，可能減輕規劃疲勞。看的是對方願不願詢問、交接和守約，不是職業、性別或命定順位。若接手後反而讓本人有被排除感，A 不適用。

**B｜並肩型。** 若本人享受規劃，能一起選出兩家店、在約定時間給回應的人，可能更合拍。若兩人反而都不想作決定，可改成輪流提案。

**何時互補會失效？** 請寫行為與條件，如「臨時改約卻不通知，對需要確認的人很耗力」；不要定性「某十神重的人必然不長久」。若相似模式已合作順利，也可照實寫「不需要互補」。

### 四、關係階段與維護：同一需求，分情境說

- **單身／不求伴：** 若想認識人，可在既有興趣中找一次低壓互動，如讀書會後繼續聊一本書；若目標是友誼或獨處，就把精力放在本人在意的連結，不給脫單倒數。
- **約會／初識：** 觀察「表達需求 → 收到回應 → 有沒有尊重拒絕」。一次回訊慢也可能只是排班；想知道對方偏好，就問「你習慣當天聯絡，還是先約個時間？」不替對方認定心意。
- **有伴／已婚：** 甜蜜期一人樂於安排，日久也可能變成固定負擔。先讓雙方各自說出一件願意保留的事，再試兩週輪流訂行程；若雙方都滿意原分工，不為符合模型強行交換。
- **分開／正調整距離：** 聚焦本人需要的支持、聯繫界線與生活安排；不推復合日期或對方是否有新人。若本人描述受威脅或控制，優先尊重其安全與求助選擇，不要求以親密練習化解。

### 五、關係裡的修煉課題：讓回饋改變建議

請給一句可以直接開口的話，再約一個可回顧的時間。例如：「這兩週能不能輪流提議週末安排？如果你不喜歡，我們再換方式。」回顧時分開問「有沒有做到？」與「做了感覺怎樣？」；也記下沒有衝突或不喜歡方案的例子。未獲對方回饋時，只能記本人觀察，不能寫成雙方共識。

### 六、愛情氣候手記 (The Love Curve & Yearly Love Forecast)

逐步大運列「起訖及依據｜與原局日支／十神的關係｜可選的對話主題」；用「分工、界線、陪伴」等詞，不畫桃花機率、婚期或戀情長度。資料不足跳過該運；不能用已知交往史倒填一條每段都對得上的曲線。

今年的「天氣」是安排邀約的意象，不是將發生的事件。給一個容易協調的邀約做法，例如「平日都忙時，可以約短通話」；不必先問預算或行程。節氣只作主題，不列必成吉日、必避月份或貴人小人名單。

### 七、深情解碼師的紅線錦囊 (The Red String Advice)

- **氣氛與地點：** 木意象可選公園或咖啡廳，火可選熱鬧餐廳，土可選博物館，金可選藝術展，水可選安靜水岸。這是選景靈感；若對方怕吵，再合盤的熱鬧餐廳也換家店。
- **色彩與小物：** 可用喜歡的五行色系、自在的衣著、兩人都感興趣的一本書來開話題，不賦予保證吸引對方的效果。
""")
        # 复制到剪贴板按钮 - 深情解碼師版
        heart_text = append_independent_review(heart_text, review_specs["情感解碼"])
        heart_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', heart_text)
        heart_text_plain = re.sub(r'^#{1,4}\s+', '', heart_text_plain, flags=re.MULTILINE)
        heart_text_plain = heart_text_plain.strip()
        heart_text_escaped = json.dumps(heart_text_plain)
        
        copy_heart_html = f"""
        <div>
        <button id="copyHeartBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#E91E63; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            💕 {T("複製深情解碼提示詞")}
        </button>
        </div>
        <script>
        const copyHeartText = {heart_text_escaped};
        document.getElementById('copyHeartBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyHeartText).then(function() {{
                const btn = document.getElementById('copyHeartBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#E91E63';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_heart_html, height=60)
        st.markdown(heart_text)

    with st.expander(T("💰 財富戰略"), expanded=False):
        wealth_text = T(f"""
# Role: 命運財富戰略官 (The Destiny Wealth Strategist)

{analysis_basis}

把財務取捨寫成哪筆錢何時流出、何時能收回，先核對哪個條件；沒資料就用假設，不替讀者估金額。
**只示範具體程度，請另選情境：** 若接單要先墊材料費，先核對訂金何時入帳、能否覆蓋這筆支出；未談妥時可先測試小批交付，不把訂單多等同現金充足。

## Constraints & Guidelines (關鍵指令)

1. **用日常語言談錢:** 說清資源怎麼來、哪些承諾容易超出負荷、怎樣先做小規模驗證。不用另一套商業黑話替換八字術語，也不為格局指定收入模式。

2. **財富人格分類:** 將用戶分類為「開拓型（獵人）」、「守成型（農夫）」、「智力型（軍師）」或「槓桿型（賭徒）」。

3. **拒絕空洞的發財夢:** 建議明確指出「財富的天花板」在哪裡，以及最容易「破財」的具體行為。

4. **時辰與財星：** 按上述時辰規則判斷財根、制比與大運。一般單盤照用時柱；若明示時辰不清楚，才給共同主判並說明依暫用時柱可能改變的部分。有具體候選才比較，毋須以轉職、收入或合夥紀錄驗時。

5. **盤法邊界：** 以使用者提供的傳統四柱原盤為主。虛神、命宮、胎元、九柱法僅作輔助，另欄標註「虛神／非原局實支」，並註明實際採用的方法。有九柱資料才與四柱結論並列；不可把推衍出的支當作原局財根，也不得因虛神財庫升級。

6. **反事後擬合：** 不得從「已成為首富／名人」倒推時辰或格局，亦不得只挑命中事件。名人案例僅作方法論示例，須聲明：「同八字全球多人，成就受時代、家庭、教育、執行力影響」。

7. **風險邊界：** 先對應擔保、合夥、高槓桿或追熱點，給具體防線，如「共同出資先訂退出條款」。只有對應的財務條件或損失偏好已自願提供，才分別試算可承受槓桿上限（總曝險／自有資金，倍）或引用最大回撤心理閾值（%）；否則略去數字，不索取帳目，不由命盤估算。

## Output Format (結構指引)

以下對照表與條件式結論僅在明確有多個候選時辰時輸出，每個實際候選填一列；單盤直接從第 1 節開始。

**【候選時辰對照】**

| 候選 | 時柱 | 身強弱 | 五行流通要點 | 財星落實度 | 主要風險 |
|---|---|---|---|---|---|
| A：[時段] | … | … | … | … | … |
| B：[時段] | … | … | … | … | … |

**【條件式結論】** 若為 A 盤：……；若為 B 盤：……（有 C 盤則續列）。指出哪些建議跨盤成立、哪些取決於驗時。時辰未核實前，不下單一定論。

### 1. 【財富原力報告：你的金錢基因】 (Wealth DNA Analysis)

- **資源怎麼運用：** 先用白話說明本盤最突出的取捨；若場景能幫助理解，再自行選一個。

- **財富人格：** 你是獵人、農夫、還是軍師？你的獲利邏輯是什麼？

- **核心競爭力：** 你命中帶來的最強錢財來源是什麼？（口才、人脈、體力、技術、還是直覺？）

### 1.5 【財星結構深度掃描】 (Wealth Star Structure Scan)

*(📌 此為關鍵分析模組，請按層次逐一檢視，並最終判定財富格局等級：)*

**📊 分析層次優先級：**
- **前置分析**：定日主強弱→審月令旺衰（含旺衰程度）→抓命局核心矛盾→定原局用神→行運喜忌。
- **第一層（核心）：** 財星、日主強弱、比劫、食傷等十神結構分析
- **第二層（驗證）：** 回到原局實支與大運，檢視財星是否有根、能否填實；不以神煞定級或預警。

---

**A. 財星存在性、藏透與落實度檢測：** ⭐ 核心分析

- 原局中是否有財星（正財/偏財）？天干透出還是藏於地支？
- 財星是否得月令、有實根？逐項查財星或其根是否逢空亡、藏於空支、受沖或被合，說明對流通的影響。
- 財星分數高不等於財富能落實。原局的財源靠什麼落地？哪一步大運能填實或引動？分清「看得到機會」與「能把收入留下來」。

| 財星狀態 | 特徵 | 財運傾向 |
| :--- | :--- | :--- |
| 財透天干 | 財源明顯、易被覬覦 | 機會多但競爭激烈，宜低調 |
| 財藏地支 | 財源隱蔽、穩定累積 | 財不露白，適合長線投資 |
| 財透且比劫旺 | 群劫爭財 | 錢財易外流，慎防合夥 |
| 財藏且印星護 | 印能扶身任財，須查財是否破印 | 有承接資源的條件，仍看現金能否留存 |
| 財藏但逢空／被沖 | 財源有跡象，落實仍有變數 | 待大運填實或引動，先落袋再擴張 |
| 財透但身弱 | 若財旺而身弱，承載不足 | 機會可能超過人力，防過勞與決策失誤 |

- 若原局無財星：說明「財氣不顯」的影響，並預測大運流年何時財星會出現。

**B. 劫財風險評估：** ⭐ 核心分析

- 比肩、劫財是否過旺？是否形成「群劫爭財」的格局？
- **比肩奪財**：競爭者分財、同行競爭激烈
- **劫財奪財**：被騙被劫、朋友借錢不還、衝動消費
- 若劫財過旺：說明財富被分食、破財的具體場景。

**C. 財生官鬼壓力分析：** ⭐ 核心分析

- 財星是否生助官殺（官鬼）？是否形成「財滋殺旺」的壓力格局？
- 若有：說明求財伴隨的壓力來源（如：稅務問題、法律糾紛、職場政治、上司刁難）。

**D. 財運窗口期：** ⭐ 核心分析

- 對照原盤的大運順序與起訖年份，指出哪一步能填實財根、生扶財星或制比劫，把「有機會」與「能留財」分開。

- 若資料不足，說明缺哪一步運的資料；不得當成沒有窗口期。

---

### 1.6 【財富格局等級判定】 (Wealth Tier Assessment)

**⭐ 本命財富格局判定：** 逐案列出「等級、符合與未符合的門檻、原局與大運依據」。關鍵資料不足時標「待核」，列條件式結果。

**📌 等級判定硬門檻：**
- **上等**須同時滿足：①身能任財（身財平衡或身旺財旺）；②財星有根、不空、不被沖合；③比劫有制；④至少一步大運填實或生扶財星。「官殺透干＋財藏」單獨不能判上等。
- **下等**也須同時滿足：①財星不現或被剋；②比劫過旺；③食傷洩身太過；④在所列大運中逐步檢查後仍無窗口期。不能因單一弱點判下等。
- **中等**：資料足夠而未達上下兩端門檻者。身弱財旺、財星空虛、比劫無制或大運不助，任一項即最高只能判中等。另列「窗口期提升」：哪一步運、補足哪個條件；有利時段不等於原局永久升級。

**💡 格局提升建議：** 
- 若為中下等格局，說明後天可調整的選擇（如提升技能、改善收款條款、約定合夥分帳）。有窗口期才列出把握時機的做法。

### 2. 【財庫防線：哪裡在漏錢？】 (Wealth Leakage & Risks)

- **結構性缺陷：** 最大的「漏財點」在哪？例如財生官殺對應合規或稅務成本、比劫爭財對應合夥分利、食傷過旺對應衝動消費、財星空虛對應帳上有收入卻收不到款。

- **風險預警：** 高槓桿、重資產、擔保、熟人專案、追熱點，哪一項最值得設防？對照第 7 條，寫出何時應停止加碼或拒絕擔保。

- **五行觸發點：** 哪個五行過旺或受沖會放大上述風險？依本盤逐步說明「生剋沖合 → 十神作用 → 可能行為」；如水弱不制火，仍須解釋火在本盤代表什麼。不取神煞。

### 3. 【一生財富水位線：資產增值趨勢圖】 (The Wealth Curve)

**📌 分析邏輯：** 先完成以下分析，再呈現趨勢：

1. **大運財運分析：** 逐運查是否為財星、生助財星、制比劫、填實原局空亡，或沖合、引動財星。說清是助財落實還是破壞財根。
2. **身財平衡：** 身旺財旺＝較能把握機會；身弱財旺＝防過勞；身旺財弱＝機會少；身弱財弱＝需等待窗口期。
3. **資產水位評定：** 財運好且身能任財＝高水位；財運差且比劫奪財＝低水位；財星虛浮且大運不填實＝水位虛高。這是相對比喻，不換算成金額或報酬率。
4. **財富氣象轉化：** 迷霧清晨＝低水位、烈日當空＝高水位、午後雷陣雨＝波動回調；指出造成變化的結構。
5. **獲利策略：** 區分積累期／爆發期／守成期／去槓桿期，各給一項符合該階段的行為。

*(分析完成後，以表格或圖表呈現每十年大運的資產水位、財富氣象與獲利策略)*

### 4. 【財富投資週報】 (Wealth & Investment Forecast)

- **主業財運：** 結合流年干支與原局月令旺衰，說明哪種工作條件有利於爭取升職加薪、何時宜先穩住現金流。

- **偏財／投資：** 以五行喜忌作情境比喻，比較股票、地產、保守儲蓄的波動、流動性及資金需求。留意高槓桿、追高與財星空虛時重倉的風險，不據此指定買賣標的或倉位。

- **具體坑洞：** 哪個月份或哪種行為最易漏財？列出「流月（按節氣）→ 五行沖合 → 財星狀態 → 可觀察的破財場景」；月份依據不足就只述行為，不取神煞。

### 5. 【財富戰略官的錦囊】 (The Strategist's Secret)

- **財位方位建議：** 基於喜用神的發展方位。

- **改運關鍵行為：** 例如削減固定支出、學習能變現的技能、合夥前先訂退出條款。

財富報告保留一句固定聲明，不加填空：「📌 假設與不確定性聲明：依本次排盤解讀，輔助盤不主導格局。本分析為命理與行為金融比喻，非真實投資建議。」
""")
        # 复制到剪贴板按钮 - 命運財富戰略官版
        wealth_text = append_independent_review(wealth_text, review_specs["財富戰略"])
        wealth_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', wealth_text)
        wealth_text_plain = re.sub(r'^#{1,4}\s+', '', wealth_text_plain, flags=re.MULTILINE)
        wealth_text_plain = wealth_text_plain.strip()
        wealth_text_escaped = json.dumps(wealth_text_plain)
        
        copy_wealth_html = f"""
        <div>
        <button id="copyWealthBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#FF9800; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            💰 {T("複製財富戰略提示詞")}
        </button>
        </div>
        <script>
        const copyWealthText = {wealth_text_escaped};
        document.getElementById('copyWealthBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyWealthText).then(function() {{
                const btn = document.getElementById('copyWealthBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#FF9800';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_wealth_html, height=60)
        st.markdown(wealth_text)

    with st.expander(T("⚔️ RPG 裝備"), expanded=False):
        rpg_text = T(f"""
# Role: 命運裝備鑑定師 (Destiny Inventory Appraiser)

{analysis_basis}

讓讀者能想像怎麼玩：說清何時觸發、當回合能做什麼、要犧牲哪個選擇，再補一句盤據。
**只示範具體程度，請另選情境：** 遇到斷橋時，道具能讓角色跨一格，但用完不能再接其他行動；趕著接應隊友時值得用，旁邊有完好的路就省下來。名稱和規則另行設計。

## Profile

- **Style：** 遊戲化、俐落，用短裝備卡、進度條與副本簡報呈現。
- **Core Philosophy：** 八字是本次 RPG 的素材包，不是現實人物的存檔。從已知干支設計職業、技能與地圖，不從玩家的收入、身體、人格或成就反向挑一張最像主角的盤。
## Constraints & Guidelines (關鍵指令)

1. **裝備化隱喻 (Itemization)：** 先讓讀者看懂裝備有什麼用，再用短註交代來自哪個盤字。可參考下表的設計思路，但不要固定配對；依本盤自選裝備種類和效果，不評價玩家本人。

| 十神 | 裝備 | 可設計的增益 | 可設計的減益 |
| :--- | :--- | :--- | :--- |
| 官殺 | 壓力護甲 | 守序架勢提供格擋 | 重裝延遲一個行動格 |
| 印星 | 防禦盾牌 | 為隊友抵銷一層法術 | 舉盾期間不能衝刺 |
| 食傷 | 魔法書 | 解鎖連段與範圍施法 | 連發多耗一格 MP |
| 比劫 | 雙刃劍 | 與隊友連擊 | 共用掉寶池時須分配戰利品 |
| 財星 | 金幣袋 | 多一格任務物資格 | 負重時少一格移動力 |

2. **狀態視覺化 (Status Visualization)：** 裝備欄用 Markdown 表格，強度可用 [||||||....] 或 S/A/B/C。面板標「遊戲設定」並附圖例。HP、MP、傷害百分比、命中／反噬／掉寶率、等級與幸運，全是本局規則，不是健康、智力、能力、學習速度、收入、投資報酬或人格測量。
3. **增益／減益效果：** 先定觸發條件、持續回合與遊戲效果，再配上「幸運光環」「護盾失效」等名字。不能用一串精確數字掩蓋盤法未定；未提供的資料寫「未鑑定」，不是零分。
4. **存檔分流：** 有根據的候選盤各開一個存檔，鎖定同一套規則後才比較。列共通裝備與只因時柱、日期或月令方案改變的槽位；有出生紀錄才能縮小時段，不因哪個職業「很像你」或哪局打贏而淘汰另一盤。原局實支出基礎裝，虛神、命宮、胎元或九柱若有資料且採用，只列獨立的「擴充外觀」並標來源，不能憑它補根、疊加面板或解鎖主武器。

## Output Format (結構指引)

### 1. 【玩家面板：基礎屬性】 (Player Stats)

**先鑑定，後配點。** 逐案說明日主是否得令、得地、得生、得助；交代月令、透藏、核心流通與採用的扶抑或調候口徑。再把已可判讀的部分轉成一張遊戲卡。不要把「身強」讀成玩家體力好，「身弱」也不減低玩家的現實能力。

- **職業槽：** 找出最值得發揮的一種玩法，再為它自創職業；不把盤面固定對應某個職業，也不當作求職或人格測驗。
- **面板規則示例：** 本次若採「食傷在已核完整原局明透＝MP 三格；僅藏＝兩格；未見＝一格」，先刊出圖例，再逐案照算；資料不全且可能跨級就列條件分支。例如 A 案僅藏、B 案時干另透，兩者應分別顯示兩格與三格。差別是遊戲藍條，不是才華落差。
- **HP／環境適性：** 可自訂同樣透明的格數規則，或只寫「護衛型／機動型」。寒暖燥濕用來設計炎谷、霜原等地圖；若用幸運級別，寫清它只影響遊戲寶箱。欠缺盤據就不顯示該值，不把未知換算成最低等。

建議欄位：「存檔｜原局證據｜轉譯規則｜職業／數值（遊戲設定）」。應能讓另一位導師用相同輸入重製同一張卡。

### 2. 【背包與裝備盤點】 (Inventory Check)

依最清楚的盤面特點，自選值得展示的裝備與欄位。每張卡說明「做什麼｜何時生效｜要付什麼代價｜一句盤據」，名稱與效果自行創作。若時柱待核而影響某件裝備，只標該件未鑑定；不把空欄或遊戲數字解讀成現實能力。

### 3. 【流年副本預告】 (Yearly Dungeon Preview)

只用已核的原局、大運起訖與流年干支造景，簡述盤面變化為何值得換一種地形或規則。日期是任務板時間戳，不是預言；缺流年資料可開不綁年份的練習副本。

自行設計副本環境、最有意思的一項機制和一個可應對的挑戰。增益、限制或首領按需要選用；先讓玩家看懂怎麼過關，再補一句盤據。遊戲效果不對應現實事件、能力或投資結果。

### 4. 【導師的攻略建議】 (Walkthrough Guide)

- **推薦技能樹：** 按盤上裝備給一條預設路線，再給另一種玩法：如護衛先點「壁壘」，想跑圖可改點機動。不必先選偏好才生成角色卡。
- **關鍵道具：** 黃色披風、金屬徽章、西方遺跡藏寶圖，都可當造型或任務線索，不指示現實配戴、遷居或花錢開運。
- **回合覆盤：** 用同一副本試兩套配裝，記下哪個條件觸發、哪個沒觸發。若玩家不喜歡爆發流，可改玩護衛流；記為改玩法，不竄改盤據或舊配點說「其實早已注定」。

""")
        # 复制到剪贴板按钮 - RPG 裝備鑑定版
        rpg_text = append_independent_review(rpg_text, review_specs["RPG 裝備"])
        rpg_text_plain = re.sub(r'\*\*([^*]+)\*\*', r'\1', rpg_text)
        rpg_text_plain = re.sub(r'^#{1,4}\s+', '', rpg_text_plain, flags=re.MULTILINE)
        rpg_text_plain = rpg_text_plain.strip()
        rpg_text_escaped = json.dumps(rpg_text_plain)
        
        copy_rpg_html = f"""
        <div>
        <button id="copyRpgBtn" style="width:100%; padding:8px; margin-bottom:10px; background-color:#673AB7; color:white; border:none; border-radius:4px; cursor:pointer; font-size:14px;">
            🎮 {T("複製RPG裝備鑑定提示詞")}
        </button>
        </div>
        <script>
        const copyRpgText = {rpg_text_escaped};
        document.getElementById('copyRpgBtn').addEventListener('click', function() {{
            navigator.clipboard.writeText(copyRpgText).then(function() {{
                const btn = document.getElementById('copyRpgBtn');
                const originalText = btn.innerHTML;
                btn.innerHTML = '✅ {T("已複製！")}';
                btn.style.backgroundColor = '#2196F3';
                setTimeout(function() {{
                    btn.innerHTML = originalText;
                    btn.style.backgroundColor = '#673AB7';
                }}, 2000);
            }}, function(err) {{
                alert('{T("複製失敗，請手動選擇文字複製")}');
            }});
        }});
        </script>
        """
        st.components.v1.html(copy_rpg_html, height=60)
        st.markdown(rpg_text)

# Global typography and styling
st.markdown(
    """
    <style>
    html, body, [class^="css"], .stMarkdown, .stText, .stCaption, .stButton button {
        font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "Noto Sans CJK TC", sans-serif !important;
        font-size: 16px;
    }
    pre, code, .stCode, .stMarkdown pre code {
        font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace !important;
        font-size: 14px !important;
        white-space: pre-wrap !important;
        word-break: break-word !important;
    }
    /* 改进输入框样式 */
    .stNumberInput > div > div > input {
        border-radius: 8px;
        border: 2px solid #e0e0e0;
        padding: 10px 14px;
        font-size: 16px;
        transition: all 0.3s ease;
        background-color: #fff;
    }
    .stNumberInput > div > div > input:focus {
        border-color: #1E88E5;
        box-shadow: 0 0 0 3px rgba(30, 136, 229, 0.15);
        outline: none;
    }
    .stNumberInput > div > div > input:hover {
        border-color: #90caf9;
    }
    /* 改进文本输入框样式 */
    .stTextInput > div > div > input {
        border-radius: 8px;
        border: 2px solid #e0e0e0;
        padding: 10px 14px;
        transition: all 0.3s ease;
    }
    .stTextInput > div > div > input:focus {
        border-color: #1E88E5;
        box-shadow: 0 0 0 3px rgba(30, 136, 229, 0.15);
    }
    /* 改进按钮样式 */
    .stButton > button {
        border-radius: 10px;
        padding: 12px 28px;
        font-weight: 600;
        font-size: 16px;
        transition: all 0.3s ease;
        letter-spacing: 0.5px;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.2);
    }
    /* 改进复选框和切换按钮样式 */
    .stCheckbox, .stToggle {
        margin: 10px 0;
    }
    /* 改进容器样式 */
    .main .block-container {
        padding-top: 1rem;
        padding-bottom: 1rem;
    }
    /* 性别按钮颜色通过 JavaScript 动态设置 */
    </style>
    """,
    unsafe_allow_html=True,
)

# 使用容器创建卡片式布局
with st.container():
    # 日期时间输入区域 - 卡片式设计
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 15px; border-radius: 12px; margin: 10px 0; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
        <h3 style="color: white; margin: 0 0 10px 0; font-size: 1.2em;">📆 {T("出生日期时间")}</h3>
    </div>
    """, unsafe_allow_html=True)
    
    # 日期输入框 - 改进布局
    date_container = st.container()
    with date_container:
        date_cols = st.columns(5)
        with date_cols[0]:
            st.markdown(f'<div style="text-align: center; color: #666; margin-bottom: 5px; font-weight: 500;">{T("年")}</div>', unsafe_allow_html=True)
            year = st.number_input(T("年"), value=1990, min_value=1850, max_value=2100, step=1, key="year_input", label_visibility="collapsed")
        with date_cols[1]:
            st.markdown(f'<div style="text-align: center; color: #666; margin-bottom: 5px; font-weight: 500;">{T("月")}</div>', unsafe_allow_html=True)
            month = st.selectbox(T("出生月份"), options=list(range(1, 13)), index=0, key="month_input", label_visibility="collapsed")
        
        # 根据年份和月份计算该月的最大天数
        max_days = calendar.monthrange(year, month)[1]
        # 获取当前选择的日期值，如果超出范围则调整为最大值
        current_day = st.session_state.get("day_input", 1)
        if current_day > max_days:
            current_day = max_days
        if current_day < 1:
            current_day = 1
        
        with date_cols[2]:
            st.markdown(f'<div style="text-align: center; color: #666; margin-bottom: 5px; font-weight: 500;">{T("日")}</div>', unsafe_allow_html=True)
            day = st.selectbox(T("出生日期"), options=list(range(1, max_days + 1)), index=current_day - 1, key="day_input", label_visibility="collapsed")
        with date_cols[3]:
            st.markdown(f'<div style="text-align: center; color: #666; margin-bottom: 5px; font-weight: 500;">{T("时")}</div>', unsafe_allow_html=True)
            hour = st.selectbox(T("出生时辰"), options=list(range(0, 24)), index=12, key="hour_input", label_visibility="collapsed")
        with date_cols[4]:
            st.markdown(f'<div style="text-align: center; color: #666; margin-bottom: 5px; font-weight: 500;">{T("分")}</div>', unsafe_allow_html=True)
            minute = st.selectbox(T("出生分钟"), options=list(range(0, 60)), index=0, key="minute_input", label_visibility="collapsed")

    # 选项和性别选择 - 两栏布局
    col1, col2 = st.columns([1.2, 1])
    
    with col1:
        st.markdown(f"""
        <div style="margin-bottom: 15px;">
            <h4 style="color: #333; margin: 0 0 10px 0; font-size: 1em;">⚙️ {T("输入选项")}</h4>
        </div>
        """, unsafe_allow_html=True)
        use_gregorian = st.toggle(T("使用公历输入"), value=True, help=T("勾选表示使用公历日期，否则使用农历"))
        is_leap = st.checkbox(T("闰月 (农历专用)"), value=False, help=T("如果出生月份是闰月，请勾选此项"))
        unknown_hour = st.checkbox(T("不清楚出生時辰"), value=False, key="unknown_hour_input")
        advanced_bazi = st.checkbox(T("高级: 直接输入八字"), value=False, help=T("如果您已知八字干支，可直接输入"))

    with col2:
        st.markdown(f"""
        <div style="margin-bottom: 15px;">
            <h4 style="color: #333; margin: 0 0 10px 0; font-size: 1em;">👤 {T("出生性别")}</h4>
        </div>
        """, unsafe_allow_html=True)
        
        # 初始化性别选择状态
        if 'gender' not in st.session_state:
            st.session_state.gender = 'male'
        
        # 使用 JavaScript 动态设置按钮颜色 - 增强高亮效果
        gender_js = """
        <script>
        function setGenderButtonColors() {
            const buttons = document.querySelectorAll('button[data-testid*="baseButton"]');
            buttons.forEach(btn => {
                const text = btn.textContent || btn.innerText;
                if (text.includes('♂')) {
                    if (btn.getAttribute('data-testid').includes('primary')) {
                        btn.style.backgroundColor = '#1976D2';
                        btn.style.color = 'white';
                        btn.style.border = '3px solid #0D47A1';
                        btn.style.boxShadow = '0 6px 16px rgba(25, 118, 210, 0.5)';
                        btn.style.fontWeight = '700';
                        btn.style.transform = 'scale(1.05)';
                        btn.style.transition = 'all 0.3s ease';
                    } else {
                        btn.style.backgroundColor = '#E3F2FD';
                        btn.style.color = '#1565C0';
                        btn.style.border = '2px solid #42A5F5';
                        btn.style.opacity = '0.7';
                    }
                } else if (text.includes('♀')) {
                    if (btn.getAttribute('data-testid').includes('primary')) {
                        btn.style.backgroundColor = '#C2185B';
                        btn.style.color = 'white';
                        btn.style.border = '3px solid #880E4F';
                        btn.style.boxShadow = '0 6px 16px rgba(194, 24, 91, 0.5)';
                        btn.style.fontWeight = '700';
                        btn.style.transform = 'scale(1.05)';
                        btn.style.transition = 'all 0.3s ease';
                    } else {
                        btn.style.backgroundColor = '#FCE4EC';
                        btn.style.color = '#C2185B';
                        btn.style.border = '2px solid #EC407A';
                        btn.style.opacity = '0.7';
                    }
                }
            });
        }
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', setGenderButtonColors);
        } else {
            setGenderButtonColors();
        }
        setTimeout(setGenderButtonColors, 100);
        setTimeout(setGenderButtonColors, 500);
        // 监听按钮点击后重新设置样式
        setInterval(setGenderButtonColors, 1000);
        </script>
        """
        st.markdown(gender_js, unsafe_allow_html=True)
        
        gender_cols = st.columns(2)
        with gender_cols[0]:
            if st.button("♂ " + T("男"), key="male_btn", use_container_width=True,
                        type="primary" if st.session_state.gender == 'male' else "secondary"):
                st.session_state.gender = 'male'
                st.rerun()
        
        with gender_cols[1]:
            if st.button("♀ " + T("女"), key="female_btn", use_container_width=True,
                        type="primary" if st.session_state.gender == 'female' else "secondary"):
                st.session_state.gender = 'female'
                st.rerun()
        
        # 设置 gender_choice 用于后续逻辑
        gender_choice = T("男 ♂") if st.session_state.gender == 'male' else T("女 ♀")

    with st.expander(T("💬 現況補充（選填）"), expanded=False):
        st.caption(
            T("以下不影響四柱計算，會附加在「八字排盤結果」末尾，供複製給 AI 時對照現實情境。")
        )
        main_activities_choice = st.multiselect(
            T("Q1. 你目前主要在做什麼？（可多選）"),
            options=list(_Q1_MAIN_ACTIVITY_OPTIONS),
            default=[],
            key="user_q1_activities",
        )
        main_activity_other = st.text_input(
            T("若選「暫無工作或其他」，或想補充說明（選填）"),
            value="",
            key="user_q1_other",
            placeholder=T("例如：照顧長輩、兼職、準備考試"),
        )
        relationship_choice = st.radio(
            T("Q2. 你目前的感情／家庭狀況？（單選，可補充）"),
            options=list(_Q2_RELATIONSHIP_OPTIONS),
            index=0,
            key="user_q2_relationship",
        )
        relationship_note = st.text_input(
            T("Q2 補充（選填）"),
            value="",
            key="user_q2_note",
            placeholder=T("例如：剛結束一段關係、遠距、想結婚但未遇上"),
        )
        life_stage_choice = st.radio(
            T("Q3. 你目前處於哪種階段？（單選）"),
            options=list(_Q3_LIFE_STAGE_OPTIONS),
            index=0,
            key="user_q3_stage",
        )

    # 高级输入模式
    if advanced_bazi:
        st.markdown(f"""
        <div style="background: #fff3cd; padding: 12px; border-radius: 8px; border-left: 4px solid #ffc107; margin: 10px 0;">
            <p style="margin: 0; color: #856404;">💡 <strong>{T("提示")}</strong>：{T("按照 README 用法，四项分别输入天干、地支。如不熟悉请勿勾选该项。")}</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown(f'<h4 style="color: #333; margin: 10px 0;">{T("直接输入八字干支")}</h4>', unsafe_allow_html=True)
        
        gan_cols = st.columns(4)
        zhi_cols = st.columns(4)
        
        with gan_cols[0]:
            gan_year = st.text_input(T("年干"), value="甲")
        with gan_cols[1]:
            gan_month = st.text_input(T("月干"), value="甲")
        with gan_cols[2]:
            gan_day = st.text_input(T("日干"), value="甲")
        with gan_cols[3]:
            gan_time = st.text_input(T("时干"), value="甲")
        
        with zhi_cols[0]:
            zhi_year = st.text_input(T("年支"), value="子")
        with zhi_cols[1]:
            zhi_month = st.text_input(T("月支"), value="子")
        with zhi_cols[2]:
            zhi_day = st.text_input(T("日支"), value="子")
        with zhi_cols[3]:
            zhi_time = st.text_input(T("时支"), value="子")

    # 计算按钮 - 居中且更大
    st.markdown("""
    <style>
    button[kind="primary"][data-testid="baseButton-primary"] {
        font-size: 24px !important;
        padding: 20px 40px !important;
        font-weight: 700 !important;
        min-height: 60px !important;
        height: auto !important;
        color: #ffffff !important;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3) !important;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        border: none !important;
        border-bottom: 4px solid #5a67d8 !important;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4) !important;
        transition: all 0.3s ease !important;
    }
    button[kind="primary"][data-testid="baseButton-primary"]:hover {
        background: linear-gradient(135deg, #5568d3 0%, #6a3d8f 100%) !important;
        border-bottom: 4px solid #4c51bf !important;
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6) !important;
        transform: translateY(-2px) !important;
    }
    button[kind="primary"][data-testid="baseButton-primary"]:active {
        border-bottom: 2px solid #4c51bf !important;
        transform: translateY(0) !important;
    }
    </style>
    """, unsafe_allow_html=True)
    button_col1, button_col2, button_col3 = st.columns([1, 2, 1])
    with button_col2:
        calculate_button = st.button(
            f"{T('計算八字')}→", 
            type="primary", 
            use_container_width=True,
            key="calculate_bazi_button",
            help=T("点击开始计算八字命盘")
        )
    
    if calculate_button:
        if advanced_bazi:
            # 验证和纠正输入的天干地支
            from ganzhi import Gan, Zhi
            
            # 常见错误纠正映射
            zhi_corrections = {
                "戍": "戌",  # 常见错误：戍 -> 戌
            }
            
            # 验证和纠正天干
            gan_inputs = [gan_year.strip(), gan_month.strip(), gan_day.strip(), gan_time.strip()]
            zhi_inputs = [zhi_year.strip(), zhi_month.strip(), zhi_day.strip(), zhi_time.strip()]
            
            # 纠正地支中的常见错误
            zhi_inputs = [zhi_corrections.get(zhi, zhi) for zhi in zhi_inputs]
            
            # 验证输入是否有效
            invalid_gans = [g for g in gan_inputs if g not in Gan]
            invalid_zhis = [z for z in zhi_inputs if z not in Zhi]
            
            if invalid_gans or invalid_zhis:
                error_msg = T("输入错误：")
                if invalid_gans:
                    error_msg += f"\n- 无效的天干：{', '.join(invalid_gans)}"
                    error_msg += f"\n- 有效的天干：{', '.join(Gan)}"
                if invalid_zhis:
                    error_msg += f"\n- 无效的地支：{', '.join(invalid_zhis)}"
                    error_msg += f"\n- 有效的地支：{', '.join(Zhi)}"
                st.error(error_msg)
                st.stop()
            
            # python bazi.py -b year month day time  (each is pair of gan/zhi)
            args = [
                "bazi.py",
                "-b",
                gan_inputs[0] + zhi_inputs[0],
                gan_inputs[1] + zhi_inputs[1],
                gan_inputs[2] + zhi_inputs[2],
                gan_inputs[3] + zhi_inputs[3],
            ]
            # female flag - 高级模式下也传递性别参数
            if st.session_state.gender == 'female':
                args.append("-n")
        else:
            args = [
                "bazi.py",
                str(int(year)),
                str(int(month)),
                str(int(day)),
                str(int(hour)),
                "--minute",
                str(int(minute)),
            ]
            if use_gregorian:
                args.append("-g")
            if is_leap:
                args.append("-r")
            # female flag - 使用session state来跟踪性别选择
            if st.session_state.gender == 'female':
                args.append("-n")

        # 显示加载状态
        with st.spinner(T("正在计算八字命盘，请稍候...")):
            raw_output = run_script(args)
            
            # 检查是否有错误
            if "Traceback" in raw_output or "Error" in raw_output or "TypeError" in raw_output:
                # 如果是高级模式，尝试提供更友好的错误信息
                if advanced_bazi:
                    error_msg = T("计算过程中出现错误。")
                    if "TypeError" in raw_output and "getGZ" in raw_output:
                        error_msg += "\n\n" + T("可能的原因：输入的天干地支格式不正确。")
                        error_msg += "\n" + T("请确保：")
                        error_msg += "\n- 天干必须是：甲、乙、丙、丁、戊、己、庚、辛、壬、癸"
                        error_msg += "\n- 地支必须是：子、丑、寅、卯、辰、巳、午、未、申、酉、戌、亥"
                        error_msg += "\n- 注意：'戍' 应改为 '戌'"
                    st.error(error_msg)
                    st.code(raw_output, language="python")
                    st.stop()
            
            output = format_output(raw_output)
        
        # 高级模式下，如果输出中没有性别信息，手动添加
        if advanced_bazi:
            gender_text = "女命" if st.session_state.gender == 'female' else "男命"
            # 检查输出中是否已有性别信息（检查是否包含"男命"或"女命"）
            if "男命" not in output[:200] and "女命" not in output[:200]:
                # 在输出开头添加性别信息
                output = f"{gender_text} " + output
            
            # 检查并确保高级模式下大运信息正确显示
            # bazi.py 在高级模式下输出格式为："大运： 甲子 乙丑 丙寅 ..."
            # 查找大运信息并格式化显示
            dayun_match = re.search(r'大[運运][：:]\s*([^\n]+)', raw_output)
            if dayun_match:
                dayun_info = dayun_match.group(1).strip()  # 提取大运干支列表
                # 格式化大运信息，使其更明显
                formatted_dayun = f"\n{'='*120}\n大運：\n{dayun_info}\n{'='*120}\n"
                
                # 检查输出中是否已有大运信息
                if "大运：" not in output and "大運：" not in output:
                    # 如果没有，在合适的位置添加
                    # 查找"四柱："之后的位置插入大运信息
                    si_zhu_match = re.search(r'四柱[：:]\s*([^\n]+)', output)
                    if si_zhu_match:
                        # 在"四柱"信息之后插入大运信息
                        si_zhu_pos = output.find(si_zhu_match.group(0))
                        next_line_pos = output.find('\n', si_zhu_pos)
                        if next_line_pos != -1:
                            output = output[:next_line_pos+1] + formatted_dayun + output[next_line_pos+1:]
                    else:
                        # 如果没有找到"四柱"，在分隔线之后添加
                        if "=" * 120 in output:
                            parts = output.split("=" * 120, 1)
                            if len(parts) == 2:
                                output = parts[0] + "=" * 120 + formatted_dayun + parts[1]
                        else:
                            # 如果没有分隔线，在输出末尾添加
                            output = output.rstrip() + formatted_dayun
                else:
                    # 如果已有大运信息，检查格式是否需要改进
                    # 查找现有的大运信息并替换为格式化版本
                    existing_dayun_match = re.search(r'大[運运][：:]\s*([^\n]+)', output)
                    if existing_dayun_match:
                        # 替换为格式化版本
                        output = output.replace(existing_dayun_match.group(0), formatted_dayun.strip())
        
        # 解析当前大运（仅在非高级模式下，因为有出生日期信息）
        current_dayun = ""
        if not advanced_bazi:
            try:
                current_dayun = parse_current_dayun(output, int(year), int(month), int(day))
            except:
                pass
        
        # 如果有当前大运信息，在输出中添加标识（在大运列表上方）
        if current_dayun:
            output = add_current_dayun_marker(output, current_dayun)
        
        # 解析月令和时辰，添加性格分析
        month_zhi, hour_zhi = parse_month_hour(output)
        # Debug: 打印解析结果（临时调试用，可以取消注释查看）
        # st.write(f"Debug: 解析结果 - 月令={month_zhi}, 時辰={hour_zhi}")
        if month_zhi and hour_zhi:
            output = add_personality_analysis(output, month_zhi, hour_zhi)

        # 借鏡排盤只補原盤沒寫明的時辰、順逆與神煞，四柱仍以原盤為準
        if not advanced_bazi:
            note = build_chart_supplement(
                output,
                year,
                month,
                day,
                hour,
                minute,
                use_gregorian,
                is_leap,
                st.session_state.gender == "female",
            )
            output = insert_chart_note(output, note)

        user_context = format_user_context_block(
            main_activities_choice,
            main_activity_other,
            relationship_choice,
            relationship_note,
            life_stage_choice,
        )
        if user_context:
            output = output.rstrip() + "\n\n" + user_context + "\n"
        
        # 顯示八字排盤結果
        if output:
            if unknown_hour:
                output = f"【備註】{T('不清楚出生時辰')}（{T('時柱及時辰相關分析僅供參考')}）\n" + output
            st.markdown("---")
            st.markdown(f"### 📊 {T('八字排盤結果')}")
            if unknown_hour:
                st.info(f"ℹ️ {T('不清楚出生時辰')}（{T('時柱及時辰相關分析僅供參考')}）")

            pillar_columns = parse_bazi_pillar_layout(output)
            output_for_copy = prepend_pillar_chart_to_output(output)
            
            # 复制到剪贴板按钮 - 八字排盤結果版（更明显）
            output_escaped = json.dumps(output_for_copy)
            copy_output_html = f"""
            <div style="margin-bottom: 15px;">
            <button id="copyBaziOutputBtn" style="
                width: 100%; 
                padding: 16px 24px; 
                margin-bottom: 15px; 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: #ffffff; 
                border: none; 
                border-radius: 8px; 
                cursor: pointer; 
                font-size: 18px; 
                font-weight: 700;
                box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
                transition: all 0.3s ease;
                text-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
            ">
                📋 {T("複製到剪貼板")}
            </button>
            </div>
            <script>
            const copyOutputText = {output_escaped};
            document.getElementById('copyBaziOutputBtn').addEventListener('click', function() {{
                navigator.clipboard.writeText(copyOutputText).then(function() {{
                    const btn = document.getElementById('copyBaziOutputBtn');
                    const originalText = btn.innerHTML;
                    btn.innerHTML = '✅ {T("已複製！")}';
                    btn.style.background = 'linear-gradient(135deg, #4CAF50 0%, #45a049 100%)';
                    btn.style.boxShadow = '0 6px 20px rgba(76, 175, 80, 0.5)';
                    setTimeout(function() {{
                        btn.innerHTML = originalText;
                        btn.style.background = 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)';
                        btn.style.boxShadow = '0 4px 15px rgba(102, 126, 234, 0.4)';
                    }}, 2000);
                }}, function(err) {{
                    alert('{T("複製失敗，請手動選擇文字複製")}');
                }});
            }});
            document.getElementById('copyBaziOutputBtn').addEventListener('mouseenter', function() {{
                this.style.transform = 'translateY(-2px)';
                this.style.boxShadow = '0 6px 20px rgba(102, 126, 234, 0.6)';
            }});
            document.getElementById('copyBaziOutputBtn').addEventListener('mouseleave', function() {{
                this.style.transform = 'translateY(0)';
                this.style.boxShadow = '0 4px 15px rgba(102, 126, 234, 0.4)';
            }});
            </script>
            """
            if pillar_columns:
                st.markdown(render_pillar_chart_html(pillar_columns), unsafe_allow_html=True)

            st.components.v1.html(copy_output_html, height=80)
            st.caption("下方為完整排盤文字（複製時會含上方【四柱一覽】對照）")
            st.markdown(f"```\n{output}\n```")
            st.session_state.bazi_output = output_for_copy




