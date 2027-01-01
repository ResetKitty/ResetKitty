<p align="center" dir="ltr"><sub>
  <a href="../README.md">English</a> &nbsp; <a href="../README.zh-CN.md">简体中文</a> &nbsp; <a href="README.es.md">Español</a> &nbsp; <a href="README.ja.md">日本語</a> &nbsp; <a href="README.ko.md">한국어</a> &nbsp; <a href="README.ar.md">العربية</a> &nbsp; <a href="README.fr.md">Français</a> &nbsp; <strong>Deutsch</strong> &nbsp; <a href="README.pt-BR.md">Português (BR)</a>
</sub></p>

<h1 align="center"><img src="../media/kitty.png" width="36" height="36" alt="" align="absmiddle"> ResetKitty</h1>

<p align="center">
  <strong>Die Desktop-Katze Mǎngé behält dein Codex-Kontingent im Blick.</strong><br>
  Kostenlos und ohne Registrierung.
</p>

<p align="center">
  <a href="https://resetkitty.com/">Reset-Kalender</a> &nbsp;·&nbsp;
  <a href="https://resetkitty.com/#mail">E-Mail-Hinweise</a>
</p>

<p align="center">
  <img src="../mangge.gif" width="660" alt="Mǎngé winkt, spielt, tippt und schläft.">
</p>

## Hol Mǎngé zu dir nach Hause

Die Desktop-App unterstützt neun Sprachen und übernimmt standardmäßig die Systemsprache.

| Download | Anforderungen |
| --- | --- |
| [**Windows x64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Windows-x64.exe) | Windows 10/11 · 64 Bit |
| [**Mac · ARM64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-arm64.zip) | Apple-Chip · macOS 11+ |
| [**Mac · Intel**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-x64.zip) | macOS 10.15+ |
| [**Linux**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Linux-x64) | x64 · glibc 2.38+ · X11 oder XWayland · libxcb.so.1 |

[Hinweise zur Beta v1.8.7](https://github.com/ResetKitty/ResetKitty/releases/tag/v1.8.7) · [SHA-256-Prüfsummen](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/SHA256SUMS) · [Quellcode](../desktop/) · [GPLv3](../LICENSE)

Diese Beta ist nicht signiert. Die Mac-Versionen sind nicht von Apple notarisiert. Dein System kann die App blockieren. Prüfe die Downloadquelle und lass die Schutzfunktionen deines Systems aktiviert.

## Erste Schritte

1. Öffne unter Windows die EXE-Datei per Doppelklick. Entpacke auf dem Mac das Archiv und öffne ResetKitty.app. Erlaube unter Linux zuerst in den Dateieigenschaften die Ausführung und öffne dann die Datei.
2. Um dein Kontingent zu sehen, melde dich auf diesem Computer bei Codex an. Aktiviere **Kontingent verfolgen**, wähle deine Benachrichtigungen aus und klicke auf **Starten**.
3. Zieh Mǎngé an die gewünschte Stelle. Mit einem Linksklick spielst du mit der Katze. Per Rechtsklick kannst du ihre Größe ändern oder die **Einstellungen** öffnen.

Die Balken unter Mǎngé zeigen, **wie viel dir noch bleibt**. Standardmäßig meldet sich Mǎngé, wenn du **80% und 95%** verbraucht hast. Die Schwellen für das Fünf-Stunden-Kontingent und das Wochenkontingent kannst du getrennt einstellen. Du kannst dich auch benachrichtigen lassen, sobald dein Fünf-Stunden-Kontingent wieder verfügbar ist.

<p align="center" dir="ltr">
  <img src="../media/de-used.png" width="300" alt="85 % des Fünf-Stunden-Kontingents verbraucht.">
  <img src="../media/de-ready.png" width="300" alt="Das Fünf-Stunden-Kontingent ist wieder verfügbar.">
</p>
<p align="center"><em>Beispielmeldungen zum Fünf-Stunden-Kontingent mit simulierten Werten · 85% verbraucht, dann wieder 100% verfügbar.</em></p>

<details>
<summary><strong>Warum sehe ich mein Kontingent nicht?</strong></summary>

ResetKitty sucht zuerst auf deinem Computer nach der Codex CLI. Wird sie nicht gefunden, wähle einen kompatiblen lokalen Codex-Client oder gib den Pfad zu einer vertrauenswürdigen ausführbaren Codex-Datei an. Es werden nur die Kontingente angezeigt, die der Client meldet. Eine Anmeldung im Browser allein reicht möglicherweise nicht aus.

</details>

<details>
<summary><strong>Welche Daten bleiben auf meinem Computer?</strong></summary>

Die Erfassung deines Kontingents ist standardmäßig ausgeschaltet. Wenn du sie aktivierst, fragt der Codex-Client, bei dem du angemeldet bist, in der Regel alle fünf Minuten deinen Verbrauch bei OpenAI ab. Die Messwerte bleiben auf deinem Computer.

Benachrichtigungen zu öffentlichen Resets und die Suche nach Updates sind standardmäßig aktiviert. ResetKitty ruft [resetkitty.com](https://resetkitty.com/) für die Benachrichtigungen einmal pro Minute und für Updates einmal täglich auf. Die Website erhält übliche Verbindungsdaten wie deine IP-Adresse.

</details>

<details>
<summary><strong>Wie deinstalliere ich ResetKitty?</strong></summary>

Klicke mit der rechten Maustaste auf Mǎngé und wähle **Einstellungen** → **Katze heimschicken**. Nach deiner Bestätigung löscht ResetKitty seine Einstellungen und den eigenen Autostarteintrag und versucht, die App in den Papierkorb zu verschieben. Falls das nicht klappt, folge den Hinweisen auf dem Bildschirm.

</details>
