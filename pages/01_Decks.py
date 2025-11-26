# -*- coding: utf-8 -*-
import os
import streamlit as st
from tcg_core import (
    init_state, RULE_PRESETS, reload_rules, set_rule,
    load_deck, validate_deck, shuffle_deck,
)

st.set_page_config(page_title="Decks - TCG Lab", page_icon="📂", layout="centered")

def main():
    init_state()
    lab = st.session_state.lab

    st.header("📂 Decks")
    st.caption("ルール適用 → デッキ読込・検証 → テンプレ取得の順でどうぞ。")

    tabs = st.tabs(["🧩 ルール", "📥 デッキ読込・検証", "📄 テンプレ"])
    # --- 1) ルールタブ ---
    with tabs[0]:
        st.subheader("🧩 ルールプリセット")
        cols = st.columns([2,1,1])
        with cols[0]:
            rule_name = st.selectbox(
                "ルールを選択",
                list(RULE_PRESETS.keys()),
                index=list(RULE_PRESETS.keys()).index(lab["rule_name"]) if lab["rule_name"] in RULE_PRESETS else 0,
                help="rules/*.json から自動読込されています"
            )
        with cols[1]:
            if st.button("✅ 適用", use_container_width=True, type="primary"):
                set_rule(rule_name); st.success("ルールを適用しました"); st.rerun()
        with cols[2]:
            if st.button("🔄 再読込", use_container_width=True):
                reload_rules(); st.success("rules/ を再読込しました"); st.rerun()

        with st.expander("現在のルール詳細", expanded=False):
            st.json(lab["rule"])

        st.info("ルールの編集は「🧩 ルールシミュレーター」からどうぞ。保存後はここで🔄再読込。")

    # --- 2) デッキ読込 ---
    with tabs[1]:
        st.subheader("📥 デッキ読込・検証")
        st.write("CSVの列は最低限 `name,cost,color,type,power,hit,text,image` を含むのが推奨です。")
        deck_file = st.file_uploader("デッキCSVを選択", type=["csv"])
        need_leader = lab["rule"].get("leader_required", False)
        leader_name = st.text_input("リーダー名", value=lab.get("leader") or "", disabled=not need_leader,
                                    placeholder=("このルールでは不要です" if not need_leader else "例：LeaderName"))

        c1, c2 = st.columns([1,1])
        with c1:
            if st.button("📥 読込＆検証", use_container_width=True, type="primary"):
                if not deck_file:
                    st.warning("CSVファイルを選択してください。")
                else:
                    df = load_deck(deck_file)
                    errs = validate_deck(df, lab["rule"], leader_name or None)
                    if errs:
                        for e in errs: st.error(e)
                    else:
                        lab["deck_df"] = df
                        lab["leader"] = leader_name or None
                        lab["library"] = df.to_dict(orient="records")
                        shuffle_deck(lab["seed"])
                        lab["hand"], lab["grave"] = [], []
                        lab["player_damage"] = lab["opponent_damage"] = 0
                        lab["player_level"] = lab["opponent_level"] = 0
                        lab["turn"] = 1
                        lanes = lab["rule"]["lanes"]
                        lab["board"]["P"] = [None]*lanes
                        lab["board"]["O"] = [None]*lanes
                        lab["board_buffs"]["P"] = [0]*lanes
                        lab["board_buffs"]["O"] = [0]*lanes
                        st.success("デッキ読み込みOK！ Playページへどうぞ。")
        with c2:
            st.caption(f"このルールのデッキ枚数：**{lab['rule'].get('deck_size', 40)}**")
            st.caption(f"最大手札：**{lab['rule'].get('max_hand', 10)}** / 先手初手：**{lab['rule'].get('starting_hand', 5)}**")

        st.divider()
        st.markdown("**ガイド**")
        st.markdown("- 公式画像は同梱せず、必要なら `image` 列にユーザー自身の画像パス/URLを設定してください。")
        st.markdown("- ファイルはクラウドでは永続化されません。読み込んだら**各自ダウンロード保管**してください。")

    # --- 3) テンプレDL ---
    with tabs[2]:
        st.subheader("📄 デッキテンプレート")
        if os.path.isdir("schema"):
            files = sorted(x for x in os.listdir("schema") if x.endswith(".csv"))
            if not files:
                st.info("schema/ にテンプレCSVがありません。")
            for f in files:
                p = os.path.join("schema", f)
                with open(p, "rb") as fp:
                    st.download_button(
                        label=f"⬇️ {f} をダウンロード",
                        data=fp,
                        file_name=f,
                        mime="text/csv",
                        use_container_width=True
                    )
        else:
            st.info("schema/ フォルダが見つかりません。")

if __name__ == "__main__":
    main()
