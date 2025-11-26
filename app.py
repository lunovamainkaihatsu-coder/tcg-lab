# -*- coding: utf-8 -*-
import streamlit as st
from tcg_core import init_state

st.set_page_config(page_title="TCG Lab", page_icon="🧪", layout="centered")

def main():
    init_state()
    st.title("TCG Lab")
    st.caption("汎用TCGデッキテスター（ルールJSON自動読込 & UI自動切替）")

    st.markdown("### はじめに")
    st.write(
        "- **Decks** ページでデッキCSVを読み込み\n"
        "- **Play** ページで最小UIの盤面テスト\n"
        "- 画像は **汎用プレースホルダーのみ同梱**。実カード画像は**ユーザー自身**で用意（自己責任）\n"
    )

    col1, col2 = st.columns(2)
    with col1:
        st.page_link("pages/01_Decks.py", label="📂 Decks（デッキ読込）", icon="📂")
    with col2:
        st.page_link("pages/02_Play.py",  label="🎮 Play（盤面）",   icon="🎮")

    st.divider()
    st.markdown("#### 免責")
    st.caption(
        "本アプリは特定TCGの名称・ロゴ・公式画像・公式テキストを同梱しません。"
        "ユーザーが投入するデータの権利はユーザーの責任です。要請があれば即時対応します。"
    )

if __name__ == "__main__":
    main()
