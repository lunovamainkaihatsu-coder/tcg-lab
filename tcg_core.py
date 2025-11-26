# -*- coding: utf-8 -*-
from __future__ import annotations
import os, re, json, glob, random
from typing import Dict, List, Optional
import numpy as np
import pandas as pd
import streamlit as st

# ---------------- ルール読込 ----------------
def load_rules() -> Dict[str, Dict]:
    presets: Dict[str, Dict] = {}
    for path in glob.glob(os.path.join("rules", "*.json")):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            name = data.get("display_name") or os.path.basename(path)
            presets[name] = data
        except Exception as e:
            print(f"[rules] Failed to load {path}: {e}")
    if not presets:
        presets["Generic / Minimal (fallback)"] = {
            "display_name": "Generic / Minimal (fallback)",
            "deck_size": 40,
            "leader_required": False,
            "colors_restriction": "none",
            "lanes": 1,
            "starting_hand": 5,
            "max_hand": 10,
            "resource_mode": "turn_number",
            "damage_to_win": 10,
            "mulligan_full_redraw": True,
            "zone_config": {"player": ["lanes:1"], "ui_layout": "wide"},
        }
    return presets

RULE_PRESETS: Dict[str, Dict] = load_rules()

def reload_rules():
    global RULE_PRESETS
    RULE_PRESETS = load_rules()

# ---------------- デフォルト状態 ----------------
DEFAULT_STATE: Dict = {
    "rule_name": list(RULE_PRESETS.keys())[0],
    "rule": RULE_PRESETS[list(RULE_PRESETS.keys())[0]].copy(),
    "deck_df": None, "leader": None,
    "library": [], "hand": [], "grave": [],
    "board": {"P": [], "O": []},
    "board_buffs": {"P": [], "O": []},
    "turn": 1,
    "player_damage": 0, "opponent_damage": 0,
    "player_level": 0,  "opponent_level": 0,
    "log": [], "seed": 42,
    "op_cpu_mode": "threshold",
    "temp_resource_boost": 0,
}

# ---------------- 効果（簡易記法） ----------------
DRAW_RE        = re.compile(r"draw\((\d+)\)", re.I)
ADDR_RE        = re.compile(r"add_resource\((\d+)\)", re.I)
BUFF_PW_RE     = re.compile(r"buff\s*\+?(\d+)\s*power", re.I)
HIT_RE         = re.compile(r"hit\(\s*\+?(\d+)\s*\)", re.I)
LANE_BUFF_RE   = re.compile(r"lane_buff\((\d+)\s*,\s*\+?(\d+)\)", re.I)
PING_RE        = re.compile(r"ping\((\d+)\)", re.I)

# ---------------- セッション初期化とルール ----------------
def init_state():
    if "lab" not in st.session_state:
        st.session_state.lab = DEFAULT_STATE.copy()
        lanes = st.session_state.lab["rule"]["lanes"]
        st.session_state.lab["board"]["P"] = [None]*lanes
        st.session_state.lab["board"]["O"] = [None]*lanes
        st.session_state.lab["board_buffs"]["P"] = [0]*lanes
        st.session_state.lab["board_buffs"]["O"] = [0]*lanes

def set_rule(rule_name: str):
    lab = st.session_state.lab
    lab["rule_name"] = rule_name
    lab["rule"] = RULE_PRESETS[rule_name].copy()
    lanes = lab["rule"]["lanes"]
    lab["board"]["P"] = [None]*lanes
    lab["board"]["O"] = [None]*lanes
    lab["board_buffs"]["P"] = [0]*lanes
    lab["board_buffs"]["O"] = [0]*lanes
    lab["turn"] = 1
    lab["player_damage"] = lab["opponent_damage"] = 0
    lab["player_level"] = lab["opponent_level"] = 0
    lab["temp_resource_boost"] = 0
    lab["log"] = []

def log(msg: str):
    st.session_state.lab["log"].append(msg)

# ---------------- デッキ入出力 ----------------
def load_deck(file) -> pd.DataFrame:
    df = pd.read_csv(file)
    for col in ["name","cost","color","type","power","hit","text","image"]:
        if col not in df.columns:
            df[col] = None
    for col in ["cost","power","hit"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    df["name"] = df["name"].fillna("").astype(str)
    return df

def validate_deck(df: pd.DataFrame, rule: Dict, leader_name: Optional[str]) -> List[str]:
    errors = []
    if len(df) != rule["deck_size"]:
        errors.append(f"デッキ枚数が不正: {len(df)} / {rule['deck_size']}")
    if rule.get("leader_required"):
        if not leader_name:
            errors.append("リーダーが必要です（リーダー名を入力）")
        else:
            leader_row = df[df["name"] == leader_name]
            if leader_row.empty:
                errors.append("指定リーダーがデッキ内に存在しません")
            elif rule.get("colors_restriction") == "same_as_leader":
                leader_color = str(leader_row.iloc[0]["color"]).strip()
                other_colors = set(str(c).strip() for c in df["color"].tolist())
                if any(c and c != leader_color for c in other_colors):
                    errors.append("デッキ色がリーダー色と一致していません（same_as_leader）")
    return errors

def shuffle_deck(seed: int):
    lib = st.session_state.lab["library"]
    random.Random(seed).shuffle(lib)

# ---------------- リソース/ターン ----------------
def resource_this_turn(player: str) -> int:
    lab = st.session_state.lab; rule = lab["rule"]
    extra = lab["temp_resource_boost"] if player=="P" else 0
    if player=="P":
        dmg, lvl = lab["opponent_damage"], lab["player_level"]
    else:
        dmg, lvl = lab["player_damage"],   lab["opponent_level"]
    mode = rule.get("resource_mode","turn_number")
    if mode=="turn_number":
        return lab["turn"] + extra
    elif mode=="damage_plus_level":
        return dmg + lvl + extra
    return lab["turn"] + extra

def next_turn():
    lab = st.session_state.lab
    lab["turn"] += 1
    lab["player_level"] += 1
    lab["opponent_level"] += 1
    lab["temp_resource_boost"] = 0
    log(f"-- ターン {lab['turn']} 開始（Pレベル{lab['player_level']} / Oレベル{lab['opponent_level']}）")

# ---------------- 行動 ----------------
def draw(n=1, player="P"):
    lab = st.session_state.lab
    for _ in range(n):
        if not lab["library"]:
            if player=="P":
                log("山札切れ！ 敗北条件に該当")
                lab["player_damage"] = lab["rule"]["damage_to_win"]
            else:
                lab["opponent_damage"] = lab["rule"]["damage_to_win"]
            return
        (lab["hand"] if player=="P" else lab.setdefault("op_hand", [])).append(lab["library"].pop(0))

def mulligan(new_hand: int):
    lab = st.session_state.lab
    lab["library"] += lab["hand"]; lab["hand"] = []
    shuffle_deck(lab["seed"] + lab["turn"])
    draw(new_hand); log(f"マリガン → {new_hand}枚")

def parse_and_apply_effects(card: Dict, player: str, lane: Optional[int], ctx: Dict):
    text = str(card.get("text","") or "")
    if not text.strip(): return
    parts = [p.strip() for p in text.split(";") if p.strip()]
    for p in parts:
        m = DRAW_RE.search(p)
        if m:
            for _ in range(int(m.group(1))): draw(1, player=player)
            continue
        m = ADDR_RE.search(p)
        if m and player=="P":
            ctx["temp_resource_boost"] += int(m.group(1)); continue
        m = BUFF_PW_RE.search(p)
        if m and lane is not None:
            ctx["board_buffs"][player][lane] += int(m.group(1)); continue
        m = HIT_RE.search(p)
        if m and lane is not None:
            card["_hit_bonus"] = int(card.get("_hit_bonus",0)) + int(m.group(1)); continue
        m = LANE_BUFF_RE.search(p)
        if m:
            L, val = int(m.group(1))-1, int(m.group(2))
            if 0 <= L < ctx["rule"]["lanes"]:
                ctx["board_buffs"][player][L] += val; continue
        m = PING_RE.search(p)
        if m:
            n = int(m.group(1))
            if player=="P": ctx["opponent_damage"] += n
            else:           ctx["player_damage"]  += n
            continue

def play_card(idx: int, lane: int):
    lab = st.session_state.lab; rule = lab["rule"]
    if not (0 <= lane < rule["lanes"]): return
    if not (0 <= idx < len(lab["hand"])): return
    card = lab["hand"][idx]; cost = int(card.get("cost",0))
    if cost > resource_this_turn("P"): st.warning("資源が足りません"); return
    if lab["board"]["P"][lane] is not None: st.warning("そのレーンは埋まっています"); return
    lab["board"]["P"][lane] = card; lab["hand"].pop(idx)
    log(f"{card.get('name')} をレーン{lane+1}に配置（cost:{cost}）")
    parse_and_apply_effects(card, "P", lane, lab)

def lane_power(card: Optional[Dict], buff: int) -> int:
    if not card: return 0
    return max(0, int(card.get("power",0)) + int(buff or 0))

def lane_hit(card: Optional[Dict]) -> int:
    if not card: return 0
    base = int(card.get("hit",1)) or 1
    return max(0, base + int(card.get("_hit_bonus",0) or 0))

def attack_lane(lane: int, blocked: bool):
    lab = st.session_state.lab
    unit = lab["board"]["P"][lane]
    if unit is None: st.warning("ユニットがいません"); return
    if blocked and lab["board"]["O"][lane] is None:
        blocked = False
    if blocked:
        up = lane_power(unit, lab["board_buffs"]["P"][lane])
        op = lab["board"]["O"][lane]; opw = lane_power(op, lab["board_buffs"]["O"][lane]) if op else 0
        if up >= opw:
            if op: lab["grave"].append(op)
            lab["board"]["O"][lane] = None; lab["board_buffs"]["O"][lane] = 0
            log(f"L{lane+1}: P{up} vs O{opw} → 撃破")
        else:
            lab["grave"].append(unit)
            lab["board"]["P"][lane] = None; lab["board_buffs"]["P"][lane] = 0
            log(f"L{lane+1}: P{up} vs O{opw} → 撃破される")
    else:
        hit = lane_hit(unit)
        lab["opponent_damage"] += hit
        log(f"L{lane+1}: 素通し {hit}ダメ（合計{lab['opponent_damage']}）")
        parse_and_apply_effects(unit, "P", lane, lab)

# ---------------- CPU（簡易） ----------------
def cpu_take_turn():
    lab = st.session_state.lab; rule = lab["rule"]
    lab.setdefault("op_hand", [])
    draw(1, player="O")
    playable = [(i,c) for i,c in enumerate(lab["op_hand"]) if int(c.get("cost",0)) <= resource_this_turn("O")]
    playable.sort(key=lambda x: int(x[1].get("power",0)), reverse=True)
    for i,c in playable:
        empties = [L for L in range(rule["lanes"]) if lab["board"]["O"][L] is None]
        if not empties: break
        L = random.choice(empties)
        lab["board"]["O"][L] = c; parse_and_apply_effects(c, "O", L, lab)
        lab["op_hand"][i] = None
    lab["op_hand"] = [x for x in lab["op_hand"] if x is not None]
    for L in range(rule["lanes"]):
        u = lab["board"]["O"][L]
        if not u: continue
        blocked = False
        if lab["board"]["P"][L] is not None:
            if lab["op_cpu_mode"]=="threshold":
                up = lane_power(lab["board"]["P"][L], lab["board_buffs"]["P"][L])
                oo = lane_power(u, lab["board_buffs"]["O"][L])
                blocked = up >= oo
            else:
                blocked = random.random() < .5
        if blocked:
            up = lane_power(lab["board"]["P"][L], lab["board_buffs"]["P"][L])
            oo = lane_power(u, lab["board_buffs"]["O"][L])
            if oo >= up:
                st.session_state.lab["grave"].append(lab["board"]["P"][L])
                lab["board"]["P"][L] = None; lab["board_buffs"]["P"][L] = 0
            else:
                st.session_state.lab["grave"].append(u)
                lab["board"]["O"][L] = None; lab["board_buffs"]["O"][L] = 0
        else:
            lab["player_damage"] += lane_hit(u)
            parse_and_apply_effects(u, "O", L, lab)

# ---------------- 画像（汎用/持ち込み） ----------------
def find_card_image(card: Dict) -> Optional[str]:
    img = str(card.get("image","") or "").strip()
    if img and os.path.exists(img): return img
    ph = os.path.join("data","images","_placeholder.png")
    return ph if os.path.exists(ph) else None
