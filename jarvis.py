# -*- coding: utf-8 -*-
"""
JARVIS風 音声アシスタント（無料版）
====================================
「ジャービス」と呼びかけて、決まった言葉でPCを操作するプログラムです。
仕組みは3つだけです。

  耳: マイクの声を文字にする（SpeechRecognition + Google無料音声認識）
  頭: 文字の中のキーワードを見つけて、決まった動作をする（このファイル）
  口: 返事を読み上げる（VOICEVOX ローカルAPI http://localhost:50021）

使い方（Windows想定）
  1. Python 3.13 をインストール（Add python.exe to PATH にチェック）
  2. VOICEVOX をインストールして起動しておく（声を出したい場合のみ）
  3. pip install SpeechRecognition pyaudio
  4. python jarvis.py

テキストモード（マイク・VOICEVOXなしで試す場合）
  python jarvis.py --text
  標準入力に1行ずつ命令を打つと、画面に返事が出ます。
  例: 今何時 / メモ帳開いて / 終了
"""

import argparse
import datetime
import json
import os
import platform
import subprocess
import sys
import urllib.parse
import urllib.request
import webbrowser

VOICEVOX_URL = "http://localhost:50021"
SPEAKER_ID = 1  # 声のキャラクター番号。VOICEVOXの利用規約を確認して選んでください
WAKE_WORDS = ("ジャービス", "ジャーヴィス", "jarvis")  # 音声認識の表記ゆれ対策


# ----------------------------------------------------------------------
# 口: VOICEVOX でしゃべる。VOICEVOXが起動していなければ画面表示だけにする
# ----------------------------------------------------------------------
def speak(text, quiet=False):
    """text を読み上げる。VOICEVOXが使えなければ画面に表示するだけ。"""
    print(f"ジャービス: {text}", flush=True)
    if quiet:
        return
    try:
        query_req = urllib.request.Request(
            f"{VOICEVOX_URL}/audio_query?speaker={SPEAKER_ID}&text="
            + urllib.parse.quote(text),
            method="POST",
        )
        with urllib.request.urlopen(query_req, timeout=3) as resp:
            query = json.load(resp)
        synth_req = urllib.request.Request(
            f"{VOICEVOX_URL}/synthesis?speaker={SPEAKER_ID}",
            data=json.dumps(query).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(synth_req, timeout=10) as resp:
            wav = resp.read()
    except Exception:
        # VOICEVOXが起動していない・つながらない場合は画面表示のみで続行
        return
    _play_wav_bytes(wav)


def _play_wav_bytes(wav):
    """wavバイト列を再生する。再生手段がなければ何もしない（画面表示は済み）。"""
    import tempfile

    path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(wav)
            path = f.name
        system = platform.system()
        if system == "Windows":
            import winsound

            winsound.PlaySound(path, winsound.SND_FILENAME)
        elif system == "Darwin":
            subprocess.run(["afplay", path], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            for player in ("paplay", "aplay", "ffplay"):
                if subprocess.run(["which", player], capture_output=True).returncode == 0:
                    args = [player, path] + (["-nodisp", "-autoexit", "-loglevel", "quiet"]
                                             if player == "ffplay" else [])
                    subprocess.run(args, check=False,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    break
    except Exception:
        pass
    finally:
        if path:
            try:
                os.unlink(path)
            except Exception:
                pass


# ----------------------------------------------------------------------
# 手: PCを操作する命令（Windows想定。Windows以外では案内だけ返す）
# ----------------------------------------------------------------------
def _open_app_windows(exe, label):
    if platform.system() != "Windows":
        return f"{label}はWindowsでのみ開けます。いまのOSは {platform.system()} です。"
    try:
        subprocess.Popen([exe])
        return f"{label}を開きました。"
    except Exception as e:
        return f"{label}を開けませんでした。{e}"


def cmd_time(_text):
    now = datetime.datetime.now()
    return f"現在は {now.hour}時{now.minute}分です。"


def cmd_date(_text):
    today = datetime.date.today()
    weekday = "月火水木金土日"[today.weekday()]
    return f"今日は {today.year}年{today.month}月{today.day}日、{weekday}曜日です。"


def cmd_notepad(_text):
    return _open_app_windows("notepad.exe", "メモ帳")


def cmd_calc(_text):
    return _open_app_windows("calc.exe", "電卓")


def cmd_youtube(_text):
    webbrowser.open("https://www.youtube.com/")
    return "YouTubeを開きました。"


def cmd_weather(_text):
    webbrowser.open("https://tenki.jp/")
    return "天気予報を開きました。tenki.jp をご確認ください。"


def cmd_thanks(_text):
    return "どういたしまして。お役に立てて光栄です。"


def cmd_goodbye(_text):
    return "おやすみなさい。またお呼びください。"


# 命令テーブル: キーワード（部分一致・大文字小文字は区別しない）→ 実行する関数
# 「頭」はこの表だけです。新しい命令はここに1行足すだけです。
COMMANDS = [
    (("今何時", "何時"), cmd_time),
    (("今日何日", "今日の日付", "何日"), cmd_date),
    (("メモ帳", "メモ帳開いて"), cmd_notepad),
    (("電卓",), cmd_calc),
    (("YouTube", "ユーチューブ", "ようつべ"), cmd_youtube),
    (("天気",), cmd_weather),
    (("ありがとう",), cmd_thanks),
    (("終了", "おやすみ", "バイバイ", "さようなら"), cmd_goodbye),
]


def handle(text):
    """命令文を受け取り、(返事, 終了するかどうか) を返す。"""
    lowered = text.lower()
    for keywords, func in COMMANDS:
        if any(k.lower() in lowered for k in keywords):
            return func(text), func is cmd_goodbye
    available = "、".join(k[0] for k, _ in COMMANDS)
    return (f"その命令はまだ登録されていません。使える命令は {available} です。",
            False)


def extract_command(text):
    """呼びかけが含まれていれば、それを除いた命令文を返す。なければ None。"""
    lowered = text.lower()
    for word in WAKE_WORDS:
        i = lowered.find(word.lower())
        if i != -1:
            return (text[:i] + text[i + len(word):]).strip(" 、。")
    return None


# ----------------------------------------------------------------------
# 耳: マイクで聞く（音声モード）。必要になるまでライブラリを読み込まない
# ----------------------------------------------------------------------
def listen_loop():
    import speech_recognition as sr

    recognizer = sr.Recognizer()
    mic = sr.Microphone()
    with mic as source:
        recognizer.adjust_for_ambient_noise(source)
        print("ジャービスが待機中です。「ジャービス」と呼びかけてください。",
              flush=True)
        while True:
            print("聞いています…", flush=True)
            audio = recognizer.listen(source)
            try:
                text = recognizer.recognize_google(audio, language="ja-JP")
            except sr.UnknownValueError:
                continue
            except sr.RequestError:
                speak("音声認識のサービスに接続できませんでした。")
                continue
            print(f"聞き取った言葉: {text}", flush=True)
            command = extract_command(text)
            if command is None:
                continue
            if not command:
                speak("はい、なんでしょうか。")
                continue
            reply, should_exit = handle(command)
            speak(reply)
            if should_exit:
                break


def text_loop():
    """テキストモード: 標準入力の1行をそのまま命令として処理する。"""
    print("テキストモードです。命令を入力してください（「終了」で終わります）。",
          flush=True)
    for line in sys.stdin:
        text = line.strip()
        if not text:
            continue
        reply, should_exit = handle(text)
        speak(reply, quiet=True)
        if should_exit:
            break


def main():
    parser = argparse.ArgumentParser(description="JARVIS風 音声アシスタント（無料版）")
    parser.add_argument("--text", action="store_true",
                        help="マイクを使わず、標準入力のテキストで操作する")
    args = parser.parse_args()
    if args.text:
        text_loop()
    else:
        listen_loop()


if __name__ == "__main__":
    main()
