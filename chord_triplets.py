"""
chord_triplets.py
三つ組比較法（Triplet Comparison）で流す和音を指定するモジュール。
「基準和音 (REFERENCE_CHORD)」と「候補和音リスト (CANDIDATE_CHORDS)」を指定すると、
候補和音のすべてのペア（組み合わせ）を自動的に問題として生成します。
和音名は audio/ フォルダに配置するWAVファイル名（拡張子を除く）と一致させてください。
"""

from itertools import combinations
from typing import Dict, List

# 基準和音を指定
REFERENCE_CHORD: str = "C"

# 比較する候補和音をリストで指定（この中から全ペアが自動生成されます）
CANDIDATE_CHORDS: List[str] = [
    "C",
    "Dm",
    "Em",
    "F",
    "G",
    "Am",
    "Bm(b5)",
]


def get_triplets() -> List[Dict[str, str]]:
    """基準和音と候補和音の全ペアから、流す和音セットのリストを返す"""
    if not REFERENCE_CHORD:
        raise ValueError("REFERENCE_CHORD が指定されていません。")

    # 重複チェック
    if len(CANDIDATE_CHORDS) != len(set(CANDIDATE_CHORDS)):
        raise ValueError("CANDIDATE_CHORDS に重複する和音が含まれています。")

    if len(CANDIDATE_CHORDS) < 2:
        raise ValueError("CANDIDATE_CHORDS には2つ以上の和音を指定してください。")

    pairs = list(combinations(CANDIDATE_CHORDS, 2))
    width = max(2, len(str(len(pairs))))

    normalized: List[Dict[str, str]] = []
    for idx, (opt_b, opt_c) in enumerate(pairs, start=1):
        normalized.append({
            "id": f"Q_{idx:0{width}d}",
            "reference": REFERENCE_CHORD,
            "option_b": opt_b,
            "option_c": opt_c,
        })
    return normalized


def get_required_chords() -> List[str]:
    """使用する全和音名（重複なし・定義順）を返す"""
    chords: List[str] = []
    seen = set()
    for item in get_triplets():
        for chord_name in (item["reference"], item["option_b"], item["option_c"]):
            if chord_name not in seen:
                seen.add(chord_name)
                chords.append(chord_name)
    return chords