# TCG Lab — マルチTCG対応デッキテスター

- `rules/*.json` を自動読込してルールプリセットに登録
- ルールの `zone_config` に応じて Play 画面のUIが自動で変化
- `schema/*.csv` を Decks ページからダウンロード（列だけのテンプレ）

## 使い方
```bash
pip install -r requirements.txt
streamlit run app.py
