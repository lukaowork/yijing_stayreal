import json
from pathlib import Path
from typing import Dict, Any, Optional, Tuple


class IChingCalculator:
    """
    yijing_stayreal 核心計算引擎
    負責將三組數字轉換為本卦、動爻與變卦，並對接 hexagrams.json 資料庫。
    """

    def __init__(self, db_path: str = "hexagrams.json"):
        self.db_path = Path(db_path)
        self.data = self._load_db()
        self.trigram_map = self.data["_meta"]["trigram_map"]
        self.hexagrams = self.data["hexagrams"]

        # 建立反查表：用 3 爻的 tuple (bottom -> top) 反查先天八卦數
        # 例如 (1, 1, 1) -> 1 (乾)
        self.lines_to_trigram = {
            tuple(info["lines"]): int(num)
            for num, info in self.trigram_map.items()
        }

    def _load_db(self) -> Dict[str, Any]:
        if not self.db_path.exists():
            raise FileNotFoundError(f"找不到資料庫檔案：{self.db_path}")
        with open(self.db_path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _validate_numbers(num_upper: int, num_lower: int, num_moving: int) -> None:
        """檢核輸入是否為正整數"""
        for label, val in [
            ("上卦數字", num_upper),
            ("下卦數字", num_lower),
            ("動爻數字", num_moving),
        ]:
            if not isinstance(val, int) or val <= 0:
                raise ValueError(f"{label} 必須是正整數，目前輸入為：{val}")

    @staticmethod
    def _mod_or_max(num: int, divisor: int) -> int:
        """餘數為 0 時自動轉為除數本身（例如 %8 得 0 -> 8 坤卦；%6 得 0 -> 6 上爻）"""
        rem = num % divisor
        return divisor if rem == 0 else rem

    def _lines_to_hex_key(self, lines: list[int]) -> Tuple[int, int, str]:
        """將由下往上的 6 爻陣列轉回 (upper_trigram, lower_trigram, 'upper_lower')"""
        lower_lines = tuple(lines[0:3])  # index 0, 1, 2 為下卦（初、二、三爻）
        upper_lines = tuple(lines[3:6])  # index 3, 4, 5 為上卦（四、五、上爻）

        lower_num = self.lines_to_trigram[lower_lines]
        upper_num = self.lines_to_trigram[upper_lines]
        return upper_num, lower_num, f"{upper_num}_{lower_num}"

    def _get_hexagram_info(self, upper: int, lower: int) -> Optional[Dict[str, Any]]:
        """查詢 hexagrams.json；若尚未收錄該卦，回傳基本結構避免程式崩潰"""
        key = f"{upper}_{lower}"
        if key in self.hexagrams:
            return self.hexagrams[key]

        # 尚未擴充到完整 64 卦時的溫柔 fallback
        upper_info = self.trigram_map[str(upper)]
        lower_info = self.trigram_map[str(lower)]
        return {
            "number": None,
            "name": f"{upper_info['nature']}{lower_info['nature']}（待擴充：{upper_info['name']}上{lower_info['name']}下）",
            "short_name": f"{upper_info['name']}{lower_info['name']}",
            "symbol": f"{upper_info['symbol']}{lower_info['symbol']}",
            "upper_trigram": upper,
            "lower_trigram": lower,
            "lines": lower_info["lines"] + upper_info["lines"],
            "judgement": "此卦尚未收錄進 hexagrams.json，可先對照先天八卦象義或稍後補上資料。",
            "summary": "資料庫持續擴充中。",
            "decision_keywords": [],
            "lines_detail": {},
            "personal_logs": [],
            "_is_missing": True,
        }

    def calculate(self, num_upper: int, num_lower: int, num_moving: int) -> Dict[str, Any]:
        """
        輸入三組數字，回傳完整的本卦、動爻、變卦計算結果。
        - num_upper: 第一組數字 → 上卦（外卦）
        - num_lower: 第二組數字 → 下卦（內卦）
        - num_moving: 第三組數字 → 動爻（1~6，由下往上）
        """
        self._validate_numbers(num_upper, num_lower, num_moving)

        # 1. 計算本卦上卦、下卦與動爻（含餘數為 0 邊界處理）
        upper_num = self._mod_or_max(num_upper, 8)
        lower_num = self._mod_or_max(num_lower, 8)
        moving_line = self._mod_or_max(num_moving, 6)  # 1=初爻 ... 6=上爻

        base_key = f"{upper_num}_{lower_num}"
        base_hex = self._get_hexagram_info(upper_num, lower_num)

        # 2. 取得本卦六爻（由下往上），將動爻陰陽反轉得出變卦
        base_lines = list(base_hex["lines"])
        moving_idx = moving_line - 1  # 陣列索引從 0 開始
        changed_lines = base_lines.copy()
        changed_lines[moving_idx] = 1 - changed_lines[moving_idx]

        # 3. 反查變卦主鍵與資料
        chg_upper, chg_lower, changed_key = self._lines_to_hex_key(changed_lines)
        changed_hex = self._get_hexagram_info(chg_upper, chg_lower)

        # 4. 取出本卦動爻的詳細說明（若資料庫有收錄）
        moving_line_detail = base_hex.get("lines_detail", {}).get(str(moving_line))

        return {
            "input_numbers": {
                "upper": num_upper,
                "lower": num_lower,
                "moving": num_moving,
            },
            "moving_line": moving_line,
            "base": {
                "key": base_key,
                "upper_trigram": self.trigram_map[str(upper_num)],
                "lower_trigram": self.trigram_map[str(lower_num)],
                "lines": base_lines,
                "data": base_hex,
                "moving_line_detail": moving_line_detail,
            },
            "changed": {
                "key": changed_key,
                "upper_trigram": self.trigram_map[str(chg_upper)],
                "lower_trigram": self.trigram_map[str(chg_lower)],
                "lines": changed_lines,
                "data": changed_hex,
            },
        }


def format_lines_ascii(lines: list[int], moving_line: Optional[int] = None) -> str:
    """
    輔助函式：將由下往上的 6 爻陣列印出成由上往下的視覺圖示，方便終端機或 Streamlit 除錯。
    """
    output = []
    for idx in range(5, -1, -1):  # 從上爻 (index 5) 印到初爻 (index 0)
        line_num = idx + 1
        bar = "━━━━━━━" if lines[idx] == 1 else "━━   ━━"
        marker = "  <-- 動爻" if moving_line == line_num else ""
        output.append(f"第{line_num}爻: {bar}{marker}")
    return "\n".join(output)


if __name__ == "__main__":
    # 簡單自我測試：用你 2024 年問 CAKE 資產包的三組數字 (911, 553, 512) 驗證
    calc = IChingCalculator("hexagrams.json")
    result = calc.calculate(911, 553, 512)

    print("=== 計算結果驗證 ===")
    print(f"輸入數字：{result['input_numbers']}")
    print(f"本卦：{result['base']['data']['name']} ({result['base']['key']}) {result['base']['data']['symbol']}")
    print(format_lines_ascii(result["base"]["lines"], moving_line=result["moving_line"]))

    detail = result["base"]["moving_line_detail"]
    if detail:
        print(f"\n動爻（{detail['label']}）：{detail['text']}")
        print(f"白話：{detail['plain']}")
        print(f"Stay Real 提醒：{detail['stay_real_note']}")

    print(f"\n變卦：{result['changed']['data']['name']} ({result['changed']['key']}) {result['changed']['data']['symbol']}")
    print(format_lines_ascii(result["changed"]["lines"]))
