# -*- coding: utf-8 -*-
import os
import pandas as pd
import streamlit as st
from collections import Counter
from tcg_core import init_state, RULE_PRESETS, validate_deck

st.set_page_config(page_title="Deck Builder", page_icon="🧱", layout="wide")

def main():
    init_state()
    st.header("🧱 デッキ構築")
    st.caption("ルールを選び、カードDBから検索→枚数指定でデッキCSVを生成します。")

    # ルール
    rcol, lcol = st.columns([2,1])
    with rcol:
        rule_name = st.selectbox("ルール", list(RULE_PRESETS.keys()))
    rule = RULE_PRESETS[rule_name]
    deck_size = rule.get("deck_size", 40)
    leader_required = rule.get("leader_required", False)

    with lcol:
        same_name_limit = st.number_input("同名上限", min_value=1, max_value=10, value=4,
                                          help="同名カードの最大枚数（一般的には4）")

    st.info(f"このルールのデッキ枚数は **{deck_size}** 枚")

    # データソース
    src = st.radio("カードDB", ["carddb フォルダ", "手動アップロード"], horizontal=True)
    df = None
    if src == "carddb フォルダ":
        os.makedirs("carddb", exist_ok=True)
        files = [f for f in os.listdir("carddb") if f.endswith(".csv")]
        if files:
            pick = st.selectbox("ファイル", files)
            df = pd.read_csv(os.path.join("carddb", pick))
        else:
            st.warning("carddb/ にCSVを置いてください"); return
    else:
        up = st.file_uploader("カードCSVをアップロード", type=["csv"])
        if up: df = pd.read_csv(up)
        else: return

    if "name" not in df.columns:
        st.error("このCSVには 'name' 列が必要です。"); return

    # 検索・絞込
    with st.expander("🔎 検索・絞り込み", expanded=True):
        c1, c2, c3, c4 = st.columns([2,1,1,1])
        with c1: q = st.text_input("キーワード（name/text）", "")
        with c2: cost_min = st.number_input("cost_min", 0, 99, 0)
        with c3: cost_max = st.number_input("cost_max", 0, 99, 99)
        with c4: color = st.text_input("color（部分一致）", "")

    view = df.copy()
    if q:
        view = view[
            view["name"].astype(str).str.contains(q, case=False, na=False) |
            view.get("text","").astype(str).str.contains(q, case=False, na=False)
        ]
    if "cost" in view.columns:
        view = view[
            (view["cost"].fillna(0).astype(int) >= cost_min) &
            (view["cost"].fillna(0).astype(int) <= cost_max)
        ]
    if "color" in view.columns and color:
        view = view[view["color"].astype(str).str.contains(color, case=False, na=False)]

    st.caption(f"該当件数：{len(view)}")
    st.dataframe(view, use_container_width=True, height=320)

    # 枚数指定フォーム
    st.subheader("🧰 枚数を指定してデッキを組む")
    counts = {}
    if len(view) > 0:
        with st.form("pick_form"):
            n_cols = 3
            rows = [view.iloc[i] for i in range(len(view))]
            for start in range(0, len(rows), n_cols):
                cols = st.columns(n_cols, gap="small")
                for c, row in zip(cols, rows[start:start+n_cols]):
                    with c:
                        label = f"{row.get('name')} (cost:{row.get('cost','?')}, {row.get('type','')})"
                        counts[f"cnt_{row.name}"] = st.number_input(label, min_value=0, max_value=10, value=0, step=1)
            st.form_submit_button("入力を反映", type="secondary")

    chosen = []
    for key, n in counts.items():
        if n <= 0: continue
        idx = int(key.split("_")[-1])
        row = view.loc[idx].to_dict()
        chosen.extend([row] * int(n))

    # 同名上限と進捗
    name_counter = Counter([c.get("name") for c in chosen])
    over_names = [nm for nm, cnt in name_counter.items() if cnt > same_name_limit]

    cur = len(chosen)
    st.markdown("---")
    st.subheader("📦 構築状況")
    st.write(f"合計：**{cur} / {deck_size}** 枚")
    st.progress(min(cur / max(deck_size, 1), 1.0))

    if over_names:
        st.warning("同名上限を超過：" + ", ".join([f"{n}({name_counter[n]})" for n in over_names]))

    leader_name = st.text_input("リーダー名（必要なルールのみ）", value="", disabled=not leader_required,
                                placeholder=("このルールでは不要です" if not leader_required else "例：LeaderName"))

    # 生成 & 検証 & DL
    if st.button("✅ デッキCSVを生成・検証", use_container_width=True):
        deck_df = pd.DataFrame(chosen)
        for col in ["name","cost","color","type","power","hit","text","image"]:
            if col not in deck_df.columns: deck_df[col] = None

        errs = []
        if over_names:
            errs.append(f"同名上限({same_name_limit})を超過： " + ", ".join(over_names))
        errs.extend(validate_deck(deck_df, rule, leader_name or None))

        if errs:
            st.error("検証NG：")
            for e in errs: st.write(f"- {e}")
        else:
            st.success("検証OK！CSVをダウンロードできます。")
            st.download_button("⬇️ deck.csv を保存",
                               data=deck_df.to_csv(index=False).encode("utf-8"),
                               file_name="deck.csv", mime="text/csv", use_container_width=True)

if __name__ == "__main__":
    main()
