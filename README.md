<p align="center" dir="ltr"><sub>
  <strong>English</strong> &nbsp; <a href="README.zh-CN.md">简体中文</a> &nbsp; <a href="docs/README.es.md">Español</a> &nbsp; <a href="docs/README.ja.md">日本語</a> &nbsp; <a href="docs/README.ko.md">한국어</a> &nbsp; <a href="docs/README.ar.md">العربية</a> &nbsp; <a href="docs/README.fr.md">Français</a> &nbsp; <a href="docs/README.de.md">Deutsch</a> &nbsp; <a href="docs/README.pt-BR.md">Português (BR)</a>
</sub></p>

<h1 align="center"><img src="media/kitty.png" width="36" height="36" alt="" align="absmiddle"> ResetKitty</h1>

<p align="center">
  <strong>Meet Mǎngé, a desktop cat that tracks your Codex quota.</strong><br>
  Free to use. No sign-up required.
</p>

<p align="center">
  <a href="https://resetkitty.com/">Reset calendar</a> &nbsp;·&nbsp;
  <a href="https://resetkitty.com/#mail">Email alerts</a>
</p>

<p align="center">
  <img src="mangge.gif" width="660" alt="Mǎngé waves, plays with yarn, types, recharges, offers a heart and takes a nap.">
</p>

## Take Mǎngé home

The app supports 9 languages and uses your system language by default.

| Download | System requirements |
| --- | --- |
| [**Windows x64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Windows-x64.exe) | Windows 10/11 · 64-bit |
| [**Mac · ARM64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-arm64.zip) | Apple silicon · macOS 11+ |
| [**Mac · Intel**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-x64.zip) | macOS 10.15+ |
| [**Linux**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Linux-x64) | x64 · glibc 2.38+ · X11 or XWayland · libxcb.so.1 |

[Beta v1.8.7](https://github.com/ResetKitty/ResetKitty/releases/tag/v1.8.7) · [SHA-256 checksums](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/SHA256SUMS) · [Source](desktop/) · [GPLv3](LICENSE)

This beta is unsigned. The Mac builds are not notarized. Your system may block the app. Check the source and keep your security protections on.

## First steps

1. Windows users can open the EXE directly. On Mac, unzip and open ResetKitty.app. On Linux, allow execution in file properties before opening.
2. To see your quota, sign in to Codex on this computer, enable **Track my quota**, choose your alerts and select **Start**.
3. Drag Mǎngé anywhere. Click to play. Right-click to resize the cat or open **Settings**.

The bars show **how much you have left**. Alerts start at **80% and 95% used** by default. Adjust each limit separately, or turn on a reminder for when your five-hour quota returns.

<p align="center">
  <img src="media/en-used.png" width="300" alt="85% used leaves 15% of the five-hour quota.">
  <img src="media/en-ready.png" width="300" alt="The five-hour quota is back at 100%. Weekly quota is at 66%.">
</p>
<p align="center"><em>Sample alerts with simulated usage · 85% used and 100% restored.</em></p>

<details>
<summary><strong>What if I don’t see my quota?</strong></summary>

ResetKitty looks for Codex CLI first. If detection fails, choose a compatible local Codex client or browse to a trusted Codex executable. You’ll only see the limits that client reports. Signing in on the web alone may leave the bars empty.

</details>

<details>
<summary><strong>What stays local?</strong></summary>

Personal tracking is off by default. When enabled, your signed-in Codex client normally checks usage with OpenAI every five minutes. ResetKitty never sends your quota readings to its servers.

Public reset alerts and update checks are on by default. They contact [resetkitty.com](https://resetkitty.com/) once a minute and once a day, respectively. The site receives normal connection data such as your IP address.

</details>

<details>
<summary><strong>How do I remove ResetKitty?</strong></summary>

Right-click Mǎngé and choose **Settings → Send Kitty home**. After confirmation, ResetKitty clears its settings and startup entry and tries to move the app to the Trash. If that fails, follow the on-screen instructions.

</details>
