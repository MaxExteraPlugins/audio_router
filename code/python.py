import time
from dataclasses import dataclass
from typing import List, Any

from android_utils import log
from base_plugin import BasePlugin
from ui.settings import Header, Selector, Text, Divider, Switch
from ui.bulletin import BulletinHelper

from java import jclass

__id__ = "audio_router"
__name__ = "Audio Router"
__description__ = "Принудительно устанавливает раздельные устройства звука и гибко управляет тишиной."
__version__ = "1.8.2"
__author__ = "@itNotMax - @MaxExteraPlugins"
__icon__ = "MaxExteraPluginsStickers/1"
__min_version__ = "12.10.6"

ALLOWED_INPUT_TYPES = {3, 7, 15, 22}
ALLOWED_OUTPUT_TYPES = {1, 2, 3, 4, 8, 22, 26}
GARBAGE_KEYWORDS = ["watch", "band", "fit", "часы", "браслет", "wear", "gear"]

@dataclass
class AudioDeviceItem:
    id: int
    name: str
    type_id: int
    is_input: bool
    is_output: bool

class AudioHardwareManager:
    @staticmethod
    def get_manager():
        ApplicationLoader = jclass('org.telegram.messenger.ApplicationLoader')
        Context = jclass('android.content.Context')
        ctx = ApplicationLoader.applicationContext
        return ctx.getSystemService(Context.AUDIO_SERVICE)

    @classmethod
    def scan_devices(cls) -> List[AudioDeviceItem]:
        devices_list = []
        try:
            am = cls.get_manager()
            java_devices = am.getDevices(3)
            if java_devices:
                for dev in java_devices:
                    type_id = int(dev.getType())
                    is_in = bool(dev.isSource())
                    is_out = bool(dev.isSink())

                    if is_in and type_id not in ALLOWED_INPUT_TYPES:
                        continue
                    if is_out and type_id not in ALLOWED_OUTPUT_TYPES:
                        continue

                    name = str(dev.getProductName())
                    if not name or name == "null" or name.strip() == "":
                        name = f"Устройство {dev.getId()}"
                    
                    if any(kw in name.lower() for kw in GARBAGE_KEYWORDS):
                        continue

                    devices_list.append(AudioDeviceItem(
                        id=int(dev.getId()),
                        name=name,
                        type_id=type_id,
                        is_input=is_in,
                        is_output=is_out
                    ))
        except Exception:
            pass
        return devices_list

    @classmethod
    def apply_routing(cls, input_item: AudioDeviceItem, output_item: AudioDeviceItem, high_priority: bool, scoop_protection: bool, 
                      mute_master: bool, mute_vcs: bool, mute_video_notes: bool, mute_private_calls: bool, mute_group_calls: bool, mute_streams: bool):
        try:
            am = cls.get_manager()
            
            if hasattr(am, 'setStreamMute'):
                if mute_master:
                    if mute_private_calls: am.setStreamMute(0, True)
                    if mute_group_calls: am.setStreamMute(0, True)
                    if mute_vcs: am.setStreamMute(3, True)
                    if mute_video_notes: am.setStreamMute(5, True)
                    if mute_streams: am.setStreamMute(3, True)
                else:
                    for stream_id in [0, 2, 3, 5]:
                        am.setStreamMute(stream_id, False)
            else:
                if mute_master:
                    if mute_private_calls or mute_group_calls: am.setStreamVolume(0, 0, 0)
                    if mute_vcs or mute_streams: am.setStreamVolume(3, 0, 0)

            if high_priority:
                am.setMode(3)
            else:
                am.setMode(0)

            if scoop_protection:
                am.setSpeakerphoneOn(False)

            java_devices = am.getDevices(3)
            if not java_devices:
                return

            target_in_dev = None
            target_out_dev = None

            for dev in java_devices:
                if input_item and dev.getId() == input_item.id and dev.isSource():
                    target_in_dev = dev
                if output_item and dev.getId() == output_item.id and dev.isSink():
                    target_out_dev = dev

            if target_in_dev and target_in_dev.getType() == 15:
                if am.isBluetoothScoOn():
                    am.stopBluetoothSco()
                    am.setBluetoothScoOn(False)
            
            if target_out_dev:
                if hasattr(am, 'setCommunicationDevice'):
                    am.setCommunicationDevice(target_out_dev)
                else:
                    if target_out_dev.getType() == 2:
                        am.setSpeakerphoneOn(True)
                    elif target_out_dev.getType() in {7, 8, 26}:
                        am.startBluetoothSco()
                        am.setBluetoothScoOn(True)
                    else:
                        am.setSpeakerphoneOn(False)
        except Exception:
            pass



# ============================================================
# MaxExteraPlugins Shared Author & Channel Subscription Module
# ============================================================
class AuthorChannelHelper:
    CONFIG_URL = "https://raw.githubusercontent.com/MaxExteraPlugins/config/main/links.json"

    DEFAULT_LINKS = {
        "channel_username": "MaxExteraPlugins",
        "channel_url": "https://t.me/MaxExteraPlugins",
        "trial_days": 7,
        "header": {"ru": "MaxExteraPlugins", "en": "MaxExteraPlugins"},
        "buttons": [
            {"title": {"ru": "Канал автора", "en": "Author's Channel"}, "icon": "msg_channel", "url": "https://t.me/MaxExteraPlugins"},
            {"title": {"ru": "Поддержать автора", "en": "Support author"}, "icon": "msg_share", "url": "https://t.me/itNotMax"},
            {"title": {"ru": "Сообщить о баге", "en": "Report a bug"}, "icon": "msg_help", "url": "https://t.me/itNotMax"}
        ]
    }

    _TEXTS = {
        "install_card_title": {"ru": "Спасибо за установку!", "en": "Thank you for installing!"},
        "install_card_msg": {
            "ru": "Надеемся, что плагин будет вам полезен!\\n\\nМы делаем плагины бесплатными и доступными для всех: пожалуйста, поддержите нас подпиской. Там будут только важные новости, обновления и розыгрыши.",
            "en": "We hope this plugin will be useful to you!\\n\\nWe keep our plugins free and open for everyone: please support us with a subscription. We only post key news, updates, and giveaways."
        },
        "subscribe_btn": {"ru": "Подписаться", "en": "Subscribe"},
        "remind_later_btn": {"ru": "Напомнить позже", "en": "Remind later"},
        "check_sub_btn": {"ru": "Проверить подписку", "en": "Check subscription"},
        "trial_expired_title": {"ru": "Пожалуйста, подпишитесь на канал", "en": "Please subscribe to the channel"},
        "trial_expired_msg": {
            "ru": "Пожалуйста, подпишитесь на наш официальный канал.\\n\\nМы делаем плагины бесплатно, ничего не требуя взамен. До подписки функции плагина временно приостановлены.",
            "en": "Please subscribe to our official channel.\\n\\nWe develop plugins for free and ask nothing in return. Plugin features are paused until you subscribe."
        },
        "sub_thank_you": {"ru": "Спасибо за подписку на наш канал!", "en": "Thank you for subscribing to our channel!"},
        "sub_thank_you_after_expired": {"ru": "Спасибо за подписку на наш канал!\\nПлагин продолжит работу!", "en": "Thank you for subscribing to our channel!\\nThe plugin will continue working!"},
        "sub_not_found": {"ru": "Подписка не обнаружена ни на одном из аккаунтов. Пожалуйста, подпишитесь на канал.", "en": "Subscription not found on any account. Please subscribe to the channel."},
        "settings_channel": {"ru": "Канал автора", "en": "Author's Channel"},
        "settings_donate": {"ru": "Поддержать автора", "en": "Support author"},
        "settings_bug_report": {"ru": "Сообщить о баге", "en": "Report a bug"}
    }

    @classmethod
    def is_ru(cls) -> bool:
        try:
            from org.telegram.messenger import LocaleController
            lang = str(LocaleController.getInstance().getCurrentLocale().getLanguage() or "").lower()
            return lang in ("ru", "be", "uk", "kk")
        except Exception:
            return True

    @classmethod
    def tr(cls, key: str) -> str:
        entry = cls._TEXTS.get(key, {})
        return entry.get("ru" if cls.is_ru() else "en", entry.get("en", key))

    def __init__(self, plugin, icon_sticker=None):
        self.plugin = plugin
        self.icon_sticker = icon_sticker or getattr(plugin, "__icon__", "MaxExteraPluginsStickers/1")
        self._stopped = False
        self._active_dialog = None
        self._last_known_sub = None

    def on_load(self):
        self._stopped = False
        self._active_dialog = None
        self._last_known_sub = None
        self._load_remote_links_async()
        self._check_initial_subscription_flow()
        self._start_subscription_watcher()

    def on_event(self, event_type):
        try:
            name = str(event_type).upper()
            if name.endswith("START") or name.endswith("RESUME"):
                self._check_subscription_change_instant()
        except Exception:
            pass

    def on_unload(self):
        self._stopped = True
        self._dismiss_active_dialog()

    def _get_links(self) -> dict:
        raw = self.plugin.get_setting("remote_links_cache", None)
        if raw:
            try:
                import json
                data = json.loads(raw)
                if isinstance(data, dict): return data
            except Exception:
                pass
        return self.DEFAULT_LINKS

    def _load_remote_links_async(self):
        def worker():
            try:
                import urllib.request, json
                req = urllib.request.Request(self.CONFIG_URL, headers={"User-Agent": "MaxExteraPlugins"})
                with urllib.request.urlopen(req, timeout=4) as resp:
                    if resp.status == 200:
                        data = json.loads(resp.read().decode("utf-8"))
                        if isinstance(data, dict):
                            self.plugin.set_setting("remote_links_cache", json.dumps(data))
                            self._resolve_channel_in_telegram(data.get("channel_username", "MaxExteraPlugins"))
            except Exception:
                pass
        import threading
        t = threading.Thread(target=worker, daemon=True)
        t.start()

    def _open_url(self, url: str, view=None):
        try:
            from org.telegram.messenger.browser import Browser
            from org.telegram.messenger import ApplicationLoader
            from client_utils import get_last_fragment
            ctx = None
            if view is not None:
                ctx = view.getContext()
            if ctx is None:
                frag = get_last_fragment()
                if frag is not None:
                    ctx = frag.getParentActivity()
            if ctx is None:
                ctx = ApplicationLoader.applicationContext
            Browser.openUrl(ctx, url)
        except Exception:
            pass

    def _resolve_channel_in_telegram(self, username: str):
        try:
            from org.telegram.messenger import UserConfig, MessagesController
            from org.telegram.tgnet import TLRPC, ConnectionsManager, RequestDelegate
            clean_user = username.lstrip("@")
            acc = int(UserConfig.selectedAccount)
            mc = MessagesController.getInstance(acc)
            if not mc: return
            req = TLRPC.TL_contacts_resolveUsername()
            req.username = clean_user
            helper_ref = self
            class Delegate(RequestDelegate):
                def run(self, response, error):
                    if error is None and response is not None:
                        chats = getattr(response, "chats", None)
                        if chats is not None and chats.size() > 0:
                            for a in range(UserConfig.MAX_ACCOUNT_COUNT):
                                try:
                                    if UserConfig.getInstance(a).isClientActivated():
                                        MessagesController.getInstance(a).putChats(chats, False)
                                except Exception:
                                    pass
                            c = chats.get(0)
                            cid = getattr(c, "id", 0)
                            if cid > 0:
                                helper_ref.plugin.set_setting("resolved_channel_id", int(cid))
            ConnectionsManager.getInstance(acc).sendRequest(req, Delegate())
        except Exception:
            pass

    def is_subscribed(self) -> bool:
        try:
            from org.telegram.messenger import UserConfig, MessagesController, MessagesStorage
            from java.lang import Long as JLong
            links = self._get_links()
            target = str(links.get("channel_username", "MaxExteraPlugins") or "MaxExteraPlugins").lower().lstrip("@")
            saved_cid = int(self.plugin.get_setting("resolved_channel_id", 0) or 0)

            for acc in range(UserConfig.MAX_ACCOUNT_COUNT):
                try:
                    uconf = UserConfig.getInstance(acc)
                    if not uconf.isClientActivated():
                        continue

                    mc = MessagesController.getInstance(acc)
                    storage = MessagesStorage.getInstance(acc)

                    # 1. In-memory check by resolved_channel_id
                    if saved_cid and mc is not None:
                        try:
                            c = mc.getChat(JLong(saved_cid))
                            if c is not None:
                                left = bool(getattr(c, "left", True))
                                kicked = bool(getattr(c, "kicked", False))
                                if not left and not kicked:
                                    return True
                        except Exception:
                            pass

                    # 2. In-memory check by username
                    if mc is not None:
                        try:
                            chat = mc.getUserOrChat(target)
                            if chat is not None:
                                cid = int(getattr(chat, "id", 0) or 0)
                                if cid and not saved_cid:
                                    saved_cid = cid
                                    self.plugin.set_setting("resolved_channel_id", cid)
                                left = bool(getattr(chat, "left", True))
                                kicked = bool(getattr(chat, "kicked", False))
                                if not left and not kicked:
                                    return True
                        except Exception:
                            pass

                    # 3. In-memory dialogs check
                    if mc is not None:
                        try:
                            dialog_lists = []
                            d_chan = getattr(mc, "dialogsChannelsOnly", None)
                            if d_chan is not None and d_chan.size() > 0:
                                dialog_lists.append(d_chan)
                            d_all = getattr(mc, "allDialogs", None)
                            if d_all is not None and d_all.size() > 0:
                                dialog_lists.append(d_all)

                            for d_list in dialog_lists:
                                limit = min(d_list.size(), 300)
                                for i in range(limit):
                                    d = d_list.get(i)
                                    did = getattr(d, "id", 0)
                                    if did < 0:
                                        cid = -did
                                        if saved_cid and cid == saved_cid:
                                            c = mc.getChat(JLong(cid))
                                            if c is not None:
                                                left = bool(getattr(c, "left", True))
                                                kicked = bool(getattr(c, "kicked", False))
                                                if not left and not kicked:
                                                    return True
                                        else:
                                            c = mc.getChat(JLong(cid))
                                            if c is not None:
                                                uname = str(getattr(c, "username", "") or "").lower()
                                                if uname == target:
                                                    if not saved_cid:
                                                        saved_cid = cid
                                                        self.plugin.set_setting("resolved_channel_id", cid)
                                                    left = bool(getattr(c, "left", True))
                                                    kicked = bool(getattr(c, "kicked", False))
                                                    if not left and not kicked:
                                                        return True
                        except Exception:
                            pass

                    # 4. Storage check (SQLite on disk)
                    if storage is not None:
                        if saved_cid:
                            try:
                                if storage.containsLocalDialog(JLong(-saved_cid)):
                                    c_sync = storage.getChatSync(JLong(saved_cid))
                                    if c_sync is not None:
                                        left = bool(getattr(c_sync, "left", True))
                                        kicked = bool(getattr(c_sync, "kicked", False))
                                        if not left and not kicked:
                                            return True
                                    else:
                                        return True
                            except Exception:
                                pass

                        try:
                            db = storage.getDatabase()
                            if db is not None:
                                if saved_cid:
                                    try:
                                        cur = db.queryFinalized("SELECT did FROM dialogs WHERE did = ?", [JLong(-saved_cid)])
                                        if cur is not None:
                                            has_row = bool(cur.next())
                                            cur.dispose()
                                            if has_row:
                                                return True
                                    except Exception:
                                        pass

                                try:
                                    cur = db.queryFinalized("SELECT uid, name FROM chats WHERE LOWER(name) LIKE ?", ["%" + target + "%"])
                                    if cur is not None:
                                        while cur.next():
                                            c_id = cur.longValue(0)
                                            if c_id > 0:
                                                if not saved_cid:
                                                    saved_cid = int(c_id)
                                                    self.plugin.set_setting("resolved_channel_id", saved_cid)
                                                cur_d = db.queryFinalized("SELECT did FROM dialogs WHERE did = ?", [JLong(-c_id)])
                                                if cur_d is not None:
                                                    in_dlg = bool(cur_d.next())
                                                    cur_d.dispose()
                                                    if in_dlg:
                                                        cur.dispose()
                                                        return True
                                        cur.dispose()
                                except Exception:
                                    pass
                        except Exception:
                            pass
                except Exception:
                    pass
        except Exception:
            pass
        return False

    def is_allowed(self) -> bool:
        import time
        if self.plugin.get_setting("was_subscribed", False):
            return True

        if self.is_subscribed():
            was_exp = bool(self.plugin.get_setting("was_expired_state", False))
            self.plugin.set_setting("was_subscribed", True)
            self.plugin.set_setting("was_expired_state", False)
            self._notify_subscribed(was_expired=was_exp)
            return True

        now = time.time()
        install_time = float(self.plugin.get_setting("install_time", 0.0) or 0.0)
        if install_time <= 0:
            install_time = now
            self.plugin.set_setting("install_time", install_time)

        trial_days = float(self._get_links().get("trial_days", 7))
        trial_sec = trial_days * 86400.0

        if (now - install_time) < trial_sec:
            return True

        self.plugin.set_setting("was_expired_state", True)
        return False

    def prepend_settings(self, original_items=None) -> list:
        from ui.settings import Header, Text, Divider

        if original_items and any(getattr(x, "text", "") == "MaxExteraPlugins" for x in original_items if type(x).__name__ == "Header"):
            return original_items

        links = self._get_links()
        buttons_config = links.get("buttons")

        author_items = []
        if isinstance(buttons_config, list):
            for btn in buttons_config:
                if not isinstance(btn, dict): continue
                raw_url = btn.get("url")
                if isinstance(raw_url, dict):
                    keys = [
                        getattr(self.plugin, "id", None),
                        globals().get("__id__", None),
                        globals().get("__name__", None),
                        self.plugin.__class__.__name__
                    ]
                    keys += [k.lower() for k in keys if isinstance(k, str)]
                    resolved_url = ""
                    for k in keys:
                        if k and k in raw_url:
                            resolved_url = str(raw_url[k] or "").strip()
                            if resolved_url:
                                break
                    url = resolved_url
                elif isinstance(raw_url, str):
                    url = raw_url.strip()
                else:
                    url = ""

                if not url: continue

                title_data = btn.get("title")
                if isinstance(title_data, dict):
                    title = title_data.get("ru" if self.is_ru() else "en") or title_data.get("en") or title_data.get("ru") or ""
                elif isinstance(title_data, str) and title_data:
                    title = title_data
                else:
                    title = btn.get("title_ru" if self.is_ru() else "title_en") or btn.get("title_ru") or btn.get("title_en") or ""

                if not title: continue
                icon = str(btn.get("icon") or "msg_channel").strip()

                def make_click(u):
                    return lambda v=None: self._open_url(u, v)

                author_items.append(Text(text=title, icon=icon, on_click=make_click(url)))
        else:
            for k, text_key, icon_name in [
                ("channel_url", "settings_channel", "msg_channel"),
                ("donate_url", "settings_donate", "msg_share"),
                ("bug_report_url", "settings_bug_report", "msg_help")
            ]:
                u = str(links.get(k) or "").strip()
                if u:
                    author_items.append(Text(text=self.tr(text_key), icon=icon_name, on_click=lambda v=None, target_u=u: self._open_url(target_u, v)))

        res = []
        if author_items:
            hdr = links.get("header") or "MaxExteraPlugins"
            if isinstance(hdr, dict):
                hdr_text = hdr.get("ru" if self.is_ru() else "en") or hdr.get("ru") or hdr.get("en") or "MaxExteraPlugins"
            else:
                hdr_text = str(hdr)
            res.append(Header(text=hdr_text))
            res.extend(author_items)
            res.append(Divider())

        cleaned_items = []
        if original_items:
            skipping_info = False
            for item in original_items:
                item_cls = type(item).__name__
                if item_cls == "Header":
                    txt = str(getattr(item, "text", "") or getattr(item, "title", "") or "").lower()
                    if "информ" in txt or "inform" in txt:
                        skipping_info = True
                        continue
                    else:
                        skipping_info = False
                elif skipping_info and item_cls == "Divider":
                    skipping_info = False
                    continue

                if not skipping_info:
                    cleaned_items.append(item)

        res.extend(cleaned_items)
        return res

    def _dismiss_active_dialog(self):
        try:
            if self._active_dialog is not None:
                self._active_dialog.dismiss()
        except Exception:
            pass
        self._active_dialog = None

    def _is_dialog_active(self) -> bool:
        try:
            if self._active_dialog is not None:
                return bool(self._active_dialog.isShowing())
        except Exception:
            pass
        return False

    def _notify_subscribed(self, was_expired=False):
        self.plugin.set_setting("was_subscribed", True)
        self.plugin.set_setting("was_expired_state", False)
        from ui.bulletin import BulletinHelper
        msg_key = "sub_thank_you_after_expired" if was_expired else "sub_thank_you"
        BulletinHelper.show_success(self.tr(msg_key))

    def _check_subscription_change_instant(self):
        try:
            if not self.plugin.get_setting("was_subscribed", False):
                if self.is_subscribed():
                    was_exp = bool(self.plugin.get_setting("was_expired_state", False))
                    self.plugin.set_setting("was_subscribed", True)
                    self.plugin.set_setting("was_expired_state", False)
                    self._dismiss_active_dialog()
                    self._notify_subscribed(was_expired=was_exp)
        except Exception:
            pass

    def _start_subscription_watcher(self):
        def watcher_loop():
            import time
            from android_utils import run_on_ui_thread
            time.sleep(5.0)
            if self._stopped: return

            while not self._stopped:
                try:
                    time.sleep(30.0)
                    if self._stopped: break

                    if self.plugin.get_setting("was_subscribed", False):
                        continue

                    if self.is_subscribed():
                        was_exp = bool(self.plugin.get_setting("was_expired_state", False))
                        self.plugin.set_setting("was_subscribed", True)
                        self.plugin.set_setting("was_expired_state", False)
                        def on_sub():
                            self._dismiss_active_dialog()
                            self._notify_subscribed(was_expired=was_exp)
                        run_on_ui_thread(on_sub)
                except Exception:
                    pass
        import threading
        t = threading.Thread(target=watcher_loop, daemon=True)
        t.start()

    def _check_initial_subscription_flow(self):
        def flow():
            import time
            try:
                now = time.time()
                install_time = float(self.plugin.get_setting("install_time", 0.0) or 0.0)
                if install_time <= 0:
                    install_time = now
                    self.plugin.set_setting("install_time", install_time)

                if self.is_subscribed():
                    was_exp = bool(self.plugin.get_setting("was_expired_state", False))
                    self.plugin.set_setting("was_subscribed", True)
                    self.plugin.set_setting("was_expired_state", False)
                    if was_exp:
                        self._notify_subscribed(was_expired=True)
                    return

                if self.plugin.get_setting("was_subscribed", False):
                    return

                trial_days = float(self._get_links().get("trial_days", 7))
                trial_sec = trial_days * 86400.0

                if (now - install_time) < trial_sec:
                    welcome_shown = bool(self.plugin.get_setting("welcome_shown", False))
                    if not welcome_shown:
                        self.plugin.set_setting("welcome_shown", True)
                        self._show_welcome_card()
                else:
                    self.plugin.set_setting("was_expired_state", True)
                    self._show_expired_card()
            except Exception:
                pass
        from android_utils import run_on_ui_thread
        run_on_ui_thread(flow, 1500)

    def _create_card_content(self, act, title_text, message_text):
        try:
            from android.widget import LinearLayout, TextView, ImageView
            from android.view import Gravity
            from org.telegram.messenger import AndroidUtilities
            from org.telegram.ui.ActionBar import Theme
            from client_utils import create_sticker_drawable

            dp = AndroidUtilities.dp

            layout = LinearLayout(act)
            layout.setOrientation(LinearLayout.VERTICAL)
            layout.setGravity(Gravity.CENTER_HORIZONTAL)
            layout.setPadding(dp(24), dp(20), dp(24), dp(10))

            sticker_drawable = None
            if self.icon_sticker:
                try:
                    sticker_drawable = create_sticker_drawable(self.icon_sticker, dp(120), dp(120))
                except Exception:
                    pass

            if sticker_drawable is not None:
                iv = ImageView(act)
                iv.setImageDrawable(sticker_drawable)
                lp_iv = LinearLayout.LayoutParams(dp(120), dp(120))
                lp_iv.gravity = Gravity.CENTER_HORIZONTAL
                lp_iv.bottomMargin = dp(14)
                layout.addView(iv, lp_iv)

            if title_text:
                tt = TextView(act)
                tt.setText(title_text)
                tt.setTextSize(19.0)
                tt.setTypeface(AndroidUtilities.bold())
                tt.setTextColor(Theme.getColor(Theme.key_dialogTextBlack))
                tt.setGravity(Gravity.CENTER_HORIZONTAL)
                lp_t = LinearLayout.LayoutParams(-1, -2)
                lp_t.bottomMargin = dp(8)
                layout.addView(tt, lp_t)

            if message_text:
                mt = TextView(act)
                mt.setText(message_text)
                mt.setTextSize(15.0)
                mt.setTextColor(Theme.getColor(Theme.key_dialogTextBlack))
                mt.setLineSpacing(float(dp(3)), 1.0)
                mt.setGravity(Gravity.CENTER_HORIZONTAL)
                lp_m = LinearLayout.LayoutParams(-1, -2)
                mt.setLayoutParams(lp_m)
                layout.addView(mt)

            return layout
        except Exception:
            return None

    def _show_welcome_card(self):
        def show():
            try:
                if self._is_dialog_active(): return
                from client_utils import get_last_fragment
                frag = get_last_fragment()
                if not frag: return
                act = frag.getParentActivity()
                if not act: return

                links = self._get_links()
                url = links.get("channel_url", "https://t.me/MaxExteraPlugins")

                from ui.alert import AlertDialogBuilder
                b = AlertDialogBuilder(act)
                content = self._create_card_content(act, self.tr("install_card_title"), self.tr("install_card_msg"))
                if content is not None:
                    b.set_view(content)
                else:
                    b.set_title(self.tr("install_card_title"))
                    b.set_message(self.tr("install_card_msg"))

                def on_sub(d, w):
                    self._dismiss_active_dialog()
                    self._open_url(url)
                    def check_after():
                        if self.is_subscribed():
                            self._notify_subscribed(was_expired=False)
                    from android_utils import run_on_ui_thread
                    run_on_ui_thread(check_after, 3000)

                def on_later(d, w):
                    import time
                    self._dismiss_active_dialog()
                    self.plugin.set_setting("last_remind_time", time.time())

                b.set_positive_button(self.tr("subscribe_btn"), on_sub)
                b.set_negative_button(self.tr("remind_later_btn"), on_later)
                self._active_dialog = b.show()
            except Exception:
                pass
        from android_utils import run_on_ui_thread
        run_on_ui_thread(show)

    def _show_expired_card(self):
        def show():
            try:
                if self._is_dialog_active(): return
                from client_utils import get_last_fragment
                frag = get_last_fragment()
                if not frag: return
                act = frag.getParentActivity()
                if not act: return

                links = self._get_links()
                url = links.get("channel_url", "https://t.me/MaxExteraPlugins")

                from ui.alert import AlertDialogBuilder
                from ui.bulletin import BulletinHelper
                b = AlertDialogBuilder(act)
                content = self._create_card_content(act, self.tr("trial_expired_title"), self.tr("trial_expired_msg"))
                if content is not None:
                    b.set_view(content)
                else:
                    b.set_title(self.tr("trial_expired_title"))
                    b.set_message(self.tr("trial_expired_msg"))

                def on_sub(d, w):
                    self._dismiss_active_dialog()
                    self._open_url(url)
                    def check_after():
                        if self.is_subscribed():
                            self.plugin.set_setting("was_subscribed", True)
                            self.plugin.set_setting("was_expired_state", False)
                            self._notify_subscribed(was_expired=True)
                    from android_utils import run_on_ui_thread
                    run_on_ui_thread(check_after, 3000)

                def on_check(d, w):
                    self._dismiss_active_dialog()
                    if self.is_subscribed():
                        self.plugin.set_setting("was_subscribed", True)
                        self.plugin.set_setting("was_expired_state", False)
                        self._notify_subscribed(was_expired=True)
                    else:
                        BulletinHelper.show_error(self.tr("sub_not_found"))
                        from android_utils import run_on_ui_thread
                        run_on_ui_thread(self._show_expired_card, 500)

                b.set_positive_button(self.tr("subscribe_btn"), on_sub)
                b.set_negative_button(self.tr("check_sub_btn"), on_check)
                self._active_dialog = b.show()
            except Exception:
                pass
        from android_utils import run_on_ui_thread
        run_on_ui_thread(show)
class AudioRouterPlugin(BasePlugin):
    def on_app_event(self, event_type):
        if hasattr(self, "_author_helper"):
            self._author_helper.on_event(event_type)

    def __init__(self):
        super().__init__()
        self.devices: List[AudioDeviceItem] = []

    def on_plugin_load(self):
        self._author_helper = AuthorChannelHelper(self, icon_sticker="MaxExteraPluginsStickers/1")
        self._author_helper.on_load()
        self.refresh_devices()
        self.apply_saved_routing()

    def on_plugin_unload(self):
        if hasattr(self, "_author_helper"):
            self._author_helper.on_unload()
        self.reset_to_system()

    def reset_to_system(self):
        try:
            am = AudioHardwareManager.get_manager()
            if hasattr(am, 'clearCommunicationDevice'):
                am.clearCommunicationDevice()
            if hasattr(am, 'setStreamMute'):
                for i in [0, 2, 3, 5]:
                    am.setStreamMute(i, False)
            am.setMode(0)
        except Exception:
            pass

    def refresh_devices(self):
        self.devices = AudioHardwareManager.scan_devices()
        
        try:
            current_inputs = [f"{d.name}|{d.type_id}" for d in self.devices if d.is_input]
            history_inputs = self.get_setting("history_inputs", [])
            updated_in = list(history_inputs)
            for ci in current_inputs:
                if ci not in updated_in:
                    updated_in.append(ci)
            if updated_in != history_inputs:
                self.set_setting("history_inputs", updated_in)

            current_outputs = [f"{d.name}|{d.type_id}" for d in self.devices if d.is_output]
            history_outputs = self.get_setting("history_outputs", [])
            updated_out = list(history_outputs)
            for co in current_outputs:
                if co not in updated_out:
                    updated_out.append(co)
            if updated_out != history_outputs:
                self.set_setting("history_outputs", updated_out)
        except Exception:
            pass

    def apply_saved_routing(self):
        if not bool(self.get_setting("plugin_active_master", False)):
            self.reset_to_system()
            return

        try:
            saved_in = self.get_setting("saved_input_name", "default")
            saved_out = self.get_setting("saved_output_name", "default")
            
            high_priority = bool(self.get_setting("high_priority_key", False))
            scoop_protect = bool(self.get_setting("scoop_protection_key", False))
            
            mute_master = bool(self.get_setting("mute_master_key", False))
            mute_vcs = bool(self.get_setting("mute_vcs_key", False))
            mute_video_notes = bool(self.get_setting("mute_video_notes_key", False))
            mute_private_calls = bool(self.get_setting("mute_private_calls_key", False))
            mute_group_calls = bool(self.get_setting("mute_group_calls_key", False))
            mute_streams = bool(self.get_setting("mute_streams_key", False))
            
            input_item = None
            output_item = None
            
            if saved_in != "default":
                for d in self.devices:
                    if d.is_input and f"{d.name}|{d.type_id}" == saved_in:
                        input_item = d
                        break
            
            if saved_out != "default":
                for d in self.devices:
                    if d.is_output and f"{d.name}|{d.type_id}" == saved_out:
                        output_item = d
                        break
                        
            AudioHardwareManager.apply_routing(
                input_item, output_item, high_priority, scoop_protect,
                mute_master, mute_vcs, mute_video_notes, mute_private_calls, mute_group_calls, mute_streams
            )
        except Exception:
            pass

    def _open_url(self, url):
        def handler(view):
            try:
                Browser = jclass('org.telegram.messenger.browser.Browser')
                activity = None
                try:
                    AndroidUtilities = jclass('org.telegram.messenger.AndroidUtilities')
                    activity = AndroidUtilities.findActivity(view.getContext())
                except Exception:
                    pass
                if activity is None:
                    try:
                        from client_utils import get_current_fragment
                        fragment = get_current_fragment()
                        if fragment is not None:
                            activity = fragment.getParentActivity()
                    except Exception:
                        pass
                if activity is None:
                    ApplicationLoader = jclass('org.telegram.messenger.ApplicationLoader')
                    activity = ApplicationLoader.applicationContext
                Browser.openUrl(activity, url)
            except Exception:
                pass
        return handler

    def _on_master_toggle(self, new_value: bool):
        self.set_setting("plugin_active_master", new_value, reload_settings=True)
        if new_value:
            self.refresh_devices()
            self.apply_saved_routing()
            BulletinHelper.show_success("Audio Router Pro активен")
        else:
            self.reset_to_system()
            BulletinHelper.show_info("Управление звуком передано Android")

    def _on_mute_master_toggle(self, new_value: bool):
        self.set_setting("mute_master_key", new_value, reload_settings=True)
        self.apply_saved_routing()

    def _on_input_changed(self, new_index: int):
        history_inputs = self.get_setting("history_inputs", [])
        all_known_inputs = ["default"] + history_inputs
        if 0 <= new_index < len(all_known_inputs):
            self.set_setting("saved_input_name", all_known_inputs[new_index])
            self.set_setting("selected_input_key", new_index)
        self.apply_saved_routing()

    def _on_output_changed(self, new_index: int):
        history_outputs = self.get_setting("history_outputs", [])
        all_known_outputs = ["default"] + history_outputs
        if 0 <= new_index < len(all_known_outputs):
            self.set_setting("saved_output_name", all_known_outputs[new_index])
            self.set_setting("selected_output_key", new_index)
        self.apply_saved_routing()

    def _on_refresh_click(self, view):
        self.refresh_devices()
        self.set_setting("_ts", str(time.time()), reload_settings=True)
        BulletinHelper.show_success("Список подключений обновлен!")

    def _on_generic_setting_change(self, new_value: bool):
        self.apply_saved_routing()

    def create_settings(self):
        try:
            items = self._inner_create_settings()
        except Exception:
            items = []
        if hasattr(self, '_author_helper'):
            return self._author_helper.prepend_settings(items)
        return items

    def _inner_create_settings(self):
        is_active = bool(self.get_setting("plugin_active_master", False))

        ui_elements = [
            Header(text="Информация"),
            Text(
                text="Документация",
                icon="msg_link",
                on_click=self._open_url("https://telegra.ph/Dokumentaciya-k-plaginu-Audio-Router-06-28"),
            ),
            Text(
                text="Канал автора",
                icon="msg_channel",
                on_click=self._open_url("https://t.me/MaxExteraPlugins"),
            ),
            Divider(),
            Header(text="Глобальный статус плагина"),
            Switch(
                key="plugin_active_master",
                text="Включить плагин",
                default=False,
                subtext="Если выключено — плагин спит и ни на что не влияет.",
                icon="msg_permissions",
                on_change=self._on_master_toggle
            ),
            Divider()
        ]

        if not is_active:
            ui_elements.append(Text(text="ℹ️  Плагин сейчас выключен. Все настройки будут доступны после активации главного тумблера.", red=False))
            return ui_elements

        saved_in = self.get_setting("saved_input_name", "default")
        saved_out = self.get_setting("saved_output_name", "default")
        
        history_inputs = self.get_setting("history_inputs", [])
        history_outputs = self.get_setting("history_outputs", [])
        
        current_inputs = [f"{d.name}|{d.type_id}" for d in self.devices if d.is_input]
        current_outputs = [f"{d.name}|{d.type_id}" for d in self.devices if d.is_output]

        inputs_ui = []
        default_in_prefix = "✅ " if saved_in == "default" else "⠀ "
        inputs_ui.append(f"{default_in_prefix}По умолчанию")
        default_in_idx = 0

        for idx, key_name in enumerate(history_inputs):
            raw_name = key_name.split("|")[0]
            is_connected = key_name in current_inputs
            is_selected = (key_name == saved_in)
            prefix = "✅ " if (is_selected and is_connected) else "⚠️ " if (is_selected and not is_connected) else "⠀ " if is_connected else "❌ "
            inputs_ui.append(f"{prefix}{raw_name}")
            if is_selected: default_in_idx = idx + 1

        outputs_ui = []
        default_out_prefix = "✅ " if saved_out == "default" else "⠀ "
        outputs_ui.append(f"{default_out_prefix}По умолчанию")
        default_out_idx = 0

        for idx, key_name in enumerate(history_outputs):
            raw_name = key_name.split("|")[0]
            is_connected = key_name in current_outputs
            is_selected = (key_name == saved_out)
            prefix = "✅ " if (is_selected and is_connected) else "⚠️ " if (is_selected and not is_connected) else "⠀ " if is_connected else "❌ "
            outputs_ui.append(f"{prefix}{raw_name}")
            if is_selected: default_out_idx = idx + 1

        ui_elements.extend([
            Text(
                text="Обновить статус подключений",
                subtext="Обновить доступные устройства",
                icon="msg_retry",
                on_click=self._on_refresh_click
            ),
            Divider(),
            
            Header(text="Раздельный аудиопоток"),
            Selector(
                key="selected_input_key",
                text="Микрофон записи (Ввод)",
                default=default_in_idx,
                items=inputs_ui,
                icon="msg_audio",
                on_change=self._on_input_changed
            ),
            Selector(
                key="selected_output_key",
                text="Устройство воспроизведения (Вывод)",
                default=default_out_idx,
                items=outputs_ui,
                icon="msg_speaker",
                on_change=self._on_output_changed
            ),
            Divider(),
            
            Header(text="Принудительная тишина"),
            Switch(
                key="mute_master_key",
                text="Использовать тишину",
                default=False,
                subtext="Позволяет аппаратно заглушить звук (до 0%) для выбранных типов медиафайлов и звонков в Telegram (пока не увеличить громкость вручную)",
                icon="msg_mute",
                on_change=self._on_mute_master_toggle
            )
        ])

        if bool(self.get_setting("mute_master_key", False)):
            ui_elements.extend([
                Switch(
                    key="mute_vcs_key",
                    text="     Голосовые сообщения",
                    default=False,
                    on_change=self._on_generic_setting_change
                ),
                Switch(
                    key="mute_video_notes_key",
                    text="     Видео сообщения",
                    default=False,
                    on_change=self._on_generic_setting_change
                ),
                Switch(
                    key="mute_private_calls_key",
                    text="     Звонки в личных чатах",
                    default=False,
                    on_change=self._on_generic_setting_change
                ),
                Switch(
                    key="mute_group_calls_key",
                    text="     Групповые звонки",
                    default=False,
                    on_change=self._on_generic_setting_change
                ),
                Switch(
                    key="mute_streams_key",
                    text="     Трансляции",
                    default=False,
                    on_change=self._on_generic_setting_change
                )
            ])

        ui_elements.extend([
            Divider(),
            Header(text="Дополнительные низкоуровневые твики"),
            Switch(
                key="high_priority_key",
                text="Аудио-фокус высокого приоритета",
                default=False,
                subtext="Удерживает режим связи Android (MODE_IN_COMMUNICATION). Включайте только для фиксации раздельного звука.",
                on_change=self._on_generic_setting_change
            ),
            Switch(
                key="scoop_protection_key",
                text="Защита от случайной утечки",
                default=False,
                subtext="Запрещает операционной системе переводить звук на громкую связь смартфона.",
                on_change=self._on_generic_setting_change
            )
        ])

        return ui_elements
