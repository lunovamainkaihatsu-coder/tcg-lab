# -*- coding: utf-8 -*-
import os
import pandas as pd
import streamlit as st
from tcg_core import init_state

st.set_page_config(page_title="Cards DB", page_icon="🗂", layout="wide")

def main():
    init_state()
    st.header("🗂 カードDBビューア")
    st.caption("CSVを読み込み、検索・絞り込み・書き出しができます。")

    src = st.radio("データソース", ["carddb フォルダ","手動アップロード"], horizontal=True)
    df = None

    if src == "carddb フォルダ":
        os.makedirs("carddb", exist_ok=True)
        files = [f for f in os.listdir("carddb") if f.endswith(".csv")]
        if not files:
            st.info("carddb/ に CSV を置いてください（例: sample_cards_nivel.csv）")
        else:
            pick = st.selectbox("ファイル", files)
            df = pd.read_csv(os.path.join("carddb", pick))
    else:
        up = st.file_uploader("CSVをアップロード", type=["csv"])
        if up:
            df = pd.read_csv(up)

    if df is None:
        return

    cols = df.columns.tolist()
    q = st.text_input("キーワード検索（name/text に含まれる）", "")
    c1, c2, c3 = st.columns(3)
    with c1:
        cost_min = st.number_input("cost_min", 0, 99, 0)
    with c2:
        cost_max = st.number_input("cost_max", 0, 99, 99)
    with c3:
        color = st.text_input("color（部分一致）", "")

    view = df.copy()
    if "name" in cols and q:
        view = view[view["name"].astype(str).str.contains(q, case=False, na=False) |
                    view.get("text","").astype(str).str.contains(q, case=False, na=False)]
    if "cost" in cols:
        view = view[(view["cost"].fillna(0).astype(int) >= cost_min) & (view["cost"].fillna(0).astype(int) <= cost_max)]
    if "color" in cols and color:
        view = view[view["color"].astype(str).str.contains(color, case=False, na=False)]

    st.caption(f"該当件数：{len(view)}")
    st.dataframe(view, use_container_width=True, height=480)

    st.download_button("⬇️ 現在の絞り込み結果をCSVで保存",
                       data=view.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_cards.csv", mime="text/csv", use_container_width=True)

if __name__ == "__main__":
    main()
