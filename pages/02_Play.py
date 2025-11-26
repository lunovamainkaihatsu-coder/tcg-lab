# -*- coding: utf-8 -*-
import streamlit as st
from tcg_core import (
    init_state, resource_this_turn, draw, mulligan, play_card, attack_lane,
    cpu_take_turn, next_turn, find_card_image, lane_hit, lane_power,
)

def render_lane(i: int, lab):
    st.markdown(f"**Lane {i+1}**")
    card = lab["board"]["P"][i]
    if card:
        img = find_card_image(card)
        if img: st.image(img, use_column_width=True)
        st.write(f"{card.get('name')} / P:{lane_power(card, lab['board_buffs']['P'][i])} / "
                 f"Hit:{lane_hit(card)} / Cost:{card.get('cost',0)}")
        blk = st.toggle("相手ブロック?", key=f"blk_{i}", value=False)
        if st.button("攻撃", key=f"atk_{i}"):
            attack_lane(i, blocked=blk)
    else:
        st.info("未配置")

def render_support_slot(j: int):
    st.caption(f"Support {j+1}")
    st.info("（将来拡張：補助枠）")

def main():
    init_state()
    lab = st.session_state.lab
    rule = lab["rule"]
    zc = rule.get("zone_config", {})
    layout_mode = zc.get("ui_layout", "wide")
    st.set_page_config(page_title="Play - TCG Lab", page_icon="🎮",
                       layout=("wide" if layout_mode=="wide" else "centered"))

    st.header("🎮 Play")
    if lab.get("deck_df") is None:
        st.warning("先に Decks ページでデッキを読み込んでください。")
        st.page_link("pages/01_Decks.py", label="→ Decks へ", icon="📂")
        return

    # player zone config
    player_zones = zc.get("player", [f"lanes:{rule.get('lanes',1)}"])
    lane_count = rule.get("lanes", 1)
    for token in player_zones:
        if token.startswith("lanes:"):
            lane_count = int(token.split(":")[1])

    # 上段：盤面＋ステータス＋手札
    c1, c2, c3 = st.columns([2.5, 1, 1])

    with c1:
        st.subheader("盤面（あなた）")
        cols = st.columns(lane_count)
        for i in range(lane_count):
            with cols[i]:
                render_lane(i, lab)

        # サポート枠が指定されている場合（例: "support:2"）
        support_tokens = [t for t in player_zones if t.startswith("support:")]
        for tok in support_tokens:
            n_support = int(tok.split(":")[1])
            st.markdown("---")
            st.caption("サポート枠")
            scols = st.columns(n_support)
            for j in range(n_support):
                with scols[j]:
                    render_support_slot(j)

    with c2:
        st.subheader("ステータス")
        st.metric("ターン", lab["turn"])
        st.metric("資源", resource_this_turn("P"))
        st.metric("相手 受ダメ", lab["opponent_damage"])
        st.metric("自分 受ダメ", lab["player_damage"])

        st.divider()
        if st.button("ドロー", use_container_width=True):
            draw(1)
        if st.button("ターン終了 → CPU → 次ターン", use_container_width=True):
            cpu_take_turn(); next_turn()

    with c3:
        st.subheader("手札")
        if lab["hand"]:
            for idx, card in enumerate(lab["hand"]):
                img = find_card_image(card)
                if img: st.image(img, width=80)
                st.caption(card.get("name"))
                lane = st.number_input("Lane", min_value=1, max_value=lane_count,
                                       value=1, key=f"lane_{idx}")
                if st.button("配置", key=f"play_{idx}"):
                    play_card(idx, lane-1); st.rerun()
        else:
            if st.button("初手ドロー", use_container_width=True):
                draw(rule.get("starting_hand", 5))

    st.divider()
    st.subheader("ログ（最新）")
    st.text("\n".join(lab["log"][-25:]))

    # 勝敗
    if lab["opponent_damage"] >= rule["damage_to_win"]:
        st.success("勝利：既定ダメージに到達！")
    if lab["player_damage"] >= rule["damage_to_win"]:
        st.error("敗北：デッキ切れ等で達成")

if __name__ == "__main__":
    main()
