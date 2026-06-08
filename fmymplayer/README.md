# FMYMPlayer

音源取得・スコア検索・歌詞／ドレミ生成・プレイリスト管理・音声再生を統合したPythonデスクトップアプリ

## 必要環境

- Python 3.11 以上
- pip

## セットアップ

```bash
pip install -r requirements.txt
```

## 起動

```bash
python main.py
```

または

```bash
cd .. && python -m fmymplayer.main
```

## API キー設定

`api_key.txt` を編集して各サービスの API キーを設定してください。

```
FLAT_API_KEY=your_flat_api_key_here
GENIUS_API_KEY=your_genius_api_key_here
```

### API キー取得先

- **Flat.io**: https://flat.io/developers — スコア検索
- **Genius**: https://genius.com/api-clients — 歌詞取得（任意）
- 歌詞は Genius API キーなしでも lyrics.ovh 経由で取得できます

## 機能

| タブ | 機能 |
|------|------|
| 🎼 Flat | Flat.io で楽譜を検索 |
| ▶ YouTube | 曲名・URLで音源を検索してMP3ダウンロード |
| 🕐 最近 | 再生履歴の確認・再生 |
| ♪ 歌詞／ドレミ | 歌詞取得とドレミ表記変換 |
| 📋 プレイリスト | 曲管理（JSON永続化） |

## プロジェクト構成

```
fmymplayer/
├── main.py              # エントリーポイント
├── api_key.txt          # API キー管理（Gitから除外してください）
├── requirements.txt
├── ui/                  # PySide6 UIクラス群
│   ├── main_window.py
│   ├── flat_panel.py
│   ├── youtube_panel.py
│   ├── history_panel.py
│   ├── lyrics_panel.py
│   ├── playlist_panel.py
│   └── player_panel.py
├── api/                 # 外部API通信
│   ├── flat_api.py
│   ├── youtube_api.py
│   └── lyrics_api.py
├── models/              # データモデル
│   ├── score.py
│   ├── track.py
│   ├── lyrics.py
│   └── playlist.py
├── player/              # 音声再生エンジン
│   └── audio_player.py
└── utils/               # ユーティリティ
    ├── logger.py
    ├── settings.py
    └── file_manager.py
```

## .gitignore 推奨

```
api_key.txt
playlist.json
history.json
downloads/
__pycache__/
*.pyc
```
