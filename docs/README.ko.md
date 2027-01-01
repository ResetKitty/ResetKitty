<p align="center" dir="ltr"><sub>
  <a href="../README.md">English</a> &nbsp; <a href="../README.zh-CN.md">简体中文</a> &nbsp; <a href="README.es.md">Español</a> &nbsp; <a href="README.ja.md">日本語</a> &nbsp; <strong>한국어</strong> &nbsp; <a href="README.ar.md">العربية</a> &nbsp; <a href="README.fr.md">Français</a> &nbsp; <a href="README.de.md">Deutsch</a> &nbsp; <a href="README.pt-BR.md">Português (BR)</a>
</sub></p>

<h1 align="center"><img src="../media/kitty.png" width="36" height="36" alt="" align="absmiddle"> ResetKitty</h1>

<p align="center">
  <strong>바탕 화면 고양이 Mǎngé가 남은 Codex 사용 한도를 알려 줍니다.</strong><br>
  가입 없이 무료로 사용할 수 있습니다.
</p>

<p align="center">
  <a href="https://resetkitty.com/">초기화 캘린더</a> &nbsp;·&nbsp;
  <a href="https://resetkitty.com/#mail">이메일 알림 구독</a>
</p>

<p align="center">
  <img src="../mangge.gif" width="660" alt="인사하고 실뭉치로 놀다가 낮잠을 자는 Mǎngé.">
</p>

## Mǎngé를 집으로 데려오기

데스크톱 앱은 9개 언어를 지원하며 기본적으로 시스템 언어를 따릅니다.

| 다운로드 | 시스템 요구 사항 |
| --- | --- |
| [**Windows x64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Windows-x64.exe) | Windows 10/11 · 64비트 |
| [**Mac · ARM64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-arm64.zip) | Apple Silicon · macOS 11+ |
| [**Mac · Intel**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-x64.zip) | macOS 10.15+ |
| [**Linux**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Linux-x64) | x64 · glibc 2.38+ · X11 또는 XWayland · libxcb.so.1 |

[베타 버전 v1.8.7 릴리스 노트](https://github.com/ResetKitty/ResetKitty/releases/tag/v1.8.7) · [SHA-256 체크섬 목록](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/SHA256SUMS) · [소스 코드](../desktop/) · [GPLv3](../LICENSE)

이 베타 버전은 서명되지 않았으며 Mac 버전은 공증도 받지 않았습니다. 시스템에서 실행을 차단할 수 있습니다. 다운로드 출처를 확인하고 시스템 보안 기능을 켜 두세요.

## 처음 사용하기

1. Windows에서는 EXE 파일을 더블 클릭하세요. Mac에서는 압축을 풀고 ResetKitty.app을 여세요. Linux에서는 파일 속성에서 실행을 허용한 뒤 여세요.
2. 사용 한도를 보려면 이 컴퓨터에서 Codex에 로그인하고 **내 한도 확인**을 켜세요. 원하는 알림을 선택한 뒤 **시작**을 누르세요.
3. Mǎngé를 원하는 위치로 드래그하세요. 왼쪽 버튼으로 클릭하면 함께 놀 수 있고, 오른쪽 버튼으로 클릭하면 **설정**을 열거나 고양이 크기를 조절할 수 있습니다.

고양이 아래 막대는 **남은 한도**를 보여 줍니다. 기본적으로 한도를 **80%와 95% 사용했을 때** 알림이 표시됩니다. 5시간 한도와 주간 한도는 따로 설정할 수 있고, ‘5시간 한도가 복구되면 알림’도 켤 수 있습니다.

<p align="center" dir="ltr">
  <img src="../media/ko-used.png" width="300" alt="5시간 한도 85% 사용.">
  <img src="../media/ko-ready.png" width="300" alt="5시간 한도 복구.">
</p>
<p align="center"><em>알림 예시 · 5시간 한도를 85% 사용했을 때와 다시 사용할 수 있게 됐을 때의 모의 화면</em></p>

<details>
<summary><strong>사용 한도가 표시되지 않으면 어떻게 하나요?</strong></summary>

Mǎngé는 먼저 이 컴퓨터에서 Codex CLI를 찾습니다. 찾지 못하면 컴퓨터에 설치된 호환 클라이언트를 선택하거나 신뢰할 수 있는 Codex 실행 파일을 직접 지정하세요. 클라이언트가 제공하는 한도만 표시됩니다. 웹에서만 로그인한 경우 사용량을 확인하지 못할 수 있습니다.

</details>

<details>
<summary><strong>어떤 정보가 내 컴퓨터에만 남나요?</strong></summary>

개인 한도 확인은 기본적으로 꺼져 있습니다. 켜면 이 컴퓨터에서 로그인한 Codex 클라이언트가 보통 5분마다 OpenAI에 사용량을 조회합니다. 조회한 한도 정보는 ResetKitty 서버로 전송되지 않습니다.

공개 초기화 알림과 업데이트 확인은 기본적으로 켜져 있습니다. 초기화 알림은 1분에 한 번, 업데이트는 하루에 한 번 [resetkitty.com](https://resetkitty.com/)에 접속해 확인합니다. 이때 사이트에는 IP 주소 등 일반적인 접속 정보가 전달됩니다.

</details>

<details>
<summary><strong>ResetKitty를 삭제하려면 어떻게 하나요?</strong></summary>

Mǎngé를 마우스 오른쪽 버튼으로 클릭하고 **설정** → **고양이 집에 보내기**를 선택하세요. 확인하면 ResetKitty가 설정과 자동 시작 항목을 삭제하고 앱을 휴지통으로 옮깁니다. 옮길 수 없는 경우 화면 안내에 따라 직접 삭제하세요.

</details>
