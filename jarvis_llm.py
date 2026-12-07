# -*- coding: utf-8 -*-
"""
JARVIS風 音声アシスタント（有料パターン: 頭だけ生成AI）
==========================================================
無料版 jarvis.py との違いは「頭」だけです。
キーワード表ではなく、生成AIが「何をすべきか」を判断して
命令テーブル（COMMANDS）の関数を呼び分けます。

  耳・口・手: jarvis.py と同じ（マイク / VOICEVOX / 命令テーブル）
  頭: 生成AIのAPI（Gemini / Claude / OpenAI から選択）

使い方
  1. APIキーを取得して環境変数に入れる（どれか1つでOK）
       set GEMINI_API_KEY=...        （Gemini: 無料枠あり）
       set ANTHROPIC_API_KEY=...     （Claude）
       set OPENAI_API_KEY=...        （ChatGPT）
     ※キーはコードに書かないこと。環境変数で渡すのが鉄則です。
  2. pip install requests
  3. python jarvis_llm.py --text        （テキストで試す）
     python jarvis_llm.py               （マイクで使う。jarvis.py の耳を流用）

費用の目安
  - Gemini 無料枠: 月の一定量まで無料（超過分は従量課金。枠の設定は要確認）
  - Claude / OpenAI API: 従量課金。短いやり取り中心なら月数百円〜数千円程度
  - Claude Pro などの定額プラン（月$20程度）はAPIではなく
    アプリ向けの料金体系のため、このプログラムからは直接使えません。

安全設計の注意
  - AIに実行させてよいのは、読み取り専用・PC内の安全な操作から始めること。
  - メール送信やファイル削除など外に影響する操作は、最初は
    命令テーブルに入れないか、実行前に「実行しますか？」と確認を挟むこと。
  - このファイルのAIへの指示（SYSTEM_PROMPT）にもその方針を書いてあります。

※このファイルのAPI通信部分は、APIキーがない環境では未検証です。
  構文チェックと、キー無しで出るエラーメッセージまでは確認済みです。
"""

import argparse
import json
import os
import sys

import requests

# jarvis.py の頭以外（耳・口・手の命令テーブル）をそのまま使う
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jarvis import COMMANDS, speak  # noqa: E402

# 終了系の言葉（改訂版 jarvis.py では cmd_goodbye のキーワードと一致させる）
EXIT_WORDS = ("終了", "おやすみ", "バイバイ", "さようなら")

SYSTEM_PROMPT = """あなたはPCの音声執事「ジャービス」です。
ユーザーの言葉を読み、次の中から実行すべき操作を1つだけ選んでください。

操作一覧（action に入れる名前）:
""" + "\n".join(
    f"- {keywords[0]}: {func.__doc__ or ''}".strip()
    for keywords, func in COMMANDS
) + """
- none: 上のどれにも当てはまらない（会話だけ返す）

返答は必ず次のJSONだけにしてください。説明文は不要です。
{"action": "操作名 または none", "reply": "ユーザーへの返事（日本語・1〜2文）"}

安全ルール:
- メール送信・ファイル削除・購入などの操作は一覧に無いので、絶対に提案しないこと。
- 分からないことは無理に操作を選ばず、action を none にして聞き返すこと。
"""

def ask_gemini(api_key, user_text):
    """Gemini API に問い合わせ、JSON文字列を返す。"""
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.0-flash:generateContent?key=" + api_key
    )
    payload = {
        "contents": [{"parts": [{"text": SYSTEM_PROMPT + "\n\nユーザー: " + user_text}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    resp = requests.post(url, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def ask_anthropic(api_key, user_text):
    """Claude API に問い合わせ、JSON文字列を返す。"""
    resp = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        },
        json={
            "model": "claude-sonnet-4-5",
            "max_tokens": 512,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": user_text}],
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["content"][0]["text"]


def ask_openai(api_key, user_text):
    """OpenAI API に問い合わせ、JSON文字列を返す。"""
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": "Bearer " + api_key,
                 "Content-Type": "application/json"},
        json={
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_text},
            ],
            "response_format": {"type": "json_object"},
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


PROVIDERS = {
    "gemini": ("GEMINI_API_KEY", ask_gemini),
    "anthropic": ("ANTHROPIC_API_KEY", ask_anthropic),
    "openai": ("OPENAI_API_KEY", ask_openai),
}


def handle_with_ai(user_text, provider):
    """AIに判断させ、選ばれた操作を実行する。(返事, 終了するか) を返す。"""
    env_name, ask = PROVIDERS[provider]
    api_key = os.environ.get(env_name)
    if not api_key:
        return (f"{env_name} が設定されていません。"
                "APIキーを環境変数に入れてから起動してください。", False)
    try:
        raw = ask(api_key, user_text)
        decision = json.loads(raw)
    except Exception as e:
        return f"AIへの問い合わせに失敗しました。{e}", False

    action = decision.get("action", "none")
    reply = decision.get("reply", "")
    for keywords, func in COMMANDS:
        if action in keywords or action == keywords[0]:
            result = func(user_text)
            return result or reply, any(w in user_text for w in EXIT_WORDS)
    return reply or "承知しました。", any(w in user_text for w in EXIT_WORDS)


def text_loop_llm(provider):
    print(f"テキストモード（頭: {provider}）です。"
          "命令を入力してください（「終了」で終わります）。", flush=True)
    for line in sys.stdin:
        text = line.strip()
        if not text:
            continue
        reply, should_exit = handle_with_ai(text, provider)
        speak(reply, quiet=True)
        if should_exit:
            break


def main():
    parser = argparse.ArgumentParser(description="JARVIS風アシスタント（頭: 生成AI）")
    parser.add_argument("--text", action="store_true",
                        help="マイクを使わず、標準入力のテキストで操作する")
    parser.add_argument("--provider", choices=list(PROVIDERS), default="gemini",
                        help="使う生成AI（既定: gemini）")
    args = parser.parse_args()
    if args.text:
        text_loop_llm(args.provider)
    else:
        # 音声モードは jarvis.py の耳を使い、頭だけAIに差し替える
        import speech_recognition as sr

        recognizer = sr.Recognizer()
        mic = sr.Microphone()
        with mic as source:
            recognizer.adjust_for_ambient_noise(source)
            print("ジャービスが待機中です。「ジャービス」と呼びかけてください。",
                  flush=True)
            while True:
                audio = recognizer.listen(source)
                try:
                    text = recognizer.recognize_google(audio, language="ja-JP")
                except sr.UnknownValueError:
                    continue
                except sr.RequestError:
                    speak("音声認識のサービスに接続できませんでした。")
                    continue
                if "ジャービス" not in text:
                    continue
                command = text.replace("ジャービス", "").strip(" 、。")
                if not command:
                    speak("はい、なんでしょうか。")
                    continue
                reply, should_exit = handle_with_ai(command, args.provider)
                speak(reply)
                if should_exit:
                    break


if __name__ == "__main__":
    main()
