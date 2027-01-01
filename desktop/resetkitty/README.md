# ResetKitty 1.8.7 · 免费预览版

## 建议系统

- Windows 10 / 11（64 位，x64）
- macOS 11 或更高版本（Apple 芯片），macOS 10.15 或更高版本（Intel）
- Linux x64，glibc 2.38 或更高版本，需要 X11 或 XWayland 和 libxcb.so.1

以上是建议运行环境。Windows 和 macOS 尚未在各版本真机上验证。

## 桌面小猫

无需注册 ResetKitty。首次打开就是提醒设置，选好后点「开始使用」直接回到桌面。以后右键小猫，选择「提醒设置」打开面板，右上角可查看历史。返回时保留尚未保存的内容。点「保存」应用改动，关闭窗口或按 Esc 放弃未保存的提醒设置。进度条显示、语言和大小直接生效。

Windows 双击 .exe，macOS 解压后打开 ResetKitty.app，Linux 允许文件执行后双击打开。各平台只需保留应用本身。Windows 和 Linux 启动时将运行组件临时解包，正常退出后自动清理。设置保存在系统用户目录。Linux 需要 X11 或 XWayland，阿拉伯文在 Linux 上使用系统 FriBidi。预览包没有发布者签名，macOS 版也未公证，系统可能阻止启动。单独的源码包需要带 Tk 的 Python 3.10+，可用 Start 脚本启动。

- 同一平台包内置 English、简体中文、Español、日本語、한국어、العربية、Français、Deutsch 和 Português (BR)。默认每次启动跟随系统语言，未匹配时显示英语。手动选择会记住。面板右上角可以切回「跟随系统」。
- 拖动小猫可记住位置。左键轻点小猫，它会朝指针伸出爪子，松爪后回到原位。关闭动画时仅短暂显示一个举爪表情。点击面板中的小猫轮看 5 个新动作。悬停在选项文字或开关上查看说明。右键菜单可调大小、打开设置、最小化到托盘、访问网站或退出。
- 点击额度每行右侧的小眼睛，独立显示或隐藏小猫下方的进度条。默认显示有读数的 5 小时和每周剩余比例。两项都隐藏就只显示小猫。隐藏不影响提醒。显示两条时小猫的表情跟随剩余比例最低的周期，隐藏两条时仍按实际额度变化。
- 在「提醒设置」中分别选择 5 小时和每周提醒。每行用 + 增加提醒，× 删除，填写 1–100 的整数。点击别处、按回车或保存时，同一周期的重复比例会自动合并并按从小到大排列。5 小时和每周可以使用相同的比例。空白输入不会被当成新阈值。默认已用 80% 和 95% 时弹窗。首次读数超出阈值也会提示。一次跨多档合并提示。默认不提醒普通的 5 小时回升。同一账号的周额度回到 100% 或跨周期恢复时，提示「周额度已重置」。同一周期只恢复一部分时，显示剩余额度的变化，关闭每周开关即可静音。清空某行的百分比可停用该行的用量预警。关闭个人额度时会隐藏用量和到期提醒。若账号只返回一个周期，就只显示这一行。以上设置和显示哪个进度条相互独立。

- 可单独开启「5 小时额度恢复时提醒」。满格先看到 5 小时剩余为 0%，随后同一账号有新的可用余额、其他周期未耗尽且客户端明确允许普通使用时，才显示一次绿色云朵。周额度一起恢复时合并为一条恢复提示。已用百分比预警和恢复提醒可以分别开关。没有识别到账号或可用状态时不猜测。每 5 分钟读取一次，收到提醒可能晚于实际恢复。退出或换账号后重新观察。
- 收到绿色恢复提醒时，满格会抱着小电池，三道额纹依次亮起，轻跳一次。关闭动画后只显示一个静止表情。小电池是庆祝动作，实际剩余比例看下方的数字。摸摸或拖动可以随时打断动作，收进托盘后不会补播。
- 周额度用完时，仍有余额的 5 小时这一行变灰。悬停在小猫下方或设置里的进度条上，查看原因、上次更新时间和预计下次刷新。刷新时刻已过但新数据还没到，桌宠收起过期行，设置显示「待更新」。
- 额度时间默认跟随系统。点击「本地时间」可选常用城市、UTC 或「搜索全部时区…」。内置 418 个城市和地区的时区规则。可输入中文或英文城市名、时区名称（如 `America/New_York`）或当前偏移（如 `UTC+8`、`+05:45`）。搜「上海」会找到北京，搜「旧金山」会找到洛杉矶。点击一行或按回车立即保存，按 Esc 返回。切回「本地时间」即可继续跟随系统。
- 选择后按地区规则换算每个时刻，包括夏令时切换。当前偏移只用于筛选，提醒时间和检查频率不变。搜索在本机完成，无需定位或联网。公开日历的时区设置独立。

过期、时间倒退或同周期冲突的读数会被忽略。其他周期仅显示，只有 5 小时和每周用量会触发阈值提醒。旧客户端未提供账号标识时停用周回升提醒，换账号后请关闭再开启个人额度。

## 调整大小和查看提醒

- 首次设置完成后，右键小猫，选择「最小化到系统托盘」。macOS 使用屏幕顶部菜单栏。滚轮和右键菜单的减号只调节大小，在 50% 处停止。
- 托盘模式只保留一个图标，暂停动画，保持已开启的检查和临时提醒。点击图标恢复先前的大小和面板，再次双击同一份程序也能唤回。Linux 需要支持 XEmbed 的系统托盘，系统不支持时保留小猫。

- 右键小猫，点「小猫大小」旁的 − 或 + 连续调节，点百分比恢复 100%。完成首次设置后也可以在小猫上滚动，改动会立即保存。大小从 50% 到 200%，每次变化 25 个百分点。云朵里的文字保持原来的字号。
- 用量提醒只显示当前已用比例。点正文没有操作。点 × 可关闭提醒，或等 12 秒自动关闭。鼠标悬停时暂停计时，移开后继续。在设置面板右上角点「查看历史」。提醒用相对时间，重置券按剩余时间倒计，原始帖子的日期仍可在网站日历里核对。最近 40 条提醒只保存在内存中，可翻页或清空。退出、停用个人额度、更换来源或检测到账号切换时清空。
- 启用个人额度后，如果客户端返回可用重置券的明确到期时间，小猫会在到期前 24 小时内提醒。同一到期时间的券合并提醒，本次运行内去重。可在设置里单独关闭。小猫不会使用你的重置券。
- 小猫按最近 4 至 6 次读数估算还能使用多久。默认检查间隔下最快约 15 分钟出现。读数不足、用量不稳定或预计先到重置时间时隐藏。点击估算可用云朵再看一次。改变使用强度会影响结果。
- 这两项功能复用同一次额度查询，不增加轮询或模型调用。此版本不接入会话完成通知。

## 数据和更新

个人额度和登录自启动默认关闭。开启「个人额度与提醒」后会先通过自动识别到的 CLI 读取一次，按真实周期显示进度条、眼睛开关和提醒。未发现 5 小时周期时隐藏所有 5 小时选项。点「开始使用」或「保存」后，每 5 分钟通过所选本机 Codex 的只读接口向 OpenAI 查询已用比例、周期长度和重置时间。不会发送聊天请求。程序只保留短期读数和提醒用于比较，短时变化可能漏掉。

已识别 CLI 时无需填写路径。如果没有找到可用程序，点「浏览」或粘贴本机已登录的 codex（Windows 为 codex.exe）的完整路径。有候选程序时也可以在来源列表选择「手动选择」。只选可信的原生可执行文件，脚本、快捷方式、软链接和命令都无法作为手动路径使用。不用输入密码、令牌、API 密钥或登录文件。保存时核对路径，手选的程序每次重新启动小猫时需要再次确认。取消后不会启动这个程序。点路径旁的 × 可关闭个人额度，继续使用桌宠。

打开设置会自动检测本机 Codex CLI、已知安装目录和 VS Code 扩展清单。优先识别 PATH 和本机常见安装位置的原生 Codex CLI。自动识别到 CLI 后直接显示额度，其他安装选项会隐藏。读取失败时可以重试或手动选择，自动读取恢复后选项会收起。已手动选择的来源仍可编辑。没有 CLI 且只有一个候选时先推荐该程序，多个时手选。额外程序首次使用前须确认路径。自动检测不会启动候选程序，不轮询多个账号。路径检查不能验证厂商签名，请仅选择自己信任的安装。切换选项不会登录或注销账号。显示所选程序实际返回的当前 ChatGPT 账号额度，未必与其他设备、远程工作区、桌面界面中正在使用的账号相同。没有兼容的程序、仅使用 API 密钥或登录失效时可能没有读数。更换账号后请关闭再开启个人额度，避免把两个账号的读数混在一起。

ResetKitty 不直接读取登录文件、聊天、项目文件或浏览器密码。所选程序使用自己的登录和网络连接。额度不会传给本站。网络访问会暴露来源 IP 等普通连接信息。公开重置功能每分钟检查一次 /api/resets，网站每 5 分钟检查消息，第一份快照不弹窗。仅新确认的重置会触发，个人到账取决于实际读数。自动版本检查每天访问一次 /api/version，只提示，不下载或安装。关闭两项即可停止自动访问本站。「立即检查」会主动刷新已启用的项目。

公开日历和版本检查使用 https://resetkitty.com。只有公开服务可用时才能查询。个人额度使用本机已登录的 Codex 客户端。

## 送小猫回自己家

打开「提醒设置」，选择「送小猫回自己家」。确认后，小猫会清除本机设置、位置和本副本的启动项并退出。如果系统无法回收程序，会弹窗显示路径，供你手动处理。如果确认框显示了程序路径，小猫会请求系统把这个文件或 Mac 应用移到回收站。同目录的其他文件、下载压缩包和 Codex 登录保持原样。共享版、源码版和无法核验的程序保留在原处。文件占用或系统没有回收站时，请退出后手动处理。Linux 使用系统 gio。移动应用前请先关闭登录启动。

## Desktop guide

No ResetKitty account is needed. The first window is Settings. Choose Start to return directly to the pet. Later, right-click Kitty and choose Settings. History opens in the same window and preserves unsaved edits when you return. Save applies edits. Close the window or press Esc to discard unsaved alert settings. Bar visibility, language and size change immediately.

Open the .exe on Windows, unzip and open ResetKitty.app on macOS, or allow execution and open the binary on Linux. Windows and Linux extract runtime files to a temporary directory and clean it on normal exit. Settings live in your user profile. Linux requires X11 or XWayland and uses system FriBidi for Arabic. The preview builds are unsigned and the macOS apps are not notarized. Your OS may block launch. Only the source ZIP needs Python 3.10+ with Tk.

Every platform package contains the same nine languages. The app follows the system language at launch, with English as the fallback. The top-right menu remembers a manual choice and lets you switch back to the system language. Drag to move. Left-click to play. Kitty reaches towards the pointer and returns to rest. With animation off, Kitty briefly shows a raised paw. Click the portrait to preview extra animations. Hover over controls for details.

Click the eye on each quota row to show or hide that bar under the cat. Both available periods show by default. Hide both to keep the cat alone. Notification settings are independent. In Settings, set separate 5-hour and weekly alerts from 1 to 100 percent used. Click + to add and × to remove. Click elsewhere, press Enter or save to merge duplicates and sort each period separately. The same percentage can still be used for both periods. Pausing between digits keeps the field where it is. The initial levels are 80% and 95%. An empty list silences usage warnings. Five-hour recovery alerts are off by default. A verified return to 100% or recovery across a weekly boundary shows “Weekly quota reset”. Partial recoveries in the same period show the change in remaining quota. After a successful reading, only the available periods appear. Turning off personal tracking hides the usage and credit alerts.

Enable the separate recovery switch to see a green bubble after your 5-hour balance reaches zero and the same account is confirmed usable again. A weekly limit can delay this notice. Only a new reading can trigger it. Detection depends on the existing five-minute checks. Restarting or switching accounts clears the pending notice.

The 5-hour row turns gray when the weekly quota is exhausted. Hover over a bar to see why, when it was checked and its scheduled reset. Choose a display zone in Settings. Local time follows your system. UTC and Beijing are available, along with Los Angeles where time zone data is present. Changing the display zone takes effect immediately and does not change alert timing.

Expired, out-of-order or ambiguous readings are ignored. Thresholds apply only to five-hour and weekly usage. Weekly recovery alerts require a matching account identifier.

After setup, right-click Kitty and choose Minimize to system tray (menu bar on macOS). Scrolling and the minus button stop at 50%. Enabled checks and temporary alerts continue. Click the icon to restore Kitty. Opening the same program again also brings it back. Linux needs an XEmbed-compatible tray. If no tray accepts the icon, Kitty stays visible.

Usage alerts show the current percentage used. Only the × dismisses an alert manually. The 12-second timer pauses while you hover over the alert. Clicking the text does nothing. Alerts use relative times and reset credits count down to expiry. Open History at the top of Settings. Right-click Kitty and use − or + next to Cat size. Click the percentage to restore 100%. After setup, changes are saved immediately. You can also scroll over Kitty for seven sizes from 50% to 200%. Bubble text stays readable. History shows up to 40 alerts in memory. Clear it anytime. Exiting, changing the client, switching a detected account or disabling personal checks clears it.

With personal checks enabled, available reset credits with a known expiration can trigger one warning per expiration in the last 24 hours, per session. Kitty never redeems credits. A time estimate appears after 4–6 steady readings if quota may run out before the reset. Click it for a bubble. Both features use the existing check without additional requests. This version does not monitor conversations.

Turn on Track my quota. If detection finds no client, browse for a trusted native codex executable (codex.exe on Windows) or paste its full path. When the default CLI works, Kitty shows your quota and hides the other sources. If the check fails, retry or choose Select manually. An explicit choice stays editable. Commands, scripts, shortcuts and symlinks cannot be entered manually. Sign in through Codex. Never paste credentials or a key into Kitty. A manually chosen path requires confirmation when saved and on each new launch of Kitty.

Personal checks and login launch are optional and disabled by default. Turning on tracking previews the actual periods reported by the detected CLI. No five-hour controls appear without a five-hour reading. After Start or Save, a local Codex client asks OpenAI for usage percentages, window durations and reset times every 5 minutes. Only the selected client's current ChatGPT limits are shown. Automatic discovery checks PATH and common native CLI locations. If no CLI is found, use Browse or click × beside the path to turn off tracking. Settings automatically checks known local installation paths and VS Code extension manifests. Detection does not run a client. If automatic discovery fails, a single candidate is suggested. Choose among multiple candidates and confirm any new executable before use. Select only trusted paths. This is not publisher verification. A bundled CLI may have different login state from its host app. API keys or remote environments may have no matching readings. After account changes, switch quota checks off and back on.

ResetKitty does not read chats, passwords or project files. Quota readings stay in memory and are never sent to this site. If enabled, website requests check for new confirmed resets every minute and versions daily. The tracker checks sources every five minutes. The first snapshot is silent. Public resets and account credit are separate. Updates are never installed automatically. Requests expose standard network information such as IP address. This preview uses the local tracker on port 18764. Personal checks work without it.

Settings → Send Kitty home clears preferences, position and this copy’s login item, then quits. If the confirmation shows a path, ResetKitty asks the system to move only that file or Mac app to the Trash. Linux uses gio. Shared, source and unverified copies stay in place. If the app is locked or Trash is unavailable, move it manually after exit. Nearby files, download archives and the Codex login stay untouched. Turn off launch at login before moving the app.
