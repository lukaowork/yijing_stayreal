import streamlit as st
from iching_calc import IChingCalculator, build_ai_prompt

st.set_page_config(
    page_title="yijing_stayreal | 決策輔助工具",
    page_icon="☯",
    layout="centered",
)

# --- 首頁開場白 ---
st.title("yijing_stayreal")
st.markdown(
    """
> **易經不是算命，而是古人在面對疑惑時，用來釐清「還有什麼選擇」的決策工具。**
>
> 這裡不會告訴你「注定會怎樣」，只陪你一起看看當下的盲點，整理出下一步能走的路。
"""
)
st.divider()

# --- 載入計算引擎 ---
try:
    calc = IChingCalculator("hexagrams.json")
except Exception as e:
    st.error(f"載入資料庫失敗，請確認 hexagrams.json 是否在同一個資料夾：{e}")
    st.stop()


def render_hexagram_lines(lines: list[int], moving_line: int | None = None) -> str:
    """將由下往上的 6 爻陣列畫成由上往下的極簡幾何線條"""
    rows = []
    for idx in range(5, -1, -1):
        line_num = idx + 1
        bar = "━━━━━━━━━" if lines[idx] == 1 else "━━━   ━━━"
        mark = "  ◀ 動爻" if moving_line == line_num else ""
        rows.append(f"`第{line_num}爻`  **{bar}**{mark}")
    return "\n\n".join(rows)


# --- 溫柔引導輸入區 ---
st.subheader("1. 先把讓你卡住或擔心的事寫下來")
question = st.text_area(
    "寫下你目前面對的未知風險或疑惑（選填，但花 10 秒寫下來通常心會先定一半）：",
    placeholder="例如：正在猶豫要不要接某個新專案／Offer，不確定外部風險能不能承受……",
    height=90,
)

st.subheader("2. 深呼吸，憑直覺輸入三組三位數")
col1, col2, col3 = st.columns(3)
with col1:
    raw_lower = st.text_input("第一組（下卦／內卦：第 1～3 爻）", value="553")
with col2:
    raw_upper = st.text_input("第二組（上卦／外卦：第 4～6 爻）", value="911")
with col3:
    raw_moving = st.text_input("第三組（動爻：1～6）", value="512")

st.caption("定心小提醒：接下來看到的不是死板的宿命，而是一個幫你換角度思考的鏡子。")

if st.button("開始起卦檢視", type="primary", use_container_width=True):
    # --- 正整數驗證：去空白後必須是純數字且大於 0 ---
    raw_lower = raw_lower.strip()
    raw_upper = raw_upper.strip()
    raw_moving = raw_moving.strip()
    if not (
        raw_lower.isdigit()
        and raw_upper.isdigit()
        and raw_moving.isdigit()
        and int(raw_lower) > 0
        and int(raw_upper) > 0
        and int(raw_moving) > 0
    ):
        st.warning("請輸入三組正整數（例如 553、911、512）")
        st.stop()

    result = calc.calculate(int(raw_upper), int(raw_lower), int(raw_moving))
    base_data = result["base"]["data"]
    chg_data = result["changed"]["data"]
    moving_line = result["moving_line"]
    detail = result["base"]["moving_line_detail"]

    st.divider()
    if question.strip():
        st.info(f"**這次釐清的疑惑：** {question.strip()}")

    # --- 並排顯示本卦與變卦 ---
    left, right = st.columns(2)
    with left:
        st.markdown(f"### 本卦：{base_data['name']} {base_data.get('symbol', '')}")
        st.markdown(render_hexagram_lines(result["base"]["lines"], moving_line=moving_line))
        st.caption(base_data.get("judgement", ""))
        st.write(base_data.get("summary", ""))

    with right:
        st.markdown(f"### 變卦：{chg_data['name']} {chg_data.get('symbol', '')}")
        st.markdown(render_hexagram_lines(result["changed"]["lines"]))
        st.caption(chg_data.get("judgement", ""))
        st.write(chg_data.get("summary", ""))

    # --- 動爻核心提醒 ---
    st.divider()
    st.subheader(f"當下最關鍵的提醒：第 {moving_line} 爻動")
    if detail:
        st.markdown(f"**{detail['label']}：** {detail['text']}")
        st.write(f"**白話：** {detail['plain']}")
        st.success(f"**Stay Real 務實提醒：** {detail['stay_real_note']}")
    else:
        st.info("這一卦的詳細爻辭尚未收錄進 `hexagrams.json`，可先參考上方卦象與變卦方向。")

    # --- 選項轉換 ---
    keywords = base_data.get("decision_keywords", [])
    if keywords:
        st.markdown("**如果現在卡住了，這卦提醒我可以考慮的方向：**")
        st.write(" / ".join([f"`{k}`" for k in keywords]))

    # --- 一鍵複製：AI 深度解讀 Prompt ---
    st.divider()
    st.markdown("### 3. 複製這段 Prompt，貼到你常用的 AI 進行深度解讀")
    st.caption("點選下方區塊右上角的複製圖示，即可貼到 Gemini、ChatGPT、Claude 或 Grok 繼續深聊。")
    ai_prompt = build_ai_prompt(
        question=question,
        ben_gua=base_data,
        zhi_gua=chg_data,
        moving_lines=moving_line,
    )
    st.code(ai_prompt, language="markdown")
