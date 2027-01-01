<p align="center" dir="ltr"><sub>
  <a href="../README.md">English</a> &nbsp; <a href="../README.zh-CN.md">简体中文</a> &nbsp; <strong>Español</strong> &nbsp; <a href="README.ja.md">日本語</a> &nbsp; <a href="README.ko.md">한국어</a> &nbsp; <a href="README.ar.md">العربية</a> &nbsp; <a href="README.fr.md">Français</a> &nbsp; <a href="README.de.md">Deutsch</a> &nbsp; <a href="README.pt-BR.md">Português (BR)</a>
</sub></p>

<h1 align="center"><img src="../media/kitty.png" width="36" height="36" alt="" align="absmiddle"> ResetKitty</h1>

<p align="center">
  <strong>Mǎngé es un gato de escritorio que te muestra cuánta cuota de Codex te queda.</strong><br>
  Gratis y sin registro.
</p>

<p align="center">
  <a href="https://resetkitty.com/">Calendario de reinicios</a> &nbsp;·&nbsp;
  <a href="https://resetkitty.com/#mail">Avisos por correo</a>
</p>

<p align="center">
  <img src="../mangge.gif" width="660" alt="Mǎngé saluda, juega, escribe y duerme.">
</p>

## Llévate a Mǎngé a casa

Puedes elegir entre 9 idiomas. Por defecto, la aplicación usa el idioma del sistema.

| Descarga | Requisitos del sistema |
| --- | --- |
| [**Windows x64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Windows-x64.exe) | Windows 10/11 · 64 bits |
| [**Mac · ARM64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-arm64.zip) | Chip de Apple · macOS 11+ |
| [**Mac · Intel**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-x64.zip) | macOS 10.15+ |
| [**Linux**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Linux-x64) | x64 · glibc 2.38+ · X11 o XWayland · libxcb.so.1 |

[Beta v1.8.7](https://github.com/ResetKitty/ResetKitty/releases/tag/v1.8.7) · [Sumas de verificación SHA-256](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/SHA256SUMS) · [Código fuente](../desktop/) · [GPLv3](../LICENSE)

Esta beta no tiene firma digital. Las versiones para Mac tampoco están notarizadas. Es posible que el sistema bloquee la aplicación. Comprueba el origen de la descarga y mantén activadas las protecciones del sistema.

## Primeros pasos

1. En Windows, haz doble clic en el EXE. En Mac, descomprime el archivo y abre ResetKitty.app. En Linux, permite la ejecución en las propiedades del archivo y ábrelo.
2. Para ver tu cuota, inicia sesión en Codex en este equipo, activa **Seguir mi cuota**, elige los avisos y pulsa **Empezar**.
3. Arrastra a Mǎngé para moverlo. Haz clic para jugar o clic derecho para cambiar su tamaño o abrir **Ajustes**.

Las barras muestran **cuánta cuota te queda**. Por defecto, Mǎngé te avisa al usar el **80% y el 95%**. Puedes configurar por separado los avisos de cinco horas y los semanales, y pedir que te avise cuando recuperes la cuota de cinco horas.

<p align="center" dir="ltr">
  <img src="../media/es-used.png" width="300" alt="Cuota de cinco horas al 85% de uso.">
  <img src="../media/es-ready.png" width="300" alt="Cuota de cinco horas restablecida.">
</p>
<p align="center"><em>Ejemplos con datos simulados · 85% usado y cuota de cinco horas restablecida</em></p>

<details>
<summary><strong>¿Por qué no veo mi cuota?</strong></summary>

Mǎngé busca primero Codex CLI. Si no lo encuentra, elige un cliente local compatible o indica la ruta a un ejecutable de Codex de confianza. Solo se muestran los límites que comunica el cliente. Iniciar sesión en la web puede no ser suficiente.

</details>

<details>
<summary><strong>¿Qué datos se quedan en mi equipo?</strong></summary>

El seguimiento de cuota está desactivado por defecto. Si lo activas, el cliente local de Codex en el que has iniciado sesión suele consultar tu uso con OpenAI cada cinco minutos. Los datos de cuota se quedan en tu equipo.

Los avisos de reinicios públicos y la búsqueda de actualizaciones están activados por defecto. La aplicación consulta [resetkitty.com](https://resetkitty.com/) cada minuto para los avisos y una vez al día para las actualizaciones. El sitio recibe datos de conexión habituales, como tu dirección IP.

</details>

<details>
<summary><strong>¿Cómo desinstalo ResetKitty?</strong></summary>

Haz clic derecho en Mǎngé y elige **Ajustes** → **Despedir al gatito**. Al confirmar, ResetKitty borra sus ajustes y su entrada de inicio automático e intenta mover la aplicación a la papelera. Si no puede, sigue las instrucciones en pantalla.

</details>
