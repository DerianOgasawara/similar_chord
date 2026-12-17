"""
experiment.py
和音の聴覚的類似度評価実験モジュール（三つ組比較法：Triplet Comparison）
"""

import json
import random
from typing import Dict, List
import streamlit as st

from chord_triplets import get_triplets
from audio_loader import check_audio_files, load_chord_audio

# ==============================================================================
# 実験設定
# ==============================================================================
# 全問題セットを何周実施するか（通常は 1）
NUM_REPEATS: int = 1

# 出題順を被験者ごとにランダム化するか
SHUFFLE_TRIALS: bool = True

# 候補Bと候補Cの左右配置（候補1 / 候補2）を半数ずつ入れ替えるか
COUNTERBALANCE_OPTIONS: bool = True
# ==============================================================================


def init_session_state():
    """セッション状態の初期化"""
    if "exp_started" not in st.session_state:
        st.session_state.exp_started = False
    if "trials" not in st.session_state:
        st.session_state.trials = []
    if "current_trial_idx" not in st.session_state:
        st.session_state.current_trial_idx = 0
    if "results" not in st.session_state:
        st.session_state.results = []
    if "exp_finished" not in st.session_state:
        st.session_state.exp_finished = False


def generate_trial_list() -> List[Dict]:
    """
    指定された和音セットから試行リストを生成する。
    出題順のランダム化と、候補1・候補2の提示順カウンターバランスを行う。
    """
    triplets = get_triplets()
    base_items: List[Dict] = []

    for rep in range(1, NUM_REPEATS + 1):
        for item in triplets:
            base_items.append({
                "repeat_no": rep,
                "triplet_id": item["id"],
                "reference": item["reference"],
                "option_b": item["option_b"],
                "option_c": item["option_c"],
            })

    total = len(base_items)

    # 候補B・Cの左右配置を厳密に半数ずつ入れ替える
    if COUNTERBALANCE_OPTIONS:
        swap_flags = [i % 2 == 1 for i in range(total)]
        random.shuffle(swap_flags)
    else:
        swap_flags = [False] * total

    raw_trials: List[Dict] = []
    for item, swapped in zip(base_items, swap_flags):
        if swapped:
            cand_1, cand_2 = item["option_c"], item["option_b"]
        else:
            cand_1, cand_2 = item["option_b"], item["option_c"]

        raw_trials.append({
            **item,
            "candidate_1": cand_1,
            "candidate_2": cand_2,
            "swapped": swapped,
        })

    if SHUFFLE_TRIALS:
        random.shuffle(raw_trials)

    # シャッフル後の通し番号を付与
    for idx, trial in enumerate(raw_trials):
        trial["trial_id"] = idx + 1

    return raw_trials


def run() -> dict:
    """
    app.py から呼び出されるメイン関数。
    実験完了時に {"status": "completed", "results_json": ...} を返す。
    """
    init_session_state()
    st.subheader("和音の聴覚的類似度に関する聴取実験")

    # ---------------------------------------------------------
    # 1. 実験案内画面（未開始時）
    # ---------------------------------------------------------
    if not st.session_state.exp_started and not st.session_state.exp_finished:
        st.markdown("""
        **【実験手順】**
        1. 画面に表示される **「基準和音」** と、2つの比較対象 **「選択肢1」「選択肢2」** をそれぞれ再生して聴き比べてください（回答前に何度でも聴き直せます）。
        2. 似ているように聞こえる選択肢を直感的に選んでください。
        """)

        preview_trials = generate_trial_list()
        st.info(f"全 **{len(preview_trials)}** 試行の比較タスクを実施します。")

        if st.button("実験を開始する", type="primary"):
            missing = check_audio_files()
            if missing:
                st.error(f"⚠️ 以下の音声ファイルが見つからないため、実験を開始できません（計 {len(missing)} 件）:")
                for m in missing[:15]:
                    st.write(f"- `{m}`")
                if len(missing) > 15:
                    st.write(f"  ...他 {len(missing) - 15} 件")
            else:
                st.session_state.trials = preview_trials
                st.session_state.current_trial_idx = 0
                st.session_state.results = []
                st.session_state.exp_started = True
                st.session_state.exp_finished = False
                st.rerun()

        return {"status": "not_started"}

    # ---------------------------------------------------------
    # 2. 実験タスク画面（進行中）
    # ---------------------------------------------------------
    if st.session_state.exp_started and not st.session_state.exp_finished:
        trials = st.session_state.trials
        idx = st.session_state.current_trial_idx
        total = len(trials)
        current = trials[idx]

        st.progress(idx / total)
        st.caption(f"試行進捗: {idx + 1} / {total}")

        st.markdown("##### 「基準和音」と「選択肢1」「選択肢2」を聴き比べてください（何度でも再生できます）")

        # 基準和音の再生エリア
        st.markdown("### 基準和音")
        ref_audio = load_chord_audio(current["reference"])
        st.audio(ref_audio, format="audio/wav")

        st.write("---")

        # 候補1・候補2の再生エリア
        col_1, col_2 = st.columns(2)

        with col_1:
            st.markdown("### 候補 1")
            audio_1 = load_chord_audio(current["candidate_1"])
            st.audio(audio_1, format="audio/wav")

        with col_2:
            st.markdown("### 候補 2")
            audio_2 = load_chord_audio(current["candidate_2"])
            st.audio(audio_2, format="audio/wav")

        st.write("---")
        st.markdown(
            "**「基準和音」に対して、似ているように聞こえたのは？**"
        )

        selected_side = None

        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            if st.button("選択肢1", key=f"btn_1_{idx}", use_container_width=True):
                selected_side = "1"
        with btn_col2:
            if st.button("選択肢2", key=f"btn_2_{idx}", use_container_width=True):
                selected_side = "2"

        # 回答後の記録と次の試行への遷移
        if selected_side is not None:
            selected_chord = (
                current["candidate_1"] if selected_side == "1" else current["candidate_2"]
            )
            selected_option = "B" if selected_chord == current["option_b"] else "C"

            st.session_state.results.append({
                "trial_no": idx + 1,
                "repeat_no": current["repeat_no"],
                "triplet_id": current["triplet_id"],
                "reference": current["reference"],
                "option_b": current["option_b"],
                "option_c": current["option_c"],
                "candidate_1": current["candidate_1"],
                "candidate_2": current["candidate_2"],
                "swapped": current["swapped"],
                "selected_candidate": selected_side,
                "selected_chord": selected_chord,
                "selected_option": selected_option,
            })

            if idx + 1 < total:
                st.session_state.current_trial_idx += 1
            else:
                st.session_state.exp_started = False
                st.session_state.exp_finished = True
            st.rerun()

        return {"status": "in_progress"}

    # ---------------------------------------------------------
    # 3. 実験完了画面
    # ---------------------------------------------------------
    if st.session_state.exp_finished:
        st.success("🎉 全ての比較試行が完了しました！画面下の「回答を送信する」ボタンを押してください。")

        payload = {
            "num_repeats": NUM_REPEATS,
            "total_trials": len(st.session_state.results),
            "trials": st.session_state.results,
        }

        return {
            "status": "completed",
            "results_json": json.dumps(payload, ensure_ascii=False),
        }


# 単体テスト用 (`streamlit run experiment.py` で動作確認可能)
if __name__ == "__main__":
    st.set_page_config(page_title="和音類似度比較実験", layout="wide")
    run()