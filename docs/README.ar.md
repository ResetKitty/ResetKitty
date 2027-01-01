<p align="center" dir="ltr"><sub>
  <a href="../README.md">English</a> &nbsp; <a href="../README.zh-CN.md">简体中文</a> &nbsp; <a href="README.es.md">Español</a> &nbsp; <a href="README.ja.md">日本語</a> &nbsp; <a href="README.ko.md">한국어</a> &nbsp; <strong>العربية</strong> &nbsp; <a href="README.fr.md">Français</a> &nbsp; <a href="README.de.md">Deutsch</a> &nbsp; <a href="README.pt-BR.md">Português (BR)</a>
</sub></p>

<div dir="rtl">

<h1 align="center"><img src="../media/kitty.png" width="36" height="36" alt="" align="absmiddle"> ResetKitty</h1>

<p align="center">
  <strong>Mǎngé قط على سطح المكتب يريك كم تبقّى من حصتك في Codex.</strong><br>
  مجاني ولا يحتاج إلى تسجيل.
</p>

<p align="center">
  <a href="https://resetkitty.com/">تقويم تجديد الحصة</a> &nbsp;·&nbsp;
  <a href="https://resetkitty.com/#mail">تنبيهات بالبريد الإلكتروني</a>
</p>

<p align="center">
  <img src="../mangge.gif" width="660" alt="القط يلوّح ويلعب ويكتب ويغفو.">
</p>

## خذ Mǎngé معك إلى البيت

يمكنك الاختيار من بين 9 لغات. يستخدم التطبيق لغة النظام تلقائيًا.

| التنزيل | متطلبات النظام |
| --- | --- |
| [**Windows x64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Windows-x64.exe) | Windows 10/11 · 64 بت |
| [**Mac · ARM64**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-arm64.zip) | شريحة Apple · macOS 11+&lrm; |
| [**Mac · Intel**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-macOS-x64.zip) | macOS 10.15+&lrm; |
| [**Linux**](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/ResetKitty-Linux-x64) | x64 · glibc 2.38+&lrm; · X11 أو XWayland · libxcb.so.1 |

[الإصدار التجريبي v1.8.7](https://github.com/ResetKitty/ResetKitty/releases/tag/v1.8.7) · [قيم التحقق SHA-256](https://github.com/ResetKitty/ResetKitty/releases/download/v1.8.7/SHA256SUMS) · [المصدر](../desktop/) · [GPLv3](../LICENSE)

هذا الإصدار التجريبي غير موقّع رقميًا، ولم توثّق Apple نسختَي Mac. قد يمنع النظام تشغيل التطبيق. تحقّق من مصدر التنزيل وأبقِ وسائل حماية النظام مفعّلة.

## الخطوات الأولى

1. في Windows، انقر مرتين على ملف EXE. في Mac، فكّ ضغط الملف وافتح ResetKitty.app. في Linux، اسمح بتشغيل الملف من خصائصه ثم افتحه.
2. لرؤية حصتك، سجّل الدخول إلى Codex على هذا الجهاز، وفعّل **متابعة حصتي**، واختر تنبيهاتك ثم اضغط على **ابدأ**.
3. اسحب القط لنقله وانقر عليه للّعب معه. انقر بزر الفأرة الأيمن لتغيير حجمه أو لفتح **الإعدادات**.

تعرض الأشرطة **ما تبقّى من حصتك**. ينبهك القط تلقائيًا عند استهلاك **80% ثم 95%**. يمكنك ضبط تنبيهات حصة الخمس ساعات والحصة الأسبوعية بشكل منفصل، وتفعيل تنبيه عند عودة حصة الخمس ساعات.

<p align="center" dir="ltr">
  <img src="../media/ar-used.png" width="300" alt="استهلاك 85% من حصة الخمس ساعات.">
  <img src="../media/ar-ready.png" width="300" alt="عودة حصة الخمس ساعات.">
</p>
<p align="center"><em>مثالان ببيانات تجريبية · استهلاك 85% ثم عودة حصة الخمس ساعات</em></p>

<details>
<summary><strong>لماذا لا تظهر حصتي؟</strong></summary>

يبحث التطبيق أولًا عن Codex CLI. إن لم يجده، اختر عميلًا محليًا متوافقًا أو حدّد مسار ملف Codex التنفيذي الموثوق. لا تظهر إلا الحصص التي يرسلها العميل. قد لا يكفي تسجيل الدخول عبر المتصفح وحده.

</details>

<details>
<summary><strong>ما البيانات التي تبقى على جهازي؟</strong></summary>

تتبع الحصة الشخصية معطّل افتراضيًا. عند تفعيله، يستعلم عميل Codex المحلي الذي سجّلت الدخول إليه عن استخدامك من OpenAI كل خمس دقائق عادةً. تبقى قراءات حصتك على جهازك.

تنبيهات التجديد العام والتحقق من التحديثات مفعّلان افتراضيًا. يتصل التطبيق بموقع [resetkitty.com](https://resetkitty.com/) كل دقيقة للتحقق من التجديد ومرة كل يوم للتحقق من التحديثات. يتلقى الموقع بيانات الاتصال المعتادة مثل عنوان IP.

</details>

<details>
<summary><strong>كيف أزيل التطبيق؟</strong></summary>

انقر بزر الفأرة الأيمن على القط واختر **الإعدادات** ثم **إعادة القط إلى بيته**. بعد التأكيد، يمسح التطبيق إعداداته ويحذف نفسه من قائمة بدء التشغيل ويحاول الانتقال إلى سلة المهملات. إذا تعذّر ذلك، اتبع التعليمات على الشاشة.

</details>

</div>
