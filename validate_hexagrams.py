import json
import sys
from collections import Counter

PATH = "hexagrams.json"

with open(PATH, "r", encoding="utf-8") as f:
    raw = f.read()

# 1. 檢查 JSON 語法與最外層重複 key
def detect_duplicate_keys(pairs):
    keys = [k for k, _ in pairs]
    dups = [k for k, c in Counter(keys).items() if c > 1]
    if dups:
        print(f"[ERROR] 發現重複的 JSON key: {dups}")
    return dict(pairs)

data = json.loads(raw, object_pairs_hook=detect_duplicate_keys)

# 如果外層有包一層 "hexagrams"，自動取出
hexagrams = data.get("hexagrams", data) if isinstance(data, dict) else {}

errors = []
warnings = []

# 2. 檢查總卦數與 expected keys (1_1 ~ 8_8)
expected_keys = {f"{u}_{l}" for u in range(1, 9) for l in range(1, 9)}
actual_keys = set(hexagrams.keys())

missing_keys = sorted(expected_keys - actual_keys)
extra_keys = sorted(actual_keys - expected_keys)

if len(hexagrams) != 64:
    errors.append(f"總卦數為 {len(hexagrams)}，應為 64 卦")
if missing_keys:
    errors.append(f"缺少 key ({len(missing_keys)}): {missing_keys}")
if extra_keys:
    errors.append(f"多出非預期 key ({len(extra_keys)}): {extra_keys}")

# 3. 檢查 number 1~64 是否齊全且無重複
numbers = []
names = []
required_fields = [
    "number", "name", "short_name", "symbol",
    "upper_trigram", "lower_trigram", "lines",
    "judgement", "summary", "decision_keywords",
    "lines_detail", "personal_logs"
]
required_line_fields = ["label", "text", "plain", "stay_real_note"]

for key, h in sorted(hexagrams.items()):
    if not isinstance(h, dict):
        errors.append(f"[{key}] 內容不是物件")
        continue

    # 檢查必要欄位是否齊全
    for field in required_fields:
        if field not in h:
            errors.append(f"[{key}] 缺少欄位: {field}")

    # 檢查 key 與 upper/lower_trigram 是否一致
    u, l = h.get("upper_trigram"), h.get("lower_trigram")
    if key in expected_keys and f"{u}_{l}" != key:
        errors.append(f"[{key}] upper_trigram({u})/lower_trigram({l}) 與 key 不符")

    # 收集 number 與 name 檢查重複
    if "number" in h:
        numbers.append(h["number"])
    if "name" in h:
        names.append(h["name"])

    # 檢查字串欄位是否空白或疑似截斷
    for str_field in ["name", "short_name", "symbol", "judgement", "summary"]:
        val = h.get(str_field)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"[{key}] {str_field} 為空或非字串")

    # 檢查 lines 長度與內容
    lines = h.get("lines")
    if not isinstance(lines, list) or len(lines) != 6 or any(x not in (0, 1) for x in lines):
        errors.append(f"[{key}] lines 應為長度 6 的 0/1 陣列，目前為: {lines}")

    # 檢查 decision_keywords
    kws = h.get("decision_keywords")
    if not isinstance(kws, list) or len(kws) == 0 or any(not str(x).strip() for x in kws):
        errors.append(f"[{key}] decision_keywords 為空或格式錯誤")

    # 檢查 personal_logs
    if not isinstance(h.get("personal_logs"), list):
        errors.append(f"[{key}] personal_logs 應為陣列")

    # 檢查 lines_detail 六爻完整性
    ld = h.get("lines_detail")
    if not isinstance(ld, dict):
        errors.append(f"[{key}] lines_detail 應為物件")
    else:
        for i in range(1, 7):
            lk = str(i)
            if lk not in ld:
                errors.append(f"[{key}] lines_detail 缺少第 {i} 爻")
                continue
            line_obj = ld[lk]
            for lf in required_line_fields:
                if lf not in line_obj:
                    errors.append(f"[{key}] 第 {i} 爻缺少欄位: {lf}")
                elif not isinstance(line_obj[lf], str) or not line_obj[lf].strip():
                    errors.append(f"[{key}] 第 {i} 爻 {lf} 為空或非字串")
            # 簡單提示：檢查 plain 或 stay_real_note 是否沒有句號結尾（疑似被截斷）
            for end_check in ["plain", "stay_real_note"]:
                v = line_obj.get(end_check, "")
                if isinstance(v, str) and v.strip() and not v.strip().endswith(("。", "！", "？")):
                    warnings.append(f"[{key}] 第 {i} 爻 {end_check} 結尾無標點，請確認是否截斷: ...{v[-12:]}")

# 檢查 number 重複與缺漏
num_counts = Counter(numbers)
dup_nums = [n for n, c in num_counts.items() if c > 1]
missing_nums = sorted(set(range(1, 65)) - set(numbers))
if dup_nums:
    errors.append(f"重複的卦號 number: {dup_nums}")
if missing_nums:
    errors.append(f"缺少的卦號 number: {missing_nums}")

# 檢查 name 重複
name_counts = Counter(names)
dup_names = [n for n, c in name_counts.items() if c > 1]
if dup_names:
    errors.append(f"重複的卦名 name: {dup_names}")

print("=== hexagrams.json 驗證結果 ===")
print(f"已讀取卦數: {len(hexagrams)} / 64")
print(f"錯誤數 (ERRORS): {len(errors)}")
print(f"警告數 (WARNINGS): {len(warnings)}")

if errors:
    print("\n--- 錯誤清單 ---")
    for e in errors:
        print("  ✗", e)

if warnings:
    print("\n--- 警告清單（請人工確認）---")
    for w in warnings:
        print("  ⚠", w)

if not errors:
    print("\n✅ 64 卦結構、欄位、六爻與唯一性全數通過！")
    sys.exit(0)
else:
    sys.exit(1)
