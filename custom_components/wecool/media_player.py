"""MU-1（WeCool）媒体播放器实体：读状态帧 + 指令控制（带乐观更新）。"""
from __future__ import annotations

import asyncio
import logging
import time
from datetime import timedelta

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .wecool_connection import WeCoolConnection

_LOGGER = logging.getLogger(__name__)

DOMAIN = "wecool"

UPDATE_INTERVAL = timedelta(seconds=8)
OPTIMISTIC_WINDOW = 6.0  # 秒；指令发出后先用“期望值”显示，等轮询回来再校正

MODE_TO_SOURCE = {
    "ktv": "KTV模式",
    "movie": "电影模式",
    "music": "音乐模式",
    "online": "电影模式",
    "online_special": "在线点播",
    "android": "安卓主页",
}

SOURCE_COMMANDS = {
    "KTV模式": "CMD,keycode_ktv,END",
    "电影模式": "CMD,keycode_movie,END",
    "音乐模式": "CMD,keycode_music,END",
    "安卓主页": "CMD,keycode_launcher,END",
}

PLAY_STATUS = {
    "play": MediaPlayerState.PLAYING,
    "pause": MediaPlayerState.PAUSED,
    "stop": MediaPlayerState.IDLE,
}

SUPPORTED = (
    MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.VOLUME_MUTE
    | MediaPlayerEntityFeature.VOLUME_STEP
    | MediaPlayerEntityFeature.PREVIOUS_TRACK
    | MediaPlayerEntityFeature.NEXT_TRACK
    | MediaPlayerEntityFeature.TURN_ON
    | MediaPlayerEntityFeature.TURN_OFF
    | MediaPlayerEntityFeature.SELECT_SOURCE
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """建立 coordinator 与实体。"""
    connection: WeCoolConnection = hass.data[DOMAIN][entry.entry_id]
    name = entry.data.get("name", "MU-1 影音主机")

    async def _async_update_state() -> dict:
        """读状态；连不上时返回 online=False，不抛异常（避免刷 ERROR 日志）。"""
        try:
            state = await connection.async_read_state()
        except ConnectionError as err:
            _LOGGER.debug("%s 暂时不可达：%s", name, err)
            return {"online": False}
        return {"online": True, **(state or {})}

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=f"{name} 状态",
        update_method=_async_update_state,
        update_interval=UPDATE_INTERVAL,
    )
    # 先把实体加上，再后台拉状态：设备响应慢时不会拖住整个启动
    async_add_entities([WeCoolMediaPlayer(coordinator, connection, entry, name)])
    hass.async_create_task(coordinator.async_refresh())


class WeCoolMediaPlayer(CoordinatorEntity, MediaPlayerEntity):
    """MU-1 影音主机。"""

    _attr_has_entity_name = False
    _attr_supported_features = SUPPORTED
    _attr_source_list = ["KTV模式", "电影模式", "音乐模式", "安卓主页"]

    def __init__(self, coordinator, connection: WeCoolConnection, entry: ConfigEntry, name: str) -> None:
        super().__init__(coordinator)
        self._connection = connection
        self._entry = entry
        self._attr_name = name
        self._attr_unique_id = f"wecool_{name}"
        self._last_source: str | None = None
        self._optimistic: str | None = None
        self._optimistic_at: float = 0.0
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="WeCool / 蜗牛音响",
            model="MK-3MU-1",
            name=name,
            configuration_url=f"http://{entry.data['host']}:{entry.data['port']}/",
        )

    # ---------- 状态 ----------
    @property
    def _state_data(self) -> dict:
        return self.coordinator.data or {}

    @property
    def available(self) -> bool:
        """设备读不到状态时标记为不可用，而不是报错。"""
        data = self.coordinator.data or {}
        return bool(data.get("online"))

    @property
    def _optimistic_active(self) -> bool:
        return self._optimistic is not None and (time.monotonic() - self._optimistic_at) < OPTIMISTIC_WINDOW

    @property
    def state(self) -> MediaPlayerState:
        playing = (self._state_data.get("playingstatus") or "").lower()
        if playing in PLAY_STATUS:
            return PLAY_STATUS[playing]
        return MediaPlayerState.IDLE

    @property
    def source(self) -> str | None:
        if self._optimistic_active:
            return self._optimistic
        mode = (self._state_data.get("workmode") or "").lower()
        mapped = MODE_TO_SOURCE.get(mode)
        if mapped:
            self._last_source = mapped
            return mapped
        if mode:
            # 未知模式（设备固件会新增，如 online_special）原样显示
            self._last_source = mode
            return mode
        # 设备在“电影模式/安卓桌面”下常报空字符串，保留上一次已知来源
        return self._last_source

    @property
    def media_title(self) -> str | None:
        return self._state_data.get("track")

    @property
    def extra_state_attributes(self) -> dict:
        data = self._state_data
        return {
            "设备模式": data.get("workmode"),
            "播放状态": data.get("playingstatus"),
            "播放模式": data.get("playmode"),
            "音量": data.get("volume"),
            "设备地址": f"{self._entry.data['host']}:{self._entry.data['port']}",
        }


    async def async_added_to_hass(self) -> None:
        """登记 entity -> connection 映射，供 wecool.send_key 使用。"""
        await super().async_added_to_hass()
        mapping = self.hass.data.setdefault("wecool", {}).setdefault("map", {})
        mapping[self.entity_id] = self._connection
    # ---------- 指令 ----------
    async def _send(self, command: str, optimistic: str | None = None) -> bool:
        """发指令后立即返回，状态刷新放到后台，避免按钮卡 2 秒。"""
        if optimistic:
            self._optimistic = optimistic
            self._optimistic_at = time.monotonic()
        ok = await self._connection.async_send_command(command)
        self.async_write_ha_state()
        self.hass.async_create_task(self._delayed_refresh())
        return ok

    async def _delayed_refresh(self) -> None:
        """等设备处理完再读一次真实状态。"""
        await asyncio.sleep(1.0)
        await self.coordinator.async_refresh()

    async def async_media_play(self) -> None:
        await self._send("CMD,keycode_media_play,END")

    async def async_media_pause(self) -> None:
        await self._send("CMD,keycode_media_pause,END")

    async def async_media_stop(self) -> None:
        await self._send("CMD,keycode_media_stop,END")

    async def async_media_previous_track(self) -> None:
        await self._send("CMD,keycode_skip_rev,END")

    async def async_media_next_track(self) -> None:
        await self._send("CMD,keycode_next,END")

    async def async_volume_up(self) -> None:
        await self._send("CMD,keycode_volume_up,END")

    async def async_volume_down(self) -> None:
        await self._send("CMD,keycode_volume_down,END")

    async def async_mute_volume(self, mute: bool) -> None:
        await self._send("CMD,keycode_volume_mute,END")

    async def async_turn_on(self) -> None:
        await self._send("CMD,keycode_on,END", "进场模式")

    async def async_turn_off(self) -> None:
        await self._send("CMD,keycode_off,END", "离场模式")

    async def async_select_source(self, source: str) -> None:
        command = SOURCE_COMMANDS.get(source, "CMD,keycode_launcher,END")
        self._last_source = source

        # 原厂遥控器的“电影/音乐/K歌”都是先开机（进场）再切模式；
        # 设备在待机时不响应纯模式指令，所以这里同样先补一条进场。
        # 若当前已经在目标模式，就不重复发进场，避免重复触发入场画面。
        current = (self._state_data.get("workmode") or "").lower()
        if MODE_TO_SOURCE.get(current) != source:
            await self._connection.async_send_command("CMD,keycode_on,END")
            await asyncio.sleep(1.2)

        await self._send(command, source)









