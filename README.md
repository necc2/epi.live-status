# IKIOI

TikTok LIVEの公開配信状態を、GitHub Actions + GitHub Pagesで一覧表示する個人用サイトです。

## 注意事項
- TikTokLiveは非公式ライブラリです。TikTok側の仕様変更・制限・障害により取得できないことがあります。安定性・正確性は保証されません。
- TikTokログイン、セッション、Cookie、APIキーは使用しません。
- 取得失敗は `UNKNOWN` とし、`OFFLINE` と区別します。
- GitHub Actionsのscheduleは5分間隔を指定できますが、実行時刻の遅延・欠落があり、厳密な5分周期は保証されません。公開リポジトリでは60日間活動がないとscheduleが自動停止する場合があります。
- 初回は必ず5人以下でテストしてください。30人でも逐次確認し、同時アクセスしません。
- サイトの「公開データを再取得」は公開済みJSONの再読み込みです。TikTokへの即時照会ではありません。即時照会はGitHub Actionsの `Run workflow` で手動実行します。

## ファイル
- `index.html`: 画面構造
- `style.css`: デザイン
- `app.js`: JSON読込、検索、並べ替え、再読込
- `creators.json`: 監視対象の登録・削除
- `check_live.py`: TikTokLiveによる状態取得、`dist/status.json`生成
- `requirements.txt`: Python依存ライブラリ
- `.github/workflows/deploy.yml`: 5分ごとの実行とPagesデプロイ

## クリエイター登録
`creators.json`を次の形式で編集します。usernameにはTikTokプロフィールURLの `@` より後ろを入れます。

```json
{
  "creators": [
    {"name": "表示名", "username": "tiktok_id"},
    {"name": "表示名2", "username": "tiktok_id2"}
  ]
}
```

登録は最大30人。最初は5人以下で試してください。削除は対象行を削除します。JSONのカンマ・括弧に注意してください。

## iPhone Safariでの導入手順
1. Safariで https://github.com にアクセスし、GitHubアカウントにログイン。
2. `+` → `New repository` を選択。
3. Repository nameを `ikioi` などにする。
4. **Public** を選択し、`Add a README file`をオンにして作成。
5. リポジトリ画面で `Add file` → `Upload files` を選ぶ。ZIPをそのまま置いてもサイトにはなりません。iPhoneの「ファイル」アプリでZIPをタップして展開し、`index.html`、`style.css`、`app.js`、`check_live.py`、`creators.json`、`requirements.txt`、`README.md`を選択してアップロードします。
6. `.github/workflows/deploy.yml`を作成します。`Add file` → `Create new file`を選び、ファイル名欄に `.github/workflows/deploy.yml` と入力し、ZIP内の同名ファイルの内容を貼り付けてCommitします。
7. `creators.json`を開いて鉛筆アイコンで編集し、まず5人以下を登録して `Commit changes`。
8. リポジトリの `Settings` → `Pages` → `Build and deployment` → `Source` を **GitHub Actions** にする。
9. `Actions`タブを開き、`Update IKIOI LIVE status`を選ぶ。`Run workflow`から初回実行。
10. 実行が緑のチェックになったら、`Settings` → `Pages` に表示される公開URLを開く。

## 更新と管理
- 定期更新：Actionsのschedule（5分間隔指定）。
- 即時更新：Actions → Update IKIOI LIVE status → Run workflow。
- サイトの更新ボタン：公開済み`status.json`をキャッシュ回避して再取得。
- 登録・削除：`creators.json`を編集してCommit changes。pushイベントで再デプロイされます。

## トラブルシューティング
- Actionsが失敗：Actionsの失敗した実行を開き、`Check TikTok LIVE status`または`Deploy to GitHub Pages`のログを確認。
- UNKNOWN：IDの誤り、非公開・年齢制限・TikTok側制限、ネットワークやライブラリ側の変更などが考えられます。しばらく待って再実行。
- Pagesが404：Settings → PagesでSourceがGitHub Actionsか確認し、Actionsのdeployが成功しているか確認。
- 定期実行されない：デフォルトブランチにworkflowがあるか確認。公開リポジトリで60日間活動がない場合のschedule停止にも注意。
- 30人全員を同時に監視しないでください。まず5人で数回の実行結果を確認してから少しずつ増やしてください。

## 技術メモ
`TikTokLiveClient(unique_id=...).is_live()`を使用します。公式ドキュメントの配信確認ガイドを参照。取得は逐次実行し、各アカウントの例外を個別に捕捉します。PagesへのデプロイはActions artifactを使用し、`status.json`をリポジトリへコミットしません。
