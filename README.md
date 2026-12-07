# JARVIS風 音声アシスタント（0円版 + 有料パターン）

2026年12月6日に話題になっていた「0円で作る音声操作ジャービス」を、
動くコードにしたものです。無料版と、有料パターンの2本立てです。

## ファイル

| ファイル | 内容 |
|---|---|
| `jarvis.py` | 無料版。キーワード判定で動く本体（耳・頭・口・手すべて入り） |
| `jarvis_llm.py` | 有料パターン。頭だけ生成AI（Gemini / Claude / OpenAI）に差し替え |
| `start_jarvis.bat` | VOICEVOXと本体をダブルクリック1回で同時起動（Windows） |

## 無料版の仕組み（3つのパーツ）

- **耳**: マイクの声を文字にする（SpeechRecognition + Google無料音声認識）
- **頭**: 文字の中のキーワードを見つけて、決まった動作をする（`COMMANDS` 表）
- **口**: 返事を読み上げる（VOICEVOX ローカルAPI `http://localhost:50021`）

## セットアップ（Windows）

1. Python をインストール（最初の画面で「Add python.exe to PATH」に必ずチェック）
2. VOICEVOX をインストールして起動しておく（声を出したい場合のみ。起動していなくても画面表示で動きます）
3. コマンドプロンプトで部品を入れる
   ```
   pip install SpeechRecognition pyaudio
   ```
4. 起動する
   ```
   python jarvis.py
   ```
   または `start_jarvis.bat` をダブルクリック

## 試し方（マイクなしでもOK）

```
python jarvis.py --text
```

と打って、1行ずつ命令を入力します。例：

```
今何時
今日何日
メモ帳開いて
YouTube開いて
終了
```

## 使える命令（無料版）

| 言葉 | 動き |
|---|---|
| 今何時 | 現在時刻を答える |
| 今日何日 | 今日の日付・曜日を答える |
| メモ帳開いて | メモ帳を開く（Windows） |
| 電卓 | 電卓を開く（Windows） |
| YouTube開いて | ブラウザでYouTubeを開く |
| 天気 | ブラウザで天気予報（tenki.jp）を開く |
| ありがとう | 返事をする |
| 終了 / おやすみ | あいさつして終了 |

新しい命令は `jarvis.py` の `COMMANDS` に1行足すだけです。
「ジャービス、○○して」の呼びかけ検知も本体に入っています。

## 有料パターン（`jarvis_llm.py`）

違いは「頭」だけです。キーワード表ではなく、生成AIが
「何をすべきか」を判断して、同じ命令テーブルから操作を選びます。
だから決まった命令以外にも、自由な言葉を理解して考えて動けます。

```
pip install requests
set GEMINI_API_KEY=...        ← どれか1つ。キーはコードに書かないこと
python jarvis_llm.py --text --provider gemini
```

`--provider` は `gemini` / `anthropic` / `openai` から選択。
費用の目安：Geminiは無料枠あり。Claude / OpenAI APIは従量課金で、
短いやり取り中心なら月数百円〜数千円程度。
Claude Pro（月$20程度）のような定額プランはAPIから直接は使えません。

安全のため、メール送信・ファイル削除などの操作は命令テーブルに
入っていません。増やすときは、読み取り専用の操作から始めてください。

## 動作確認（2026-12-06、Museの環境で実施）

- `python -m py_compile jarvis.py jarvis_llm.py`：合格
- `jarvis.py --text` に「今何時」「今日何日」「ありがとう」「終了」を
  入力して、正しい返事と終了を確認済み（Linux環境のため、
  メモ帳・電卓の起動は「Windowsでのみ開けます」と案内される設計です）
- マイク・VOICEVOX・生成AI APIの実機通信は未検証です。
  Windows + マイク + VOICEVOX起動の環境で初めてフル動作します。

## Pythonブログ・noteへの転用

土台はすべてPythonで、Windowsの読者がそのまま真似できる構成です。
無料版だけでも1本の記事になりますし、有料パターンとの比較記事にもできます。
