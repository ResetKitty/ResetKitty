<p align="center" dir="ltr"><sub>
  <a href="../README.md">English</a> &nbsp; <a href="../README.zh-CN.md">简体中文</a> &nbsp; <a href="README.es.md">Español</a> &nbsp; <strong>日本語</strong> &nbsp; <a href="README.ko.md">한국어</a> &nbsp; <a href="README.ar.md">العربية</a> &nbsp; <a href="README.fr.md">Français</a> &nbsp; <a href="README.de.md">Deutsch</a> &nbsp; <a href="README.pt-BR.md">Português (BR)</a>
</sub></p>

<h1 align="center"><img src="../media/kitty.png" width="36" height="36" alt="" align="absmiddle"> ResetKitty</h1>

<p align="center">
  <strong>デスクトップの猫 Mǎngé が、Codex の残り利用枠を見守ります。</strong><br>
  無料で使えます。登録は不要です。
</p>

<p align="center">
  <a href="https://resetkitty.com/">リセットカレンダー</a> &nbsp;·&nbsp;
  <a href="https://resetkitty.com/#mail">メール通知を受け取る</a>
</p>

<p align="center">
  <img src="../mangge.gif" width="660" alt="手を振ったり、毛糸で遊んだり、昼寝をしたりする Mǎngé。">
</p>

## Mǎngé をお迎えする

デスクトップアプリは 9 言語に対応し、初期設定ではシステムの言語に合わせて表示されます。

| ダウンロード | 動作環境 |
| --- | --- |
| [**Windows x64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Windows-x64.exe) | Windows 10/11 · 64 ビット |
| [**Mac · ARM64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-arm64.zip) | Apple シリコン · macOS 11+ |
| [**Mac · Intel**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-x64.zip) | macOS 10.15+ |
| [**Linux**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Linux-x64) | x64 · glibc 2.38+ · X11 または XWayland · libxcb.so.1 |

[ベータ版 v1.8.7 のリリースノート](https://github.com/ResetKitty/ResetKitty/releases/tag/v1.8.7) · [SHA-256 チェックサム一覧](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/SHA256SUMS) · [ソース](../desktop/) · [GPLv3](../LICENSE)

このベータ版は未署名で、Mac 版は公証も受けていません。起動がブロックされる場合があります。ダウンロード元を確認し、システムのセキュリティ機能は有効にしたままにしてください。

## はじめて使うとき

1. Windows では EXE をダブルクリックします。Mac では ZIP を展開して ResetKitty.app を開きます。Linux ではファイルのプロパティで実行を許可してから開きます。
2. 利用枠を表示するには、このパソコンで Codex にログインし、「**利用枠を確認する**」をオンにします。通知を選んで「**はじめる**」をクリックします。
3. Mǎngé をドラッグして好きな場所に移動できます。左クリックで一緒に遊べます。右クリックで「**設定**」を開いたり、猫の大きさを変えたりできます。

猫の下のバーは**利用枠の残り**を示します。初期設定では、使用率が **80% と 95%** に達すると通知します。5 時間枠と週間枠は別々に設定でき、「5 時間枠が回復したら通知」もオンにできます。

<p align="center" dir="ltr">
  <img src="../media/ja-used.png" width="300" alt="5 時間枠を 85% 使用。">
  <img src="../media/ja-ready.png" width="300" alt="5 時間枠が回復。">
</p>
<p align="center"><em>通知の例（シミュレーション）· 5 時間枠を 85% 使用したときと、再び使えるようになったとき</em></p>

<details>
<summary><strong>利用枠が表示されないときは？</strong></summary>

Mǎngé はまずこのパソコンの Codex CLI を探します。見つからない場合は、対応するローカルのクライアントを選ぶか、信頼できる Codex の実行ファイルを指定してください。表示されるのはクライアントが返す利用枠だけです。ブラウザでログインしただけでは、使用状況を取得できない場合があります。

</details>

<details>
<summary><strong>どの情報がパソコン内に残りますか？</strong></summary>

個人の利用枠の確認は初期設定ではオフです。オンにすると、ログイン済みの Codex クライアントが通常 5 分ごとに OpenAI に使用状況を問い合わせます。取得した利用枠の情報は ResetKitty のサーバーには送信されません。

公開されたリセット情報の通知とアップデートの確認は、初期設定でオンになっています。リセット情報は 1 分に 1 回、アップデートは 1 日に 1 回、[resetkitty.com](https://resetkitty.com/) にアクセスして確認します。サイトには IP アドレスなど通常の接続情報が送信されます。

</details>

<details>
<summary><strong>アンインストールするには？</strong></summary>

Mǎngé を右クリックし、「**設定**」→「**猫を家に帰す**」を選びます。確認後、ResetKitty は設定と自動起動の登録を削除し、アプリをゴミ箱に移動します。移動できない場合は、画面の案内に従って手動で削除してください。

</details>
