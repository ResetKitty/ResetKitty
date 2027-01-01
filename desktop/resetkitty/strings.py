"""Strings shipped with the app. No language pack or remote translation service."""
import ctypes
import locale
import os
import re
import sys
from functools import lru_cache

LANGS = dict(en="English", zh="简体中文", es="Español", ja="日本語", ko="한국어", ar="العربية", fr="Français", de="Deutsch", pt="Português (BR)")

def system_language():
    try:
        if sys.platform == "win32":
            name = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
        elif sys.platform == "darwin":
            import subprocess
            name = subprocess.check_output(['/usr/bin/defaults','read','-g','AppleLanguages'], timeout=1,
                                           stderr=subprocess.DEVNULL, text=True).strip(" \t\n(\"")
        else:
            name = next((os.environ[k] for k in ("LANGUAGE","LC_ALL","LC_MESSAGES","LANG")
                         if os.environ.get(k)), locale.getlocale()[0] or "")
        code = name[:2].lower()
        return code if code in LANGS else 'en'
    except Exception:
        return 'en'

# Tk/X11 renders unshaped Arabic in logical order. Ask the desktop's FriBidi
# library to perform joining and reordering once per line, including mixed digits.
@lru_cache(maxsize=1)
def _bidi():
    try:
        u32 = ctypes.c_uint32
        ptr = ctypes.POINTER(u32)
        function = ctypes.CDLL("libfribidi.so.0").fribidi_log2vis
        function.argtypes = [ptr,ctypes.c_int,ptr,ptr,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p]
        function.restype = ctypes.c_byte
        return function
    except (OSError, AttributeError):
        return None

@lru_cache(maxsize=500)
def display(value):
    if not sys.platform.startswith('linux') or not re.search('[\u0600-\u06ff]',value) or not _bidi():
        return value
    def convert(s):
        if not s or not re.search('[\u0600-\u06ff]',s):
            return s
        chars = ctypes.c_uint32 * len(s)
        buf, out, base = chars(*map(ord,s)), chars(), ctypes.c_uint32(0x111)
        if not _bidi()(buf,len(s),ctypes.byref(base),out,None,None,None):
            return s
        return ''.join(chr(ch) for ch in out if ch and ch != 0xfeff)
    return '\n'.join(convert(line) for line in value.splitlines())

# key | English | Simplified Chinese | Spanish | Japanese | Korean | Arabic | French | German | Brazilian Portuguese
_DATA = """
systemLanguage|System language|跟随系统|Idioma del sistema|システムの言語|시스템 언어|لغة النظام|Langue du système|Systemsprache|Idioma do sistema
skipPersonal|Turn off quota tracking|关闭个人额度与提醒|Desactivar el seguimiento de cuota|利用枠の確認をオフにする|한도 확인 끄기|إيقاف تتبع الحصة|Désactiver le suivi du quota|Kontingentverfolgung deaktivieren|Desativar o acompanhamento de cota
hello|Left-click to play · Right-click for settings|左键逗猫，右键打开设置|Clic para jugar · Clic derecho para ajustes|クリックで遊ぶ · 右クリックで設定|클릭으로 놀기 · 우클릭으로 설정|انقر للعب، وانقر بالزر الأيمن للإعدادات|Clic pour jouer · Clic droit pour régler|Klick zum Spielen · Rechtsklick für Optionen|Clique para brincar · Botão direito para ajustar
settings|Settings|提醒设置|Ajustes|設定|설정|الإعدادات|Réglages|Einstellungen|Ajustes
quota|My Codex quota|我的 Codex 额度|Mi cuota de Codex|Codex の利用枠|내 Codex 한도|حصتي في Codex|Mon quota Codex|Mein Codex-Kontingent|Minha cota do Codex
personal|Track my quota|个人额度与提醒|Seguir mi cuota|利用枠を確認する|내 한도 확인|متابعة حصتي|Suivre mon quota|Kontingent verfolgen|Acompanhar minha cota
source|Source|额度来源|Origen|取得元|조회 대상|المصدر|Source|Quelle|Fonte
auto|Auto|自动|Auto|自動|자동|تلقائي|Auto|Auto|Auto
five|5 hours|5 小时|5 horas|5 時間|5시간|٥ ساعات|5 heures|5 Stunden|5 horas
week|Weekly|每周|Semanal|週間|주간|أسبوعي|Semaine|Woche|Semanal
used|Alert at % used|用量提醒 · 已用 %|Avisar al usar (%)|使用率で通知（%）|사용량 알림 (%)|تنبيه عند استهلاك ٪|Seuils d’usage (%)|Warnschwellen (%)|Alerta de uso (%)
public|Tibo reset alerts|Tibo 确认重置时提醒|Reinicios que confirme Tibo|Tibo のリセット通知|Tibo 초기화 알림|تنبيهات إعادة التعيين من Tibo|Remises à zéro signalées par Tibo|Reset-Meldungen von Tibo|Avisos de Tibo sobre a cota
updates|Check for updates|自动检查新版本|Buscar actualizaciones|アップデートの確認|새 버전 확인|البحث عن تحديثات|Vérifier les mises à jour|Nach Updates suchen|Buscar atualizações
motion|Animate the cat|播放小猫动画|Animar al gato|猫のアニメーション|고양이 애니메이션|تحريك القط|Animer le chat|Katze animieren|Animar o gato
login|Launch at login|开机登录后启动|Abrir al iniciar sesión|ログイン時に起動|로그인 시 실행|التشغيل عند تسجيل الدخول|Lancer à la connexion|Bei Anmeldung starten|Abrir ao entrar
add|Add a percentage|添加提醒比例|Añadir porcentaje|割合を追加|비율 추가|إضافة نسبة|Ajouter un seuil|Schwelle hinzufügen|Adicionar limite
remove|Remove this alert|删除此提醒|Quitar este aviso|この通知を削除|이 알림 삭제|حذف هذا التنبيه|Retirer cette alerte|Warnung entfernen|Remover aviso
start|Start|开始使用|Empezar|はじめる|시작|ابدأ|Commencer|Starten|Começar
save|Save|保存|Guardar|保存|저장|حفظ|Enregistrer|Speichern|Salvar
back|Back|返回|Volver|戻る|뒤로|رجوع|Retour|Zurück|Voltar
clean|Send Kitty home|送小猫回自己家|Despedir al gatito|猫を家に帰す|고양이 집에 보내기|إعادة القط إلى بيته|Raccompagner le chat|Katze heimschicken|Mandar o gato para casa
quit|Quit|退出|Salir|終了|종료|خروج|Quitter|Beenden|Sair
site|Open website ↗|打开网页 ↗|Visitar web ↗|サイトを開く ↗|웹사이트 열기 ↗|زيارة الموقع ↗|Ouvrir le site ↗|Website öffnen ↗|Abrir site ↗
test|Test alert|测试弹窗|Probar aviso|通知テスト|알림 테스트|اختبار التنبيه|Tester l’alerte|Testmeldung|Testar aviso
check|Check now|立即检查|Comprobar|今すぐ確認|지금 확인|تحقق الآن|Vérifier|Jetzt prüfen|Verificar
get|Download|下载|Descargar|ダウンロード|다운로드|تنزيل|Télécharger|Herunterladen|Baixar
on|On|已开启|Sí|オン|켜짐|مفعّل|Oui|An|Sim
off|Off|已关闭|No|オフ|꺼짐|متوقف|Non|Aus|Não
last|Last checked|上次检查|Última consulta|最終確認|마지막 확인|آخر تحقق|Dernier contrôle|Zuletzt geprüft|Última consulta
remaining|Remaining|剩余可用|Disponible|残り|남은 한도|المتبقي|Disponible|Verfügbar|Restante
checking|Checking…|正在检查…|Comprobando…|確認中…|확인 중…|جارٍ التحقق…|Vérification…|Prüfe…|Verificando…
hintQuota|Every 5 minutes, the local Codex client checks usage, quota periods and reset times with OpenAI.|每 5 分钟通过所选本机 Codex 客户端向 OpenAI 查询用量、周期和重置时间。|Cada 5 min, el cliente local de Codex consulta a OpenAI el uso, los períodos y los reinicios.|5 分ごとに端末の Codex クライアントから OpenAI に使用量、期間、リセット時刻を問い合わせます。|5분마다 로컬 Codex 클라이언트로 OpenAI에 사용량, 주기, 초기화 시간을 조회합니다.|يستعلم عميل Codex المحلي من OpenAI عن الاستخدام والفترات وأوقات التجديد كل 5 دقائق.|Toutes les 5 min, le client Codex local demande à OpenAI la consommation, les périodes et les heures de réinitialisation.|Alle 5 Min. fragt der lokale Codex-Client Nutzung, Zeiträume und Zurücksetzungen bei OpenAI ab.|A cada 5 min, o cliente local do Codex consulta o uso, os períodos e os horários de redefinição na OpenAI.
hintSource|Choose a trusted local Codex installation. Only its signed-in account is checked. No chat content or passwords are read.|请选择受信任的本机 Codex 程序。只查该程序当前登录账号的额度，不读取对话或密码。|Elige una instalación local de confianza. Solo se consulta la cuenta conectada. No se leen chats ni contraseñas.|信頼できる端末内の Codex を選びます。ログイン中のアカウントのみ対象です。会話やパスワードは読みません。|신뢰할 수 있는 로컬 Codex를 선택하세요. 로그인된 계정만 확인하며 대화와 비밀번호는 읽지 않습니다.|اختر نسخة محلية موثوقة من Codex. نتحقق من الحساب المتصل فقط ولا نقرأ المحادثات أو كلمات المرور.|Choisissez un client Codex local de confiance. Seul le quota du compte connecté est consulté. Les discussions et mots de passe ne sont jamais lus.|Wähle einen lokalen Codex-Client, dem du vertraust. Nur das Kontingent des angemeldeten Kontos wird geprüft. Chats und Passwörter werden nicht gelesen.|Escolha um cliente Codex local de confiança. Só consultamos a cota da conta conectada. Não lemos conversas nem senhas.
resume5|Notify me when my 5-hour quota returns|5 小时额度恢复时提醒|Avisar al recuperar la cuota de 5 h|5 時間枠が回復したら通知|5시간 한도가 복구되면 알림|نبّهني عند عودة حصة الخمس ساعات|Me prévenir au retour du quota de 5 h|Bei Erholung des 5‑Stunden-Kontingents benachrichtigen|Avisar quando a cota de 5 h voltar
hintResume5|One alert after 0% when this account can actually use Codex again. A weekly limit can delay it.|只有 5 小时额度用到 0%，且同一账号确实能继续用了，才提醒一次。周额度用完时会等它恢复。|Solo una vez tras el 0 %, cuando la misma cuenta pueda continuar. El límite semanal puede retrasarlo.|残り 0% の後、同じアカウントが再び使えるときだけ一度通知します。週間枠も確認します。|잔여량이 0%가 된 후 같은 계정에서 다시 사용할 수 있을 때 한 번만 알립니다. 주간 한도도 확인합니다.|تنبيه واحد بعد وصول المتبقي إلى 0% وعودة إمكانية الاستخدام للحساب نفسه، مع مراعاة الحد الأسبوعي.|Une seule fois après 0 %, quand le même compte peut reprendre. Le plafond hebdomadaire peut retarder cette alerte.|Einmal nach 0 %, sobald dasselbe Konto wieder nutzbar ist. Das Wochenlimit kann dies verzögern.|Uma vez após 0%, quando a mesma conta puder continuar. O limite semanal pode atrasar o aviso.
resume5Title|Ready to go again!|可以继续用啦！|¡Ya puedes seguir!|また使えるよ！|다시 쓸 수 있어요!|يمكنك المتابعة الآن!|C’est reparti !|Weiter geht’s!|Já pode continuar!
resume5Body|Your 5-hour quota is available again.|5 小时额度已恢复可用|Tu cuota de 5 h vuelve a estar disponible.|5 時間枠が再び利用できます。|5시간 한도를 다시 사용할 수 있어요.|عادت حصة ٥ ساعات متاحة.|Ton quota de 5 h est à nouveau disponible.|Dein 5-Stunden-Kontingent ist wieder verfügbar.|Sua cota de 5 horas está disponível novamente.
weekBlocks|Weekly quota used up. The 5-hour balance alone is not enough.|周额度已用完，暂时不能继续用。|Cuota semanal agotada. El saldo de 5 h no basta.|週間枠を使い切ったため、5 時間枠の残りはまだ使えません。|주간 한도를 다 써서 5시간 잔여량을 아직 쓸 수 없어요.|نفدت الحصة الأسبوعية. لا يكفي رصيد ٥ ساعات وحده.|Quota de la semaine épuisé. Le solde de 5 h ne suffit pas.|Wochenlimit erreicht. Das 5-Stunden-Guthaben allein reicht nicht aus.|A cota semanal acabou. O saldo de 5 h não é suficiente.
updated|Last updated|上次更新|Última actualización|最終更新|마지막 업데이트|آخر تحديث|Dernière mise à jour|Zuletzt aktualisiert|Última atualização
nextReset|Next reset|下次刷新|Próxima renovación|次回更新|다음 갱신|التجديد التالي|Prochain renouvellement|Nächste Erneuerung|Próxima renovação
waiting|Awaiting update|待更新|Esperando datos|更新待ち|갱신 대기 중|بانتظار التحديث|Mise à jour en attente|Warte auf neue Daten|Aguardando atualização
local|Local time|本地时间|Hora local|現地時間|현지 시각|الوقت المحلي|Heure locale|Ortszeit|Hora local
zones|All time zones|全部时区|Todas las zonas horarias|すべてのタイムゾーン|모든 시간대|كل المناطق الزمنية|Tous les fuseaux horaires|Alle Zeitzonen|Todos os fusos horários
moreZones|Search all time zones…|搜索全部时区…|Buscar zona horaria…|タイムゾーンを検索…|시간대 검색…|البحث في المناطق الزمنية…|Rechercher un fuseau…|Zeitzone suchen…|Buscar fuso horário…
zoneQuery|City, time zone or UTC offset|城市、时区名称或 UTC 偏移|Ciudad, zona horaria o diferencia UTC|都市・タイムゾーン・UTC 時差|도시, 시간대 또는 UTC 오프셋|المدينة أو المنطقة الزمنية أو فرق UTC|Ville, fuseau ou décalage UTC|Stadt, Zeitzone oder UTC-Versatz|Cidade, fuso ou diferença UTC
zoneEmpty|No matches. Try a city or UTC+8.|没有匹配结果，试试城市名或 UTC+8|Sin resultados. Prueba una ciudad o UTC+8.|該当なし。都市名か UTC+8 を入力してください。|일치하는 항목이 없습니다. 도시 이름 또는 UTC+8을 입력하세요.|لا توجد نتائج. جرّب اسم مدينة أو UTC+8.|Aucun résultat. Essayez une ville ou UTC+8.|Kein Treffer. Stadt oder UTC+8 eingeben.|Nenhum resultado. Tente uma cidade ou UTC+8.
clockTip|Choose a time zone for quota details. Reminders keep the same schedule.|选择额度详情的时区。只改时间显示，不改变提醒时刻。|La zona horaria solo cambia la hora mostrada, no los avisos.|表示用の時間帯です。通知の時刻は変わりません。|표시 시간대만 변경하며 알림 시점은 바뀌지 않아요.|تغيّر المنطقة الزمنية العرض فقط دون تعديل وقت التنبيه.|Le fuseau horaire change l’affichage, pas l’heure des alertes.|Die Zeitzone ändert die Anzeige, nicht den Zeitpunkt der Hinweise.|O fuso horário altera apenas a exibição, sem afetar os alertas.
noWindow|This window is unavailable for the current account.|当前账号未返回该周期额度。|Esta cuenta no tiene ese periodo.|このアカウントでは利用できない枠です。|현재 계정에 없는 주기입니다.|هذه الفترة غير متاحة للحساب الحالي.|Ce compte ne propose pas cette période.|Dieser Zeitraum ist für dein Konto nicht verfügbar.|Período indisponível para esta conta.
hintPublic|Check the site every minute. Only alert for confirmed resets.|每分钟查询网站。仅确认重置时提醒。|Consulta el sitio cada minuto. Solo avisa de reinicios confirmados.|毎分サイトを確認し、リセットが確認されたときだけ通知します。|매분 사이트를 확인하고 초기화가 확인된 경우에만 알립니다.|نتحقق من الموقع كل دقيقة وننبهك عند تأكيد التجديد فقط.|Vérification chaque minute. Seules les réinitialisations confirmées sont signalées.|Prüft die Website jede Minute. Nur bestätigte Zurücksetzungen werden gemeldet.|Consulta o site a cada minuto. Só avisa sobre redefinições confirmadas.
hintLogin|Only for this user. Send Kitty home removes the login item.|仅添加当前用户的系统登录项。「送小猫回自己家」时会自动清理。|Solo para este usuario. Se elimina al despedir al gatito.|現在のユーザーのみに追加します。猫を家に帰すと自動で削除されます。|현재 사용자에게만 추가됩니다. 고양이를 집에 보내면 자동으로 삭제됩니다.|يُضاف للمستخدم الحالي فقط ويُحذف تلقائيًا عند إعادة القطة إلى المنزل.|Pour cet utilisateur uniquement. Retiré automatiquement au départ du chat.|Nur für diesen Benutzer. Wird beim Verabschieden der Katze entfernt.|Apenas para este usuário. Removido ao mandar o gatinho para casa.
hintMotion|Click to play, drag to move, right-click for settings. Click the portrait to try a new pose.|左键逗猫，拖动移位，右键打开设置。点面板里的小猫可换个动作。|Haz clic para jugar, arrastra para mover y usa el botón derecho para los ajustes. Pulsa el retrato para cambiar de pose.|クリックで遊び、ドラッグで移動、右クリックで設定。顔を押すとポーズが変わります。|클릭해서 놀고 드래그해서 옮기세요. 우클릭하면 설정이 열려요. 초상화를 클릭해서 동작을 바꿔 보세요.|انقر للعب واسحب للتحريك وانقر بزر الفأرة الأيمن للإعدادات. انقر على صورة القطة لتغيير حركتها.|Cliquez pour jouer, glissez pour déplacer, clic droit pour les réglages. Cliquez sur le portrait pour changer de pose.|Klicken zum Spielen, ziehen zum Verschieben, Rechtsklick für Einstellungen. Klick aufs Porträt ändert die Pose.|Clique para brincar, arraste para mover e use o botão direito para abrir os ajustes. Clique no retrato para mudar a pose.
cleanError|Cleanup failed. Check folder permissions.|清理失败，请检查文件夹权限。|No se pudo limpiar. Revisa los permisos.|削除できません。フォルダ権限を確認してください。|정리하지 못했습니다. 폴더 권한을 확인하세요.|تعذر التنظيف. تحقق من الأذونات.|Échec du nettoyage. Vérifiez les droits du dossier.|Löschen fehlgeschlagen. Prüfe die Ordnerrechte.|Falha na limpeza. Confira as permissões da pasta.
saveError|Can’t access settings. Check permissions.|无法读写设置，请检查权限。|No se puede acceder a los ajustes. Revisa los permisos.|設定にアクセスできません。権限を確認してください。|설정에 접근할 수 없습니다. 권한을 확인하세요.|تعذر الوصول إلى الإعدادات. تحقق من الأذونات.|Accès aux réglages impossible. Vérifiez les autorisations.|Kein Zugriff auf die Einstellungen. Prüfe die Zugriffsrechte.|Não foi possível acessar as preferências. Confira as permissões.
loginError|Could not change login settings.|无法修改开机启动项。|No se pudo cambiar el inicio automático.|ログイン設定を変更できません。|시작 설정을 바꿀 수 없습니다.|تعذر تغيير إعداد بدء التشغيل.|Impossible de modifier le lancement automatique.|Autostart konnte nicht geändert werden.|Não foi possível mudar o início automático.
invalid|Enter a whole number from 1 to 100.|请输入 1 到 100 的整数。|Escribe un número entero del 1 al 100.|1～100 の整数を入力してください。|1~100 사이의 정수를 입력하세요.|أدخل عددًا صحيحًا من 1 إلى 100.|Saisissez un entier de 1 à 100.|Gib eine ganze Zahl von 1 bis 100 ein.|Digite um número inteiro de 1 a 100.
unavailable|Tracker unavailable. Retrying.|暂时连不上网站，会自动重试。|Web no disponible. Se volverá a intentar.|サイトに接続できません。再試行します。|사이트에 연결할 수 없어 재시도합니다.|الخدمة غير متاحة. سنحاول مجددا.|Site indisponible. Nouvel essai en cours.|Website nicht erreichbar. Neuer Versuch läuft.|Site indisponível. Tentando de novo.
missing|Select a local client or sign in to Codex CLI.|请选择本机客户端或安装并登录 Codex CLI。|Elige un cliente local o inicia sesión en Codex CLI.|端末のクライアントを選ぶか Codex CLI にログインしてください。|로컬 클라이언트를 선택하거나 Codex CLI에 로그인하세요.|اختر عميلا محليا أو سجل الدخول إلى Codex CLI.|Choisissez un client local ou connectez-vous à Codex CLI.|Wähle einen lokalen Client oder melde dich in der Codex CLI an.|Escolha um cliente local ou entre na Codex CLI.
network|Check your sign-in and connection.|请检查登录状态和网络连接。|Comprueba la sesión y la conexión.|ログインと接続を確認してください。|로그인과 연결을 확인하세요.|تحقق من تسجيل الدخول والاتصال.|Vérifiez votre session et votre connexion.|Prüfe Anmeldung und Internetverbindung.|Confira seu login e a conexão.
usageAlert|Codex usage alert|Codex 额度提醒|Aviso de uso de Codex|Codex 使用率の通知|Codex 사용량 알림|تنبيه استهلاك Codex|Alerte d’usage Codex|Codex-Verbrauch|Aviso de uso do Codex
fiveUsed|5-hour quota · {n}% used|5 小时额度已用 {n}%|Cuota de 5 h · {n}% usado|5時間枠を {n}% 使用|5시간 한도 {n}% 사용|استخدمت {n}% من حصة ٥ ساعات|Quota de 5 h · {n} % utilisés|5-Stunden-Kontingent · {n} % verbraucht|Cota de 5 h · {n}% usados
weekUsed|Weekly quota · {n}% used|每周额度已用 {n}%|Cuota semanal · {n}% usado|週間枠を {n}% 使用|주간 한도 {n}% 사용|استخدمت {n}% من الحصة الأسبوعية|Quota hebdomadaire · {n} % utilisés|Wochenkontingent · {n} % verbraucht|Cota semanal · {n}% usados
refill|Weekly quota reset|周额度已重置|Cuota semanal restablecida|週間の利用枠がリセットされました|주간 한도가 초기화됐어요|تم تجديد الحصة الأسبوعية|Quota hebdomadaire réinitialisé|Wochenkontingent zurückgesetzt|Cota semanal redefinida
weeklyBalance|Weekly quota remaining|周剩余额度|Cuota semanal restante|週間の残り利用枠|주간 잔여 한도|الحصة الأسبوعية المتبقية|Quota hebdomadaire restant|Verbleibendes Wochenkontingent|Cota semanal restante
confirmed|Codex reset confirmed|已确认 Codex 额外重置|Reinicio de Codex confirmado|Codex リセット確定|Codex 초기화 확인|تأكيد تجديد Codex|Remise à zéro de Codex confirmée|Codex-Reset bestätigt|Renovação da cota do Codex confirmada
separate|Check your own balance separately.|个人到账请看实际额度。|Comprueba tu saldo por separado.|個人の残量も確認してください。|개인 잔량을 따로 확인하세요.|تحقق من رصيدك الشخصي بشكل منفصل.|Vérifiez votre quota personnel.|Prüfe dein eigenes Kontingent separat.|Confira sua cota pessoal.
new|New ResetKitty version|ResetKitty 有新版|Nueva versión de ResetKitty|ResetKitty の新バージョン|ResetKitty 새 버전|إصدار جديد من ResetKitty|Nouvelle version de ResetKitty|Neue ResetKitty-Version|Nova versão do ResetKitty
manual|Available on the website.|可在网站下载。|Disponible en la web.|サイトからダウンロードできます。|웹사이트에서 다운로드할 수 있습니다.|متاح على الموقع.|Disponible sur le site.|Auf der Website verfügbar.|Disponível no site.
tray|Minimize to system tray|最小化到系统托盘|Minimizar a la bandeja del sistema|システムトレイに格納|시스템 트레이로 최소화|تصغير إلى علبة النظام|Réduire dans la zone de notification|In den Infobereich minimieren|Minimizar para a bandeja do sistema
macTray|Move to menu bar|收到菜单栏|Mover a la barra de menús|メニューバーに格納|메뉴 막대로 이동|نقل إلى شريط القوائم|Placer dans la barre des menus|In die Menüleiste verschieben|Mover para a barra de menus
trayFail|Couldn’t minimize to the system tray. Kitty is still on your desktop.|未能放入系统托盘，已保留小猫。|No se pudo minimizar a la bandeja del sistema. El gatito sigue en el escritorio.|システムトレイに格納できなかったため、猫はデスクトップに残っています。|시스템 트레이로 최소화하지 못했어요. 고양이는 바탕 화면에 그대로 있어요.|تعذّر التصغير إلى علبة النظام. بقي القط على سطح المكتب.|Impossible de réduire dans la zone de notification. Le chat reste sur le bureau.|Minimieren in den Infobereich fehlgeschlagen. Die Katze bleibt auf dem Desktop.|Não foi possível minimizar para a bandeja do sistema. O gatinho continua na área de trabalho.
initialQuota|Turn on tracking to see your quota|启用后可看额度|Activa el seguimiento para ver tu cuota|有効にすると利用枠が表示されます|켜면 한도를 볼 수 있어요|فعّل المتابعة لعرض حصتك|Activez le suivi pour voir votre quota|Zum Anzeigen des Kontingents aktivieren|Ative o acompanhamento para ver sua cota
justNow|Just now|刚刚|Ahora mismo|たった今|방금|الآن|À l’instant|Gerade eben|Agora mesmo
minutesAgo|{n} min ago|{n} 分钟前|hace {n} min|{n}分前|{n}분 전|منذ {n} د|il y a {n} min|vor {n} Min.|há {n} min
hoursAgo|{n} h ago|{n} 小时前|hace {n} h|{n}時間前|{n}시간 전|منذ {n} س|il y a {n} h|vor {n} Std.|há {n} h
daysAgo|{n} d ago|{n} 天前|hace {n} d|{n}日前|{n}일 전|منذ {n} ي|il y a {n} j|vor {n} T.|há {n} d
inMinutes|in {n} min|{n} 分钟后|en {n} min|{n}分後|{n}분 후|بعد {n} د|dans {n} min|in {n} Min.|em {n} min
inHours|in {n} h|{n} 小时后|en {n} h|{n}時間後|{n}시간 후|بعد {n} س|dans {n} h|in {n} Std.|em {n} h
inDays|in {n} d|{n} 天后|en {n} d|{n}日後|{n}일 후|بعد {n} ي|dans {n} j|in {n} T.|em {n} d
expired|Expired|已到期|Caducado|期限切れ|만료됨|انتهت الصلاحية|Expiré|Abgelaufen|Expirado
soon|Expires soon|即将到期|Caduca pronto|まもなく期限切れ|곧 만료|تنتهي قريبًا|Expire bientôt|Läuft bald ab|Expira em breve
size|Cat size|小猫大小|Tamaño del gato|猫の大きさ|고양이 크기|حجم القطة|Taille du chat|Katzengröße|Tamanho do gato
history|History|查看历史|Historial|履歴|기록|السجل|Historique|Verlauf|Histórico
clear|Clear history|清空历史|Borrar historial|履歴を消去|기록 지우기|مسح السجل|Effacer|Verlauf löschen|Limpar histórico
emptyLog|No alerts this session|这次启动后还没有提醒|Sin avisos en esta sesión|今回の通知はまだありません|이번 실행 중 알림이 없습니다|لا تنبيهات في هذه الجلسة|Aucune alerte pour cette session|Noch keine Hinweise in dieser Sitzung|Sem avisos nesta sessão
tickets|Reset expiry alert|重置券到期提醒|Aviso de caducidad del reinicio|リセットの期限通知|초기화 기한 알림|تنبيه انتهاء صلاحية إعادة الضبط|Alerte d’expiration du bonus|Ablaufhinweis für Resets|Aviso de validade do reset
hintTickets|One alert within 24 hours of expiry.|到期前 24 小时内提醒一次。|Un aviso en las 24 h previas al vencimiento.|期限の 24 時間前から一度だけ通知します。|만료 전 24시간 이내에 한 번 알립니다.|تنبيه واحد خلال 24 ساعة قبل انتهاء الصلاحية.|Une alerte dans les 24 h avant expiration.|Eine Erinnerung innerhalb von 24 Stunden vor Ablauf.|Um aviso nas 24 h antes do vencimento.
ticket|Reset|重置券|Reinicio|リセット|초기화권|إعادة ضبط|Bonus|Reset|Reset
expiry|Expires|到期|Caduca|期限|만료|تنتهي|Expiration|Ablauf|Validade
expires|A reset expires soon|重置券快到期啦|Tu reinicio caduca pronto|リセットの期限が近いよ|초기화권이 곧 만료돼요|ستنتهي صلاحية إعادة الضبط قريبًا|Un bonus expire bientôt|Ein Reset läuft bald ab|Um reset vence em breve
today|Today|今天|Hoy|今日|오늘|اليوم|Aujourd’hui|Heute|Hoje
tomorrow|Tomorrow|明天|Mañana|明日|내일|غدًا|Demain|Morgen|Amanhã
estimate|Approx. time left|按最近速度，预计还能用|Tiempo estimado|残り時間の目安|예상 남은 시간|الوقت المتبقي تقريبًا|Temps restant estimé|Geschätzte Restzeit|Tempo restante estimado
hintEstimate|At your recent pace. Tap to show a bubble. Large changes can invalidate the estimate.|根据最近几次读数估算，消耗速度可能变化。点一下让小猫告诉你。|Según tu ritmo reciente. Pulsa para ver el aviso.|最近のペースに基づく目安。押すと吹き出しに表示します。|최근 속도 기준입니다. 누르면 말풍선에 표시돼요.|حسب سرعة الاستخدام الأخيرة. اضغط لعرض الفقاعة.|Estimation au rythme récent. Cliquez pour afficher la bulle.|Bei aktuellem Tempo. Klicken für Sprechblase.|Com base no uso recente. Toque para ver o balão.
demo|Test only. Your quota has not changed.|这是测试消息，额度未变更。|Solo una prueba. Tu cuota no ha cambiado.|テストです。利用枠は変わっていません。|테스트입니다. 한도는 바뀌지 않았습니다.|هذا اختبار فقط. لم تتغير حصتك.|Ceci est un test. Votre quota est inchangé.|Nur ein Test. Dein Kontingent ist unverändert.|É só um teste. Sua cota não mudou.
showRow|Show under Kitty|显示在小猫下方|Mostrar bajo el gato|猫の下に表示|고양이 아래에 표시|عرض تحت القط|Afficher sous le chat|Unter der Katze anzeigen|Mostrar abaixo do gato
hideRow|Hide under Kitty|隐藏这条进度条|Ocultar esta barra|猫の下の表示を隠す|표시줄 숨기기|إخفاء هذا الشريط|Masquer cette barre|Balken ausblenden|Ocultar esta barra
fileBrowse|Browse…|浏览…|Examinar…|参照…|찾아보기…|تصفح…|Parcourir…|Durchsuchen…|Procurar…
manualSource|Select manually…|手动选择…|Elegir manualmente…|手動で選択…|직접 선택…|اختيار يدوي…|Choisir manuellement…|Manuell auswählen…|Escolher manualmente…
cliPath|Codex CLI path|Codex CLI 路径|Ruta de Codex CLI|Codex CLI のパス|Codex CLI 경로|مسار Codex CLI|Chemin de Codex CLI|Codex CLI-Pfad|Caminho do Codex CLI
badCli|Choose a trusted local codex or codex.exe executable.|请选择本机可信的 codex 或 codex.exe 可执行文件。|Elige un ejecutable local de confianza llamado codex o codex.exe.|この端末の信頼できる実行ファイル codex または codex.exe を選択してください。|이 기기에서 신뢰할 수 있는 codex 또는 codex.exe 실행 파일을 선택하세요.|اختر ملفًا تنفيذيًا موثوقًا على جهازك باسم codex أو codex.exe.|Choisissez un exécutable local de confiance nommé codex ou codex.exe.|Wähle eine vertrauenswürdige lokale Programmdatei namens codex oder codex.exe.|Escolha um executável local confiável chamado codex ou codex.exe.
manualHint|Paste the full path to the executable or browse to select it. No password or key is needed.|粘贴可执行文件的完整路径或浏览选择。无需填写密码或密钥。|Pega la ruta completa del ejecutable o búscalo en el equipo. No necesitas contraseña ni clave.|実行ファイルのフルパスを貼り付けるか、参照して選択してください。パスワードやキーは不要です。|실행 파일의 전체 경로를 붙여넣거나 찾아서 선택하세요. 비밀번호나 키는 필요 없어요.|ألصق المسار الكامل للملف التنفيذي أو تصفّح جهازك لاختياره. لا حاجة إلى كلمة مرور أو مفتاح.|Collez le chemin complet de l’exécutable ou parcourez vos fichiers pour le choisir. Aucun mot de passe ni clé nécessaire.|Füge den vollständigen Pfad zur Programmdatei ein oder wähle sie aus. Passwort und Schlüssel sind nicht nötig.|Cole o caminho completo do executável ou procure o arquivo no computador. Não é preciso informar senha nem chave.
noCli|Codex CLI wasn’t found. Select a local program or turn off quota tracking.|没有找到 Codex CLI。可选择本地程序，或关闭个人额度。|No se encontró Codex CLI. Elige un programa local o desactiva el seguimiento de tu cuota.|Codex CLI が見つかりません。端末内のプログラムを選ぶか、利用枠の確認をオフにしてください。|Codex CLI를 찾지 못했어요. 이 기기의 프로그램을 선택하거나 한도 확인을 끄세요.|لم نعثر على Codex CLI. اختر برنامجًا على جهازك أو أوقف متابعة حصتك.|Codex CLI est introuvable. Choisissez un programme local ou désactivez le suivi du quota.|Codex CLI wurde nicht gefunden. Wähle ein lokales Programm oder deaktiviere die Kontingentverfolgung.|Codex CLI não encontrado. Escolha um programa local ou desative o acompanhamento da cota.
choose|Choose a client|选择客户端|Elige un cliente|クライアントを選択|클라이언트 선택|اختر عميلا|Choisir un client|Client auswählen|Escolha um cliente
notFound|No client found|未检测到客户端|Cliente no encontrado|未検出|클라이언트 없음|لم يتم العثور على عميل|Aucun client trouvé|Kein Client gefunden|Cliente não encontrado
useClient|Use this local program to check quota? Choose only a trusted installation.|使用这个本机程序查询额度吗？请确认它是你信任的安装。|¿Usar este programa local para consultar la cuota? Elige solo programas de confianza.|このプログラムで利用枠を確認しますか？信頼できるものだけを選んでください。|이 로컬 프로그램으로 한도를 확인할까요? 신뢰할 수 있는 설치만 선택하세요.|هل تريد استخدام هذا البرنامج المحلي للتحقق من حصتك؟ اختر برنامجا موثوقا فقط.|Utiliser ce programme pour vérifier le quota ? Choisissez une installation de confiance.|Kontingent mit diesem lokalen Programm prüfen? Wähle nur vertrauenswürdige Installationen.|Usar este programa local para verificar a cota? Escolha apenas instalações confiáveis.
hintClean|Say goodbye to Kitty. Clear settings and the login item, then try to uninstall.|和小猫说再见，自动清理设置和启动项，并尝试卸载。|Despídete del gatito. Borra sus ajustes y el inicio automático e intenta mover la app a la papelera.|猫にさようなら。設定とログイン項目を削除し、可能ならアプリをゴミ箱に移します。|고양이와 작별해요. 설정과 로그인 항목을 지우고 가능하면 앱을 휴지통으로 옮깁니다.|ودّع القطة. تُحذف الإعدادات والتشغيل التلقائي ويُنقل التطبيق إلى سلة المهملات إن أمكن.|Dites au revoir au chat. Efface ses réglages et le démarrage automatique, puis met l’app à la corbeille si possible.|Verabschiede dich von der Katze. Einstellungen und Autostart werden entfernt. Die App kommt nach Möglichkeit in den Papierkorb.|Dê adeus ao gatinho. Limpa as preferências e o início automático e tenta mover o app para a lixeira.
confirm|Clear settings and the login item, then quit? The app will stay in place.|清除设置和启动项并退出吗？程序会保留在原处。|¿Borrar ajustes e inicio automático y salir? La aplicación se conservará.|設定と自動起動を解除して終了しますか？アプリはそのまま残ります。|설정과 자동 시작을 지우고 종료할까요? 앱은 그대로 유지됩니다.|هل تريد حذف الإعدادات والتشغيل التلقائي والخروج؟ سيبقى التطبيق في مكانه.|Effacer les réglages et le démarrage automatique puis quitter ? L’app restera en place.|Einstellungen und Autostart entfernen und beenden? Die App bleibt erhalten.|Limpar preferências e inicialização automática e sair? O app será mantido.
trashConfirm|Clear settings and the login item, then move ResetKitty to the Trash?|清除设置和启动项，并将 ResetKitty 移到回收站吗？|¿Borrar ajustes e inicio automático y mover ResetKitty a la papelera?|設定と自動起動を解除し、ResetKitty をゴミ箱に移しますか？|설정과 자동 시작을 지우고 ResetKitty를 휴지통으로 보낼까요?|هل تريد حذف الإعدادات والتشغيل التلقائي ونقل ResetKitty إلى سلة المهملات؟|Effacer les réglages et le démarrage automatique, puis mettre ResetKitty à la corbeille ?|Einstellungen und Autostart entfernen und ResetKitty in den Papierkorb verschieben?|Limpar preferências e inicialização automática e mover o ResetKitty para a lixeira?
folderChanged|The app changed. Nothing was removed.|程序已变化，已取消卸载。|La aplicación cambió. No se eliminó nada.|アプリが変更されたため削除しませんでした。|앱이 변경되어 삭제하지 않았습니다.|تغيّر التطبيق. لم يُحذف شيء.|L’app a changé. Rien n’a été supprimé.|Die App wurde geändert. Nichts wurde entfernt.|O app mudou. Nada foi removido.
trashFailed|Settings cleared. If ResetKitty is still here, move it to the Trash manually.|设置已清除。若小猫仍在以下位置，请手动移到回收站。|Ajustes borrados. Si ResetKitty sigue aquí, muévelo a la papelera.|設定を削除しました。ここに ResetKitty が残っていれば、手動でゴミ箱へ移してください。|설정을 지웠습니다. 아래 위치에 앱이 남아 있다면 휴지통으로 옮겨 주세요.|مُسحت الإعدادات. إذا بقي التطبيق هنا، فانقله يدويًا إلى سلة المهملات.|Réglages effacés. Si ResetKitty est encore ici, mettez-le à la corbeille.|Einstellungen gelöscht. Falls ResetKitty hier noch vorhanden ist, verschiebe es in den Papierkorb.|Configurações removidas. Se o ResetKitty ainda estiver aqui, mova-o para a lixeira.
"""
STRINGS = {}
for line in _DATA.strip().splitlines():
    key, *values = line.split('|')
    if len(values) != len(LANGS) or key in STRINGS or not all(values):
        raise ValueError('Invalid language row '+key)
    STRINGS[key] = dict(zip(LANGS,values))
