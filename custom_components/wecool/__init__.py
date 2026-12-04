"""WeCool（MK-3MU-1）集成入口。"""
from __future__ import annotations

import logging
import re

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .wecool_connection import WeCoolConnection

_LOGGER = logging.getLogger(__name__)

DOMAIN = "wecool"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = ["media_player", "button"]

SERVICE_SEND_KEY = "send_key"
KEY_RE = re.compile(r"^[a-z0-9_]+$")

SEND_KEY_SCHEMA = vol.Schema(
    {
        vol.Optional("entity_id"): cv.entity_ids,
        vol.Required("key"): cv.string,
    }
)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """注册 wecool.send_key 服务（覆盖协议里剩下的所有按键）。"""
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN].setdefault("map", {})

    async def _async_send_key(call: ServiceCall) -> None:
        # 只有管理员（或自动化/系统调用）可以发原始按键
        user_id = call.context.user_id
        if user_id is not None:
            user = await hass.auth.async_get_user(user_id)
            if user is None or not user.is_admin:
                raise ServiceValidationError("只有管理员可以发送原始按键")

        key = str(call.data["key"]).strip()
        if key.endswith(".END"):
            key = key[:-4]
        if key.startswith("CMD,"):
            key = key[4:]
        if not KEY_RE.match(key):
            _LOGGER.error("非法的 keycode：%s", call.data["key"])
            return

        command = f"CMD,{key},END"
        connections = hass.data[DOMAIN]["map"]
        targets = call.data.get("entity_id")

        if targets:
            conns = [connections[eid] for eid in targets if eid in connections]
        else:
            conns = list(hass.data[DOMAIN].get("all", {}).values())

        if not conns:
            _LOGGER.error("没有可用的 MU-1 设备（请检查 entity_id）")
            return

        for conn in conns:
            await conn.async_send_command(command)

    hass.services.async_register(
        DOMAIN, SERVICE_SEND_KEY, _async_send_key, schema=SEND_KEY_SCHEMA
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """建立连接并加载平台。"""
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN].setdefault("map", {})
    hass.data[DOMAIN].setdefault("all", {})

    connection = WeCoolConnection(entry.data["host"], entry.data["port"])
    hass.data[DOMAIN][entry.entry_id] = connection
    hass.data[DOMAIN]["all"][entry.entry_id] = connection

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """卸载。"""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        connection = hass.data[DOMAIN].pop(entry.entry_id, None)
        hass.data[DOMAIN].get("all", {}).pop(entry.entry_id, None)
        if connection:
            await connection.async_close()
    return unload_ok


