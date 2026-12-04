"""MU-1 遥控按键（把 TCP/IP 协议里的按键做成按钮实体）。"""
from __future__ import annotations

import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .wecool_connection import WeCoolConnection

_LOGGER = logging.getLogger(__name__)

DOMAIN = "wecool"

# (显示名, keycode, 图标)
BUTTONS: list[tuple[str, str, str]] = [
    ("上", "keycode_dpad_up", "mdi:arrow-up-bold"),
    ("下", "keycode_dpad_down", "mdi:arrow-down-bold"),
    ("左", "keycode_dpad_left", "mdi:arrow-left-bold"),
    ("右", "keycode_dpad_right", "mdi:arrow-right-bold"),
    ("确认", "keycode_dpad_center", "mdi:checkbox-blank-circle-outline"),
    ("返回", "keycode_back", "mdi:arrow-u-left-top"),
    ("菜单", "keycode_menu", "mdi:menu"),
    ("主页", "keycode_home", "mdi:home"),
    ("上一页", "keycode_page_up", "mdi:chevron-double-up"),
    ("下一页", "keycode_page_down", "mdi:chevron-double-down"),
    ("快退", "keycode_skip_rev", "mdi:rewind"),
    ("快进", "keycode_skip_fwd", "mdi:fast-forward"),
    ("重唱", "keycode_replay", "mdi:replay"),
    ("原伴唱", "keycode_voice", "mdi:account-voice"),
    ("升调", "keycode_tone_up", "mdi:music-note-plus"),
    ("原调", "keycode_tone_origin", "mdi:music-note"),
    ("降调", "keycode_tone_down", "mdi:music-note-minus"),
    ("喝彩", "keycode_air_1", "mdi:party-popper"),
    ("献花", "keycode_air_2", "mdi:flower"),
    ("倒彩", "keycode_air_3", "mdi:thumb-down"),
    ("口哨", "keycode_air_4", "mdi:whistle"),
    ("字幕", "keycode_subtitle", "mdi:subtitles"),
    ("音轨", "keycode_audio", "mdi:waveform"),
    ("信息", "keycode_info", "mdi:information-outline"),
    ("电影演示", "keycode_moviedemo", "mdi:movie-play"),
    ("音乐演示", "keycode_musicdemo", "mdi:music-box"),
    ("K歌演示", "keycode_ktvdemo", "mdi:microphone-variant"),
    ("HDMI2", "keycode_hdmi2", "mdi:video-input-hdmi"),
    ("HDMI3", "keycode_hdmi3", "mdi:video-input-hdmi"),
    ("蓝牙", "keycode_bt", "mdi:bluetooth"),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """批量创建按键实体。"""
    connection: WeCoolConnection = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        WeCoolButton(connection, entry, name, key, icon) for name, key, icon in BUTTONS
    )


class WeCoolButton(ButtonEntity):
    """一个遥控按键。"""

    _attr_has_entity_name = False
    _attr_should_poll = False

    def __init__(
        self,
        connection: WeCoolConnection,
        entry: ConfigEntry,
        name: str,
        key: str,
        icon: str,
    ) -> None:
        self._connection = connection
        self._entry = entry
        self._key = key
        self._command = f"CMD,{key},END"
        self._attr_name = f"MU1 {name}"
        self._attr_icon = icon
        self._attr_unique_id = f"wecool_{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
        )

    async def async_added_to_hass(self) -> None:
        """登记到 entity -> connection 映射，供 send_key 服务使用。"""
        hass = self.hass
        mapping = hass.data.setdefault(DOMAIN, {}).setdefault("map", {})
        mapping[self.entity_id] = self._connection

    async def async_press(self) -> None:
        """发一次按键。"""
        ok = await self._connection.async_send_command(self._command)
        if not ok:
            _LOGGER.warning("按键 %s 发送失败（%s）", self._key, self._entry.data.get("host"))

