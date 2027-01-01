# 重置喵 · ResetKitty

<p align="center">
  <img src="mangge.gif" width="720" alt="满格挥爪、玩毛线、敲键盘、抱电池、送爱心、打盹">
</p>

满格是一只显示 Codex 剩余额度的桌面橘猫。免费使用，无需注册重置喵。首次打开选好提醒，点「开始使用」。右键小猫可以调节大小或重新打开设置。

Mǎngé is a desktop cat that shows your remaining Codex quota. ResetKitty is free and needs no separate account. Choose your alerts and select **Start**. Right-click the cat to resize it or reopen Settings.

## 下载 · Downloads

在 **[Releases · v1.8.7](https://github.com/ResetKitty/ResetKitty/releases/tag/v1.8.7)** 中选择适合你电脑的一个文件。
Choose one file for your computer from **[Releases · v1.8.7](https://github.com/ResetKitty/ResetKitty/releases/tag/v1.8.7)**.

| 系统和处理器 · System and processor | 下载 · Download |
| --- | --- |
| Windows 10 / 11 · x64（64 位 / 64-bit） | [`ResetKitty-Windows-x64.exe`](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Windows-x64.exe) |
| macOS 11+ · Apple Silicon (arm64) | [`ResetKitty-macOS-arm64.zip`](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-arm64.zip) |
| macOS 10.15+ · Intel (x64) | [`ResetKitty-macOS-x64.zip`](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-x64.zip) |
| Linux x64 · glibc 2.38+ · X11 / XWayland · libxcb.so.1 | [`ResetKitty-Linux-x64`](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Linux-x64) |

Windows 双击 EXE。Mac 解压后打开 ResetKitty.app。Linux 需要 libxcb.so.1，请在文件属性中允许执行后打开。更新时先退出旧版。若更换安装目录，重新选择「开机登录后启动」并保存。

Open the EXE on Windows. On Mac, unzip and open ResetKitty.app. On Linux, install libxcb.so.1 if needed and allow execution in the file properties. Quit the previous version before upgrading. If you move the app, select **Launch at login** again and save.

测试版没有发布者签名，macOS 版未经公证。系统可能会阻止打开。请保留系统安全保护，先核实来源。可用 [`SHA256SUMS`](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/SHA256SUMS) 校验文件完整性。

These beta builds have no publisher signature. The Mac apps are not notarized. Your system may block launch. Keep system protections enabled and verify the source. Use [`SHA256SUMS`](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/SHA256SUMS) to check download integrity.

## 额度与隐私 · Quota and privacy

个人额度默认关闭。开启后，满格通过已登录的本机 Codex 客户端查询，显示客户端返回的额度周期。读数不会上传到重置喵。请勿发送密码、令牌或登录文件。

公开重置提醒与版本检查默认开启，分别每分钟和每天请求一次 [resetkitty.com](https://resetkitty.com/)。网站会收到 IP 地址等常规连接信息。两项均可在设置中关闭。公开重置消息不能确认个人额度已恢复。

Personal quota tracking is off by default. When enabled, Mǎngé queries your signed-in local Codex client and displays the quota windows it reports. Your readings stay off ResetKitty’s servers. Keep passwords, tokens and login files private.

Public reset alerts and version checks are on by default. The app contacts [resetkitty.com](https://resetkitty.com/) once a minute for confirmed resets and once a day for version checks. These requests share normal connection information such as your IP address. You can turn both off in Settings. Check your own quota to confirm when your account has been replenished.

独立项目，与 OpenAI 无隶属关系。
Independent project, unaffiliated with OpenAI.
