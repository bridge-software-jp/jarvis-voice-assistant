@echo off
chcp 65001 >nul
cd /d %~dp0
echo VOICEVOXを起動します。VOICEVOXの画面が開いたら、このウィンドウに戻ってください。
start "" "C:\Program Files\VOICEVOX\VOICEVOX.exe"
timeout /t 5 /nobreak >nul
echo ジャービスを起動します。「ジャービス」と呼びかけてください。
python jarvis.py
pause
