# PYTHON基本方針
## プロジェクト構造・環境
- パッケージ管理: uv (Workspace機能を利用) + hatchling (Build backend)
- レイアウト: src/ ディレクトリパターン (src/{package_name}/)
- テスト: pytest (src/tests/ ディレクトリに配置)

推奨するプロジェクト構造
```
project_root/
├── .vscode/                    # VSCode設定
├── data/                         # データディレクトリ（gitignore対象）
├── logs/                         # ログディレクトリ（gitignore対象）
├── src/                          # ソースコードルートディレクトリ
│   ├── main.py                   # メイン実行スクリプト
│   ├── special_purpose_script.py   # 個別実行スクリプト例
│   └── {package_name}/           # メインパッケージ
│       ├── __init__.py
│       ├── {something}/                  # 各種機能モジュール
│       └── utils/                # ユーティリティ層
│           ├── __init__.py
│           ├── logger.py              # ロギングコード
│           ├── progress.py            # プログレスバーコード
│           └── parallel.py            # 汎用並列処理コード
├── tests/                        # テストコード
│   └──  __init__.py              # pytest用初期化ファイル
├── pyproject.toml                # プロジェクト設定・依存関係
├── README.md                     # プロジェクト説明
├── AGENTS.md                     # AI支援用プロジェクト情報
└── CLAUDE.md                     # ↑のシンボリックリンク
```


# プロジェクト固有方針
プロジェクト固有の方針をここに記載すること
このプロジェクトはPythonプロジェクトを作成する際のテンプレートとして使用されることを目的としています。汎用的なコードのみが含まれており、特定のビジネスロジックやドメイン固有のコードは含まれていません。プロジェクト固有の方針は、プロジェクトの目的や要件に応じて追加されるべきです。