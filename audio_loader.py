"""
audio_loader.py
自作した和音WAVファイルを和音名で読み込み、バイナリ形式で返すモジュール。
音声の加工や音量補正は行わず、ファイルをそのまま読み込みます。
"""

import os
from typing import List, Optional
import streamlit as st
from chord_triplets import get_required_chords

AUDIO_DIR = "audio"


def _candidate_filenames(chord_name: str) -> List[str]:
    """
    和音名から探索候補のファイル名リストを生成する。
    基本は '{和音名}.wav'。ファイル名で '#' を避ける場合（例: F# -> Fs, Fsharp）にも対応。
    """
    names = [chord_name]
    if "#" in chord_name:
        names.append(chord_name.replace("#", "s"))
        names.append(chord_name.replace("#", "sharp"))

    candidates: List[str] = []
    for name in names:
        for ext in (".wav", ".WAV"):
            fname = f"{name}{ext}"
            if fname not in candidates:
                candidates.append(fname)
    return candidates


def resolve_audio_path(chord_name: str) -> Optional[str]:
    """
    指定された和音名に対応するWAVファイルのパスを返す。見つからない場合は None。
    """
    for fname in _candidate_filenames(chord_name):
        path = os.path.join(AUDIO_DIR, fname)
        if os.path.exists(path):
            return path
    return None


def check_audio_files() -> List[str]:
    """
    使用する全和音のWAVファイルが存在するか確認する。
    """
    missing_files: List[str] = []
    for chord_name in get_required_chords():
        if resolve_audio_path(chord_name) is None:
            missing_files.append(f"{AUDIO_DIR}/{chord_name}.wav")
    return missing_files


def load_chord_audio(chord_name: str) -> bytes:
    """
    指定された和音名のWAVデータをそのまま読み込む。
    """
    path = resolve_audio_path(chord_name)
    if path is not None:
        with open(path, "rb") as f:
            return f.read()

    err_msg = f"音声ファイルが見つかりません: {AUDIO_DIR}/{chord_name}.wav"
    st.error(f"❌ {err_msg}")
    raise FileNotFoundError(err_msg)