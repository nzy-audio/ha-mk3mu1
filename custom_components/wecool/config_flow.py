"""配置流：添加设备 + 修改地址（options）。"""
from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback

from .wecool_connection import async_connect_wecool

_LOGGER = logging.getLogger(__name__)

DOMAIN = "wecool"
DEFAULT_PORT = 33080

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required("host"): str,
        vol.Required("port", default=DEFAULT_PORT): int,
        vol.Required("name", default="MU-1 影音主机"): str,
    }
)


class WeCoolConfigFlow(ConfigFlow, domain=DOMAIN):
    """添加设备。"""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return WeCoolOptionsFlow()

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input["host"].strip()
            port = user_input["port"]
            user_input["host"] = host

            try:
                if await async_connect_wecool(host, port):
                    await self.async_set_unique_id(f"{host}:{port}")
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(title=user_input["name"], data=user_input)
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("添加 MU-1 时出错")
                errors["base"] = "unknown"

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_DATA_SCHEMA, errors=errors
        )


class WeCoolOptionsFlow(OptionsFlow):
    """修改设备地址（换 IP 不用删了重建）。"""

    async def async_step_init(self, user_input=None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self.config_entry

        if user_input is not None:
            host = user_input["host"].strip()
            port = user_input["port"]
            if not await async_connect_wecool(host, port):
                errors["base"] = "cannot_connect"
            else:
                new_data = dict(entry.data)
                new_data["host"] = host
                new_data["port"] = port
                self.hass.config_entries.async_update_entry(entry, data=new_data)
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_create_entry(title="", data={})

        schema = vol.Schema(
            {
                vol.Required("host", default=entry.data.get("host", "")): str,
                vol.Required("port", default=entry.data.get("port", DEFAULT_PORT)): int,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
