<p align="center" dir="ltr"><sub>
  <a href="../README.md">English</a> &nbsp; <a href="../README.zh-CN.md">简体中文</a> &nbsp; <a href="README.es.md">Español</a> &nbsp; <a href="README.ja.md">日本語</a> &nbsp; <a href="README.ko.md">한국어</a> &nbsp; <a href="README.ar.md">العربية</a> &nbsp; <strong>Français</strong> &nbsp; <a href="README.de.md">Deutsch</a> &nbsp; <a href="README.pt-BR.md">Português (BR)</a>
</sub></p>

<h1 align="center"><img src="../media/kitty.png" width="36" height="36" alt="" align="absmiddle"> ResetKitty</h1>

<p align="center">
  <strong>Mǎngé, le petit chat de votre bureau, garde un œil sur votre quota Codex.</strong><br>
  Gratuit, sans inscription.
</p>

<p align="center">
  <a href="https://resetkitty.com/">Calendrier des réinitialisations</a> &nbsp;·&nbsp;
  <a href="https://resetkitty.com/#mail">Alertes par e-mail</a>
</p>

<p align="center">
  <img src="../mangge.gif" width="660" alt="Mǎngé fait coucou, joue, tape au clavier et fait la sieste.">
</p>

## Emmenez Mǎngé chez vous

L’application de bureau est disponible en neuf langues et utilise par défaut celle du système.

| Téléchargement | Configuration requise |
| --- | --- |
| [**Windows x64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Windows-x64.exe) | Windows 10/11 · 64 bits |
| [**Mac · ARM64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-arm64.zip) | Puce Apple · macOS 11+ |
| [**Mac · Intel**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-x64.zip) | macOS 10.15+ |
| [**Linux**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Linux-x64) | x64 · glibc 2.38+ · X11 ou XWayland · libxcb.so.1 |

[Notes de la version bêta v1.8.7](https://github.com/ResetKitty/ResetKitty/releases/tag/v1.8.7) · [Sommes de contrôle SHA-256](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/SHA256SUMS) · [Code source](../desktop/) · [GPLv3](../LICENSE)

Cette version bêta n’est pas signée. Les versions Mac ne sont pas notariées par Apple. Votre système peut bloquer l’application. Vérifiez la source du téléchargement et laissez les protections du système activées.

## Premiers pas

1. Sous Windows, double-cliquez sur le fichier EXE. Sur Mac, décompressez l’archive et ouvrez ResetKitty.app. Sous Linux, autorisez l’exécution du fichier dans ses propriétés avant de l’ouvrir.
2. Pour afficher votre quota, connectez-vous à Codex sur cet ordinateur. Activez **Suivre mon quota**, choisissez vos alertes et cliquez sur **Commencer**.
3. Faites glisser Mǎngé pour le déplacer. Un clic gauche pour jouer, un clic droit pour changer sa taille ou ouvrir les **Réglages**.

Les barres sous Mǎngé indiquent **le quota restant**. Par défaut, Mǎngé vous avertit à **80% puis 95%** de consommation. Vous pouvez régler séparément les alertes pour le quota de cinq heures et le quota hebdomadaire, ou demander à être averti dès que le quota de cinq heures est de nouveau disponible.

<p align="center" dir="ltr">
  <img src="../media/fr-used.png" width="300" alt="85 % du quota de cinq heures utilisé.">
  <img src="../media/fr-ready.png" width="300" alt="Quota de cinq heures rétabli.">
</p>
<p align="center"><em>Exemples d’alertes simulées pour le quota de cinq heures · 85% utilisés, puis 100% disponibles.</em></p>

<details>
<summary><strong>Pourquoi mon quota ne s’affiche-t-il pas ?</strong></summary>

ResetKitty cherche d’abord Codex CLI sur cet ordinateur. Si la détection échoue, sélectionnez un client Codex local compatible ou indiquez le chemin d’un exécutable Codex de confiance. Seuls les quotas signalés par le client s’affichent. Se connecter uniquement dans le navigateur ne suffit pas toujours.

</details>

<details>
<summary><strong>Quelles données restent sur mon ordinateur ?</strong></summary>

Le suivi de votre quota est désactivé par défaut. Une fois le suivi activé, votre client Codex connecté interroge généralement OpenAI toutes les cinq minutes pour connaître votre consommation. Ces relevés restent sur votre ordinateur.

Les alertes de réinitialisation publique et la recherche de mises à jour sont activées par défaut. ResetKitty consulte [resetkitty.com](https://resetkitty.com/) chaque minute pour les alertes et une fois par jour pour les mises à jour. Le site reçoit les données de connexion habituelles, dont votre adresse IP.

</details>

<details>
<summary><strong>Comment désinstaller ResetKitty ?</strong></summary>

Faites un clic droit sur Mǎngé et choisissez **Réglages** → **Raccompagner le chat**. Après confirmation, ResetKitty efface ses réglages, supprime son entrée de démarrage automatique et tente de placer l’application dans la corbeille. En cas d’échec, suivez les instructions à l’écran.

</details>
