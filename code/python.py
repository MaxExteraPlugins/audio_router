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
__version__ = "1.8.7"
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
    def _set_stream_muted(cls, am, stream_id: int, muted: bool):
        try:
            Build = jclass('android.os.Build$VERSION')
            if int(Build.SDK_INT) >= 23:
                # ADJUST_MUTE = -100, ADJUST_UNMUTE = 100
                am.adjustStreamVolume(stream_id, -100 if muted else 100, 0)
                return
        except Exception:
            pass
        try:
            if hasattr(am, 'setStreamMute'):
                am.setStreamMute(stream_id, muted)
            elif muted:
                am.setStreamVolume(stream_id, 0, 0)
        except Exception:
            pass

    @classmethod
    def apply_routing(cls, input_item: AudioDeviceItem, output_item: AudioDeviceItem, high_priority: bool, scoop_protection: bool, 
                      mute_master: bool, mute_vcs: bool, mute_video_notes: bool, mute_private_calls: bool, mute_group_calls: bool, mute_streams: bool):
        try:
            am = cls.get_manager()

            if mute_master:
                mute_calls = bool(mute_private_calls or mute_group_calls)
                mute_media = bool(mute_vcs or mute_video_notes or mute_streams)
                cls._set_stream_muted(am, 0, mute_calls)
                cls._set_stream_muted(am, 3, mute_media)
            else:
                for stream_id in (0, 2, 3, 5):
                    cls._set_stream_muted(am, stream_id, False)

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
                routed = False
                if hasattr(am, 'setCommunicationDevice') and hasattr(am, 'getAvailableCommunicationDevices'):
                    try:
                        avail = am.getAvailableCommunicationDevices()
                        comm_dev = None
                        if avail is not None:
                            for i in range(avail.size()):
                                cdev = avail.get(i)
                                if cdev.getId() == target_out_dev.getId():
                                    comm_dev = cdev
                                    break
                            if comm_dev is None:
                                target_type = target_out_dev.getType()
                                for i in range(avail.size()):
                                    cdev = avail.get(i)
                                    if cdev.getType() == target_type:
                                        comm_dev = cdev
                                        break
                        if comm_dev is not None:
                            am.setCommunicationDevice(comm_dev)
                            routed = True
                    except Exception:
                        routed = False
                if not routed:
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
    GLOBAL_PREFS_NAME = "max_extera_plugins_global"
    HINT_TAG = "mep_sub_hint_cell"

    DEFAULT_LINKS = {
        "channel_username": "MaxExteraPlugins",
        "channel_url": "https://t.me/MaxExteraPlugins",
        "header": {"ru": "MaxExteraPlugins", "en": "MaxExteraPlugins"},
        "buttons": [
            {"title": {"ru": "Канал автора", "en": "Author's Channel"}, "icon": "msg_channel", "url": "https://t.me/MaxExteraPlugins"},
            {"title": {"ru": "Сообщить о баге", "en": "Report a bug"}, "icon": "msg_help", "url": "https://t.me/MaxExteraBot"}
        ]
    }

    _TEXTS = {
        "hint_title": {"ru": "MaxExteraPlugins", "en": "MaxExteraPlugins"},
        "hint_subtitle": {
            "ru": "Вы используете наши плагины — будем рады подписке!",
            "en": "You use our plugins — we'd appreciate your subscription!"
        },
        "settings_channel": {"ru": "Канал автора", "en": "Author's Channel"},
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
        self._not_sub_verified = False
        self._recheck_on_resume = False
        self._dialogs_hooks = []

    def _get_global_prefs(self):
        try:
            from org.telegram.messenger import ApplicationLoader
            ctx = ApplicationLoader.applicationContext
            if ctx is not None:
                return ctx.getSharedPreferences(self.GLOBAL_PREFS_NAME, 0)
        except Exception:
            pass
        return None

    def _get_g_bool(self, key: str, default: bool = False) -> bool:
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                return bool(prefs.getBoolean(key, default))
        except Exception:
            pass
        return default

    def _set_g_bool(self, key: str, val: bool):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                prefs.edit().putBoolean(key, bool(val)).apply()
        except Exception:
            pass

    def _get_g_long(self, key: str, default: int = 0) -> int:
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                return int(prefs.getLong(key, int(default)))
        except Exception:
            pass
        return int(default)

    def _set_g_long(self, key: str, val: int):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                prefs.edit().putLong(key, int(val)).apply()
        except Exception:
            pass

    def _get_g_str(self, key: str, default=None):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                return prefs.getString(key, default)
        except Exception:
            pass
        return default

    def _set_g_str(self, key: str, val: str):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                prefs.edit().putString(key, str(val)).apply()
        except Exception:
            pass

    def _is_globally_dismissed(self) -> bool:
        if self._get_g_bool("sub_card_dismissed", False):
            return True
        try:
            if bool(self.plugin.get_setting("never_show_sub_prompt", False)):
                self._set_g_bool("sub_card_dismissed", True)
                return True
        except Exception:
            pass
        return False

    def _is_globally_subscribed(self) -> bool:
        if self._get_g_bool("sub_was_subscribed", False):
            return True
        try:
            if bool(self.plugin.get_setting("was_subscribed", False)):
                self._set_g_bool("sub_was_subscribed", True)
                return True
        except Exception:
            pass
        return False

    def on_load(self):
        self._stopped = False
        self._not_sub_verified = False
        self._recheck_on_resume = False
        self._load_remote_links_async()
        if not self._is_globally_dismissed() and not self._is_globally_subscribed():
            self._install_dialogs_hooks()
            self._check_initial_subscription_flow()

    def on_event(self, event_type):
        try:
            if self._stopped or not self._recheck_on_resume:
                return
            if self._is_globally_dismissed() or self._is_globally_subscribed():
                self._recheck_on_resume = False
                self._hide_hint_now()
                return
            name = str(event_type).upper()
            if name.endswith("START") or name.endswith("RESUME"):
                self._recheck_on_resume = False
                def _bg_check():
                    try:
                        if self._stopped:
                            return
                        if self.is_subscribed():
                            self._set_g_bool("sub_was_subscribed", True)
                            try:
                                self.plugin.set_setting("was_subscribed", True)
                            except Exception:
                                pass
                            self._not_sub_verified = False
                            self._hide_hint_now()
                    except Exception:
                        pass
                from client_utils import run_on_queue, EXTERNAL_NETWORK_QUEUE
                run_on_queue(_bg_check, EXTERNAL_NETWORK_QUEUE)
        except Exception:
            pass

    def on_unload(self):
        self._stopped = True
        self._unhook_dialogs()

    def is_allowed(self) -> bool:
        return True

    def _get_links(self) -> dict:
        import json
        raw = self._get_g_str("remote_links_cache", None)
        if not raw:
            raw = self.plugin.get_setting("remote_links_cache", None)
        if raw:
            try:
                data = json.loads(str(raw))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return self.DEFAULT_LINKS

    def _load_remote_links_async(self):
        def worker():
            try:
                if self._stopped:
                    return
                import time, urllib.request, json
                now = int(time.time())
                last_ts = self._get_g_long("remote_links_cache_ts", 0)
                if not last_ts:
                    last_ts = int(self.plugin.get_setting("remote_links_cache_ts", 0) or 0)
                cached = self._get_g_str("remote_links_cache", None) or self.plugin.get_setting("remote_links_cache", None)
                if now - last_ts < 21600 and cached:
                    cid = self._get_g_long("resolved_channel_id", 0) or int(self.plugin.get_setting("resolved_channel_id", 0) or 0)
                    if not cid:
                        links = self._get_links()
                        self._resolve_channel_in_telegram(links.get("channel_username", "MaxExteraPlugins"))
                    return
                req = urllib.request.Request(self.CONFIG_URL, headers={"User-Agent": "MaxExteraPlugins"})
                with urllib.request.urlopen(req, timeout=4) as resp:
                    if resp.status == 200 and not self._stopped:
                        data = json.loads(resp.read().decode("utf-8"))
                        if isinstance(data, dict):
                            raw_str = json.dumps(data)
                            self._set_g_str("remote_links_cache", raw_str)
                            self._set_g_long("remote_links_cache_ts", now)
                            try:
                                self.plugin.set_setting("remote_links_cache", raw_str)
                                self.plugin.set_setting("remote_links_cache_ts", now)
                            except Exception:
                                pass
                            self._resolve_channel_in_telegram(data.get("channel_username", "MaxExteraPlugins"))
            except Exception:
                pass
        from client_utils import run_on_queue, EXTERNAL_NETWORK_QUEUE
        run_on_queue(worker, EXTERNAL_NETWORK_QUEUE)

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
            from org.telegram.tgnet import TLRPC, ConnectionsManager
            from client_utils import RequestCallback
            clean_user = str(username or "").lstrip("@")
            if not clean_user:
                return
            acc = int(UserConfig.selectedAccount)
            mc = MessagesController.getInstance(acc)
            if not mc:
                return
            req = TLRPC.TL_contacts_resolveUsername()
            req.username = clean_user
            helper_ref = self
            def _on_resolved(response, error):
                try:
                    if helper_ref._stopped or error is not None or response is None:
                        return
                    chats = getattr(response, "chats", None)
                    if chats is not None and chats.size() > 0:
                        try:
                            MessagesController.getInstance(acc).putChats(chats, False)
                        except Exception:
                            pass
                        c = chats.get(0)
                        cid = int(getattr(c, "id", 0) or 0)
                        if cid > 0:
                            helper_ref._set_g_long("resolved_channel_id", cid)
                            try:
                                helper_ref.plugin.set_setting("resolved_channel_id", cid)
                            except Exception:
                                pass
                except Exception:
                    pass
            ConnectionsManager.getInstance(acc).sendRequest(req, RequestCallback(_on_resolved, acc))
        except Exception:
            pass

    def is_subscribed(self) -> bool:
        try:
            from org.telegram.messenger import UserConfig, MessagesController, MessagesStorage
            from java.lang import Long as JLong
            links = self._get_links()
            target = str(links.get("channel_username", "MaxExteraPlugins") or "MaxExteraPlugins").lower().lstrip("@")
            saved_cid = self._get_g_long("resolved_channel_id", 0) or int(self.plugin.get_setting("resolved_channel_id", 0) or 0)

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
                                    self._set_g_long("resolved_channel_id", cid)
                                    try:
                                        self.plugin.set_setting("resolved_channel_id", cid)
                                    except Exception:
                                        pass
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
                            d_all = mc.getAllDialogs() if hasattr(mc, "getAllDialogs") else getattr(mc, "allDialogs", None)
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
                                                        self._set_g_long("resolved_channel_id", cid)
                                                        try:
                                                            self.plugin.set_setting("resolved_channel_id", cid)
                                                        except Exception:
                                                            pass
                                                    left = bool(getattr(c, "left", True))
                                                    kicked = bool(getattr(c, "kicked", False))
                                                    if not left and not kicked:
                                                        return True
                        except Exception:
                            pass

                    # 4. Storage check (SQLite on disk)
                    if storage is not None and saved_cid:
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
                                cur = db.queryFinalized("SELECT did FROM dialogs WHERE did = ?", [JLong(-saved_cid)])
                                if cur is not None:
                                    has_row = bool(cur.next())
                                    cur.dispose()
                                    if has_row:
                                        return True
                        except Exception:
                            pass
                except Exception:
                    pass
        except Exception:
            pass
        return False

    def _build_author_items(self):
        from ui.settings import Header, Text
        links = self._get_links()
        buttons_config = links.get("buttons")

        author_items = []
        if isinstance(buttons_config, list):
            for btn in buttons_config:
                if not isinstance(btn, dict):
                    continue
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

                if not url:
                    continue

                title_data = btn.get("title")
                if isinstance(title_data, dict):
                    title = title_data.get("ru" if self.is_ru() else "en") or title_data.get("en") or title_data.get("ru") or ""
                elif isinstance(title_data, str) and title_data:
                    title = title_data
                else:
                    title = btn.get("title_ru" if self.is_ru() else "title_en") or btn.get("title_ru") or btn.get("title_en") or ""

                if not title:
                    continue
                icon = str(btn.get("icon") or "msg_channel").strip()

                def make_click(u):
                    return lambda v=None: self._open_url(u, v)

                author_items.append(Text(text=title, icon=icon, on_click=make_click(url)))
        else:
            for k, text_key, icon_name in [
                ("channel_url", "settings_channel", "msg_channel"),
                ("bug_report_url", "settings_bug_report", "msg_help")
            ]:
                u = str(links.get(k) or "").strip()
                if u:
                    author_items.append(Text(text=self.tr(text_key), icon=icon_name, on_click=lambda v=None, target_u=u: self._open_url(target_u, v)))

        hdr = links.get("header") or "MaxExteraPlugins"
        if isinstance(hdr, dict):
            hdr_text = hdr.get("ru" if self.is_ru() else "en") or hdr.get("ru") or hdr.get("en") or "MaxExteraPlugins"
        else:
            hdr_text = str(hdr)
        return hdr_text, author_items

    def append_settings(self, original_items=None) -> list:
        from ui.settings import Header, Divider

        if original_items and any(getattr(x, "text", "") == "MaxExteraPlugins" for x in original_items if type(x).__name__ == "Header"):
            return original_items

        hdr_text, author_items = self._build_author_items()
        res = list(original_items) if original_items else []
        if author_items:
            if res and type(res[-1]).__name__ != "Divider":
                res.append(Divider())
            res.append(Header(text=hdr_text))
            res.extend(author_items)
        return res

    def prepend_settings(self, original_items=None) -> list:
        return self.append_settings(original_items)

    def _is_main_dialogs_screen(self, fragment) -> bool:
        try:
            if fragment is None:
                return False
            if str(fragment.getClass().getName()) != "org.telegram.ui.DialogsActivity":
                return False
            from hook_utils import get_private_field
            try:
                fid = get_private_field(fragment, "folderId")
                if fid is not None and int(fid) != 0:
                    return False
            except Exception:
                pass
            try:
                only_sel = get_private_field(fragment, "onlySelect")
                if bool(only_sel):
                    return False
            except Exception:
                pass
            return True
        except Exception:
            return False

    def _get_current_dialogs_fragment(self):
        try:
            from java import jclass
            LaunchActivity = jclass("org.telegram.ui.LaunchActivity")
            if hasattr(LaunchActivity, "getLastFragmentIncludeMainTabs"):
                f = LaunchActivity.getLastFragmentIncludeMainTabs()
                if f is not None and self._is_main_dialogs_screen(f):
                    return f
        except Exception:
            pass
        try:
            from client_utils import get_last_fragment
            f = get_last_fragment()
            if f is not None and self._is_main_dialogs_screen(f):
                return f
        except Exception:
            pass
        return None

    def _install_dialogs_hooks(self):
        if self._dialogs_hooks:
            return
        try:
            from hook_utils import find_class
            from base_plugin import MethodHook
            hook_all = getattr(self.plugin, "hook_all_methods", None)
            if hook_all is None:
                return
            dialogs_clazz = find_class("org.telegram.ui.DialogsActivity")
            if dialogs_clazz is None:
                return
            helper_ref = self

            class _MepDialogsHook(MethodHook):
                def after_hooked_method(self, param):
                    try:
                        if helper_ref._stopped or not helper_ref._not_sub_verified:
                            return
                        if helper_ref._is_globally_dismissed() or helper_ref._is_globally_subscribed():
                            helper_ref._hide_hint_on_fragment(param.thisObject)
                            return
                        helper_ref._show_hint_on_fragment(param.thisObject)
                    except Exception:
                        pass

            h_cls = _MepDialogsHook()
            for mname in ("onResume", "onBecomeFullyVisible"):
                try:
                    uh = hook_all(dialogs_clazz, mname, h_cls)
                    if uh is not None:
                        if isinstance(uh, (list, tuple, set)):
                            self._dialogs_hooks.extend([h for h in uh if h is not None])
                        else:
                            self._dialogs_hooks.append(uh)
                except Exception:
                    pass
        except Exception:
            pass

    def _unhook_dialogs(self):
        unhook = getattr(self.plugin, "unhook_method", None)
        if unhook is not None:
            for h in self._dialogs_hooks:
                try:
                    unhook(h)
                except Exception:
                    pass
        self._dialogs_hooks = []

    def _dismiss_hint_forever(self, top_panel, cell):
        self._set_g_bool("sub_card_dismissed", True)
        self._not_sub_verified = False
        self._recheck_on_resume = False
        self._unhook_dialogs()
        try:
            from android.view import View
            if top_panel is not None and cell is not None:
                if hasattr(top_panel, "setViewVisible"):
                    top_panel.setViewVisible(cell, False)
                else:
                    cell.setVisibility(View.GONE)
        except Exception:
            pass

    def _hide_hint_on_fragment(self, fragment):
        try:
            if fragment is None:
                return
            from hook_utils import get_private_field
            from android.view import View
            top_panel = get_private_field(fragment, "topPanelLayout")
            if top_panel is None:
                return
            cell = top_panel.findViewWithTag(self.HINT_TAG)
            if cell is not None:
                if hasattr(top_panel, "setViewVisible"):
                    top_panel.setViewVisible(cell, False)
                else:
                    cell.setVisibility(View.GONE)
        except Exception:
            pass

    def _hide_hint_now(self):
        def _ui():
            try:
                self._hide_hint_on_fragment(self._get_current_dialogs_fragment())
            except Exception:
                pass
        try:
            from android_utils import run_on_ui_thread
            run_on_ui_thread(_ui)
        except Exception:
            pass

    def _show_hint_on_fragment(self, fragment):
        try:
            if self._stopped or not self._is_main_dialogs_screen(fragment):
                return
            if self._is_globally_dismissed() or self._is_globally_subscribed():
                self._hide_hint_on_fragment(fragment)
                return
            from hook_utils import get_private_field
            from android.view import View
            top_panel = get_private_field(fragment, "topPanelLayout")
            if top_panel is None:
                return

            cell = None
            try:
                cell = top_panel.findViewWithTag(self.HINT_TAG)
            except Exception:
                cell = None

            if cell is not None:
                try:
                    if cell.getVisibility() == View.VISIBLE:
                        return
                except Exception:
                    pass

            if cell is None:
                from hook_utils import find_class
                from android_utils import OnClickListener
                hint_cls = find_class("org.telegram.ui.Cells.DialogsHintCell")
                if hint_cls is None:
                    return
                ctx = top_panel.getContext()
                if ctx is None:
                    return
                cell = hint_cls(ctx)
                try:
                    cell.setTag(self.HINT_TAG)
                except Exception:
                    pass
                try:
                    from org.telegram.ui.ActionBar import Theme
                    cell.setBackground(Theme.getSelectorDrawable(False))
                except Exception:
                    pass
                top_panel.addView(cell)

            title = self.tr("hint_title")
            sub = self.tr("hint_subtitle")
            try:
                cell.setText(title, sub, False, False)
            except Exception:
                try:
                    cell.setText(title, sub)
                except Exception:
                    pass

            from android_utils import OnClickListener
            links = self._get_links()
            url = str(links.get("channel_url") or "https://t.me/MaxExteraPlugins")

            def _on_click(v):
                self._recheck_on_resume = True
                self._open_url(url, v)

            def _on_close(v):
                self._dismiss_hint_forever(top_panel, cell)

            cell.setOnClickListener(OnClickListener(_on_click))
            try:
                cell.setOnCloseListener(OnClickListener(_on_close))
            except Exception:
                pass
            try:
                cell.updateColors()
            except Exception:
                pass
            try:
                if hasattr(top_panel, "setViewVisible"):
                    top_panel.setViewVisible(cell, True)
                else:
                    cell.setVisibility(View.VISIBLE)
            except Exception:
                pass
        except Exception:
            pass

    def _check_initial_subscription_flow(self):
        def flow():
            try:
                if self._stopped or self._is_globally_dismissed() or self._is_globally_subscribed():
                    return
                if self.is_subscribed():
                    self._set_g_bool("sub_was_subscribed", True)
                    try:
                        self.plugin.set_setting("was_subscribed", True)
                    except Exception:
                        pass
                    self._unhook_dialogs()
                    return
                if self._stopped or self._is_globally_dismissed():
                    return
                self._not_sub_verified = True
                def _ui():
                    try:
                        if self._stopped or self._is_globally_dismissed() or self._is_globally_subscribed():
                            return
                        frag = self._get_current_dialogs_fragment()
                        if frag is not None:
                            self._show_hint_on_fragment(frag)
                    except Exception:
                        pass
                from android_utils import run_on_ui_thread
                run_on_ui_thread(_ui)
            except Exception:
                pass
        from client_utils import run_on_queue, EXTERNAL_NETWORK_QUEUE
        run_on_queue(flow, EXTERNAL_NETWORK_QUEUE, 1500)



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
        if bool(self.get_setting("plugin_active_master", False)):
            self.apply_saved_routing()

    def on_plugin_unload(self):
        if hasattr(self, "_author_helper"):
            self._author_helper.on_unload()
        if bool(self.get_setting("plugin_active_master", False)):
            self.reset_to_system()

    def reset_to_system(self):
        try:
            am = AudioHardwareManager.get_manager()
            if hasattr(am, 'clearCommunicationDevice'):
                am.clearCommunicationDevice()
            for i in (0, 2, 3, 5):
                AudioHardwareManager._set_stream_muted(am, i, False)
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
                        from client_utils import get_last_fragment
                        fragment = get_last_fragment()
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
            return self._author_helper.append_settings(items)
        return items

    def _inner_create_settings(self):
        is_active = bool(self.get_setting("plugin_active_master", False))

        ui_elements = [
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
                icon="msg_voice_unmuted",
                on_change=self._on_input_changed
            ),
            Selector(
                key="selected_output_key",
                text="Устройство воспроизведения (Вывод)",
                default=default_out_idx,
                items=outputs_ui,
                icon="msg_unmute",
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


# __DEX_BEGIN__
# PLACEHOLDER
# __DEX_END__
