"""TCP 连接与状态帧解析（MU-1 / WeCool）。"""
from __future__ import annotations

import asyncio
import logging
import re
import socket

_LOGGER = logging.getLogger(__name__)

TIMEOUT = 6.0
READ_TIMEOUT = 4.0
FRAME_RE = re.compile(r"\{([^{}]*)\}")
FIELD_RE = re.compile(r'(\w+)="([^"]*)"')


def parse_state(text: str) -> dict[str, str | None]:
    """从设备回帧里解析状态字段。"""
    data: dict[str, str | None] = {}
    match = FRAME_RE.search(text or "")
    if not match:
        return data
    for key, value in FIELD_RE.findall(match.group(1)):
        data[key] = None if value.lower() in ("null", "", "none") else value
    return data


class WeCoolConnection:
    """每次操作新建一条 TCP 连接（设备处理完一条指令后会断开）。"""

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port
        self._lock = asyncio.Lock()

    async def async_send_command(self, command: str) -> bool:
        """发一条指令，并顺手把设备回帧读掉。"""
        async with self._lock:
            payload = f"{command}\r\n".encode("ascii")
            try:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(self.host, self.port), timeout=TIMEOUT
                )
            except (socket.gaierror, TimeoutError, ConnectionRefusedError, OSError) as ex:
                _LOGGER.warning("连接不上 MU-1 %s:%s（%s）", self.host, self.port, ex)
                return False

            try:
                writer.write(payload)
                await asyncio.wait_for(writer.drain(), timeout=TIMEOUT)
                try:
                    await asyncio.wait_for(reader.read(512), timeout=1.5)
                except (TimeoutError, OSError):
                    pass
            except (ConnectionResetError, BrokenPipeError, TimeoutError, OSError) as ex:
                _LOGGER.warning("发送指令失败 %s：%s", command, ex)
                return False
            finally:
                writer.close()
                try:
                    await asyncio.wait_for(writer.wait_closed(), timeout=2)
                except (TimeoutError, OSError):
                    pass

            _LOGGER.debug("已发送 %s -> %s:%s", command, self.host, self.port)
            return True

    async def async_read_state(self) -> dict[str, str | None]:
        """连上去读一帧状态；读不到就抛异常，让实体变 unavailable。"""
        async with self._lock:
            try:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(self.host, self.port), timeout=TIMEOUT
                )
            except (socket.gaierror, TimeoutError, ConnectionRefusedError, OSError) as ex:
                raise ConnectionError(f"{self.host}:{self.port} 不可达：{ex}") from ex

            try:
                loop = asyncio.get_running_loop()
                deadline = loop.time() + READ_TIMEOUT
                buffer = b""
                while loop.time() < deadline:
                    try:
                        chunk = await asyncio.wait_for(reader.read(256), timeout=1.5)
                    except TimeoutError:
                        continue
                    except OSError:
                        break
                    if not chunk:
                        break
                    buffer += chunk
                    if b"}" in buffer:
                        break

                text = buffer.decode("utf-8", errors="ignore")
                state = parse_state(text)
                if not state:
                    raise ConnectionError(
                        f"{self.host}:{self.port} 没有返回状态帧（收到 {len(buffer)} 字节）"
                    )
                return state
            finally:
                writer.close()
                try:
                    await asyncio.wait_for(writer.wait_closed(), timeout=2)
                except (TimeoutError, OSError):
                    pass

    async def async_close(self) -> None:
        """无长连接，无需关闭。"""
        return None


async def async_connect_wecool(host: str, port: int) -> bool:
    """测试连通性。"""
    try:
        _reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port), timeout=TIMEOUT
        )
    except (socket.gaierror, TimeoutError, ConnectionRefusedError, OSError):
        return False

    writer.close()
    try:
        await asyncio.wait_for(writer.wait_closed(), timeout=2)
    except (TimeoutError, OSError):
        pass
    return True
