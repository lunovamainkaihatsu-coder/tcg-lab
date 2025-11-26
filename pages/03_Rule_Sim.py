# -*- coding: utf-8 -*-
import os, json
import streamlit as st
from tcg_core import init_state, RULE_PRESETS, reload_rules

st.set_page_config(page_title="Rule Simulator", page_icon="🧩", layout="centered")

def _save_rule(draft: dict, path: str):
    os.makedirs("rules", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(draft, f, ensure_ascii=False, indent=2)
    st.success(f"保存しました: {path}")
    reload_rules()
    st.info("Decksページの『🔄 ルール再読込』で反映されます。")

def main():
    init_state()
    st.header("🧩 ルールシミュレーター")
    st.caption("rules/*.json をGUI編集して保存できます。")

    # 編集対象
    names = list(RULE_PRESETS.keys())
    if not names:
        st.error("rules/ にルールが見つかりません。"); return
    pick = st.selectbox("編集するルール", names)
    draft = RULE_PRESETS[pick].copy()

    # 基本項目
    c1, c2 = st.columns(2)
    with c1:
        draft["display_name"] = st.text_input("display_name", draft.get("display_name",""))
        draft["deck_size"] = st.number_input("deck_size", 1, 200, draft.get("deck_size",40))
        draft["lanes"] = st.number_input("lanes", 1, 10, draft.get("lanes",1))
        draft["starting_hand"] = st.number_input("starting_hand", 1, 15, draft.get("starting_hand",5))
        draft["max_hand"] = st.number_input("max_hand", 1, 20, draft.get("max_hand",10))
    with c2:
        draft["leader_required"] = st.checkbox("leader_required", draft.get("leader_required", False))
        draft["colors_restriction"] = st.selectbox("colors_restriction",
            ["none","same_as_leader"],
            index=["none","same_as_leader"].index(draft.get("colors_restriction","none")))
        draft["resource_mode"] = st.selectbox("resource_mode",
            ["turn_number","damage_plus_level"],
            index=["turn_number","damage_plus_level"].index(draft.get("resource_mode","turn_number")))
        draft["damage_to_win"] = st.number_input("damage_to_win", 1, 99, draft.get("damage_to_win",10))
        draft["mulligan_full_redraw"] = st.checkbox("mulligan_full_redraw", draft.get("mulligan_full_redraw", True))

    # zone_config
    st.subheader("zone_config（JSON）")
    zone_default = draft.get("zone_config", {"player":["lanes:1"],"ui_layout":"wide"})
    zone_text = st.text_area("zone_config", value=json.dumps(zone_default, ensure_ascii=False, indent=2), height=160)
    ok_zone = True
    try:
        draft["zone_config"] = json.loads(zone_text)
    except Exception as e:
        ok_zone = False
        st.error(f"zone_configがJSONとして無効: {e}")

    # プレビュー
    st.subheader("プレビュー")
    st.code(json.dumps(draft, ensure_ascii=False, indent=2), language="json")

    # 保存
    st.subheader("保存")
    colA, colB = st.columns(2)
    with colA:
        new_name = st.text_input("新規保存ファイル名（rules/ 配下, .json）", value="")
        if st.button("💾 新規保存", use_container_width=True, disabled=(not ok_zone or not new_name.strip())):
            path = os.path.join("rules", os.path.basename(new_name.strip()))
            if not path.endswith(".json"): path += ".json"
            _save_rule(draft, path)
    with colB:
        if st.button("💾 上書き保存（選択中）", use_container_width=True, disabled=not ok_zone):
            # 選択中の名前からファイル名を推定（display_nameではなく安全に別名保存推奨）
            safe = pick.replace("/", "_").replace("\\", "_").replace(" ", "_")
            path = os.path.join("rules", f"{safe}.json")
            _save_rule(draft, path)

if __name__ == "__main__":
    main()
