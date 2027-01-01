<p align="center" dir="ltr"><sub>
  <a href="README.md">English</a> &nbsp; <strong>简体中文</strong> &nbsp; <a href="docs/README.es.md">Español</a> &nbsp; <a href="docs/README.ja.md">日本語</a> &nbsp; <a href="docs/README.ko.md">한국어</a> &nbsp; <a href="docs/README.ar.md">العربية</a> &nbsp; <a href="docs/README.fr.md">Français</a> &nbsp; <a href="docs/README.de.md">Deutsch</a> &nbsp; <a href="docs/README.pt-BR.md">Português (BR)</a>
</sub></p>

<h1 align="center"><img src="media/kitty.png" width="36" height="36" alt="" align="absmiddle"> 重置喵 ResetKitty</h1>

<p align="center">
  <strong>满格在桌面上，帮你看着 Codex 剩余额度。</strong><br>
  免费使用，无需注册。
</p>

<p align="center">
  <a href="https://resetkitty.com/">重置日历</a> &nbsp;·&nbsp;
  <a href="https://resetkitty.com/#mail">订阅邮件提醒</a>
</p>

<p align="center">
  <img src="mangge.gif" width="660" alt="满格挥爪、玩毛线、敲键盘、抱电池、送爱心、打盹。">
</p>

## 带满格回家

可选 9 种语言，默认跟随系统语言。

| 下载 | 系统要求 |
| --- | --- |
| [**Windows x64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Windows-x64.exe) | Windows 10/11 · 64 位 |
| [**Mac · ARM64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-arm64.zip) | Apple 芯片 · macOS 11+ |
| [**Mac · Intel**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-x64.zip) | macOS 10.15+ |
| [**Linux**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Linux-x64) | x64 · glibc 2.38+ · X11 或 XWayland · libxcb.so.1 |

[v1.8.7 测试版说明](https://github.com/ResetKitty/ResetKitty/releases/tag/v1.8.7) · [SHA-256 校验清单](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/SHA256SUMS) · [源码](desktop/) · [GPLv3](LICENSE)

测试版没有发布者签名，Mac 版未经公证。系统可能会拦截，请核对下载来源并保留系统安全保护。

## 第一次使用

1. Windows 双击 EXE。Mac 解压后打开 ResetKitty.app。Linux 在文件属性中允许执行，再打开。
2. 想查看个人额度，先在本机登录 Codex，再开启「**个人额度与提醒**」，选好提醒后点「**开始使用**」。
3. 拖动满格就能换位置。左键点一下和它玩，右键可以打开「**提醒设置**」或调整小猫大小。

小猫下方的进度条显示**还剩多少**。默认**用到 80% 和 95%** 时，满格会提醒你。5 小时额度和周额度可以分开设置，也可以单独开启「5 小时额度恢复时提醒」。

<p align="center">
  <img src="media/zh-used.png" width="228" alt="5 小时额度已用 85%，还剩 15%。">
  <img src="media/zh-ready.png" width="228" alt="5 小时额度已恢复，周额度还剩 66%。">
</p>
<p align="center"><em>提醒示例 · 5 小时额度已用 85% 和恢复可用时的模拟画面</em></p>

<details>
<summary><strong>为什么没有显示额度？</strong></summary>

满格会先找本机的 Codex CLI。找不到时，可以选择兼容的本机客户端，或手动指定可信的 Codex 程序。客户端返回哪些额度周期，满格就显示哪些。只登录网页版可能读不到用量。

</details>

<details>
<summary><strong>哪些信息会留在本机？</strong></summary>

个人额度默认关闭。开启后，已登录的本机 Codex 客户端通常每 5 分钟向 OpenAI 查询一次用量。额度读数留在这台电脑上。

公开重置提醒和版本检查默认开启，分别每分钟和每天访问一次 [resetkitty.com](https://resetkitty.com/)。网站会收到 IP 地址等常规连接信息。

</details>

<details>
<summary><strong>如何卸载？</strong></summary>

右键满格，选择「提醒设置」→「送小猫回自己家」。确认后，重置喵会清除设置和本程序的启动项，尝试将应用移入回收站。如果系统不允许，请按提示手动移除。

</details>
