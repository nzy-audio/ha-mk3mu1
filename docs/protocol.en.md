# SNAIL POWER MK-3 / MU-1 TCP/IP Control Protocol

> Applies to: SNAIL POWER MK-3 / MU-1 AV head units
> Transport: TCP, port **33080**, the device is the server
> Document version: 2026-12 · based on the vendor `TCPIP.docx` (0719) plus field verification
> Chinese version: [protocol.md](protocol.md)

---

## 1. Overview

The device exposes one TCP port. The client connects, sends a **single ASCII command line**,
and the device closes the connection after executing it. On connect the device also
**pushes one status frame** (a JSON-like string).

```
client ──connect 33080──▶ device
client ──CMD,keycode_ktv,END\r\n──▶ device
device ──{workmode="ktv",...}CMD,keycode_ktv,END──▶ client
device ──close──▶ client
```

**No authentication, no encryption, no session** — that is the protocol design.
Treat the device as a LAN-only appliance (see §8).

---

## 2. Connection and transport

| Item | Value |
|---|---|
| Port | 33080 (fixed) |
| Transport | plain TCP |
| Encoding | ASCII (commands) / UTF-8 (status frames; track names may be Chinese) |
| Terminator | `\r\n` (recommended; usually works without it, not guaranteed) |
| Connection lifetime | **one command per connection**; the device closes immediately |
| Status push | one frame is sent right after the connection is established (§3) |

> **One connection per command** is a field finding: with a long-lived connection the device
> stops responding after the first command ("silent success"). Always open a fresh connection.

---

## 3. Frame formats

### 3.1 Command frame (client → device)

```
CMD,<keycode>,END\r\n
```

- Three parts: `CMD` / `<keycode>` / `END`, comma separated, uppercase
- Only keycodes from §5 are accepted; **unknown keycodes are silently ignored**

### 3.2 Status frame (device → client)

```
{workmode="ktv", volume="null", track="null", playingstatus="null", playmode="null"}
```

- JSON-like but **not valid JSON**: keys are unquoted, values are quoted
- Fixed order: `workmode, volume, track, playingstatus, playmode`
- Missing values are the string `"null"`; an empty string `""` also means "no value"

### 3.3 Echo

The device often echoes the command it just received next to the status frame:

```
CMD,keycode_on,END{workmode="", volume="null", ...}
```

> Do not assume the frame starts with `{`; locate `{...}` in the buffer before parsing.

---

## 4. State fields

| Field | Observed values | Reliability | Notes |
|---|---|---|---|
| `workmode` | `ktv` / `music` / `movie` / `online_special` / `""` | medium | **often empty in movie mode**; empty does not mean "off" |
| `playingstatus` | `play` / `pause` / `"null"` | low | `null` when idle |
| `track` | current track, e.g. `我和我的祖国(MTV)` / `"null"` | medium | only while playing |
| `volume` | always `"null"` | none | protocol exposes **no volume value** |
| `playmode` | always `"null"` | none | no useful value observed |

**Consequence**: a client can reliably answer "roughly which mode, is it playing, what track";
it **cannot** answer "what volume, is it powered on, playback position, playlist".

---

## 5. Full command list (60)

| Function | keycode | Description |
|---|---|---|
| Return | `keycode_back` | 返回 |
| Up | `keycode_dpad_up` | 方向上 |
| Down | `keycode_dpad_down` | 方向下 |
| Left | `keycode_dpad_left` | 方向左 |
| Right | `keycode_dpad_right` | 方向右 |
| PageUp | `keycode_page_up` | 向上翻页 |
| PageDown | `keycode_page_down` | 向下翻页 |
| VolumeUp | `keycode_volume_up` | 音量+ |
| VolumeDown | `keycode_volume_down` | 音量- |
| Mute | `keycode_volume_mute` | 静音 |
| Ok | `keycode_dpad_center` | 确认 |
| Menu | `keycode_menu` | 菜单 |
| Home | `keycode_home` | 主页 |
| Next | `keycode_next` | 切歌 |
| Replay | `keycode_replay` | 重唱 |
| Voice | `keycode_voice` | 原/伴唱 |
| ToneUp | `keycode_tone_up` | 升调 |
| Tone0 | `keycode_tone_origin` | 原调 |
| ToneDown | `keycode_tone_down` | 降调 |
| 气氛1 | `keycode_air_1` | 喝彩 |
| 气氛2 | `keycode_air_2` | 献花 |
| 气氛3 | `keycode_air_3` | 倒彩 |
| 气氛4 | `keycode_air_4` | 口哨 |
| Info | `keycode_info` | 信息 |
| Play | `keycode_media_play` | 播放 |
| Pause | `keycode_media_pause` | 暂停 |
| Stop | `keycode_media_stop` | 停止 |
| Prev | `keycode_skip_rev` | 快退 |
| Fwd | `keycode_skip_fwd` | 快进 |
| 0 | `keycode_number_0` | 数字0 |
| 1 | `keycode_number_1` | 数字1 |
| 2 | `keycode_number_2` | 数字2 |
| 3 | `keycode_number_3` | 数字3 |
| 4 | `keycode_number_4` | 数字4 |
| 5 | `keycode_number_5` | 数字5 |
| 6 | `keycode_number_6` | 数字6 |
| 7 | `keycode_number_7` | 数字7 |
| 8 | `keycode_number_8` | 数字8 |
| 9 | `keycode_number_9` | 数字9 |
| . | `keycode_dot` | 符号点 |
| A | `keycode_program_a` | 字母A |
| B | `keycode_program_b` | 字母B |
| C | `keycode_program_c` | 字母C |
| D | `keycode_program_d` | 字母D |
| Subtitle | `keycode_subtitle` | 字幕 |
| Audio | `keycode_audio` | 音轨 |
| Reboot | `keycode_reboot` | 重启 |
| PowerOn | `keycode_on` | 进场模式 |
| PowerOff | `keycode_off` | 离场模式 |
| KTV | `keycode_ktv` | K歌模式 |
| Online | `keycode_online` | 电影模式 |
| Movie | `keycode_movie` | 进入本地电影 |
| Android | `keycode_launcher` | 进入安卓主页 |
| Music | `keycode_music` | 音乐模式 |
| MovieDemo | `keycode_moviedemo` | 本地演示模式 |
| MusicDemo | `keycode_musicdemo` | 音乐演示模式 |
| KTVDemo | `keycode_ktvdemo` | K歌演示模式 |
| AMP:HDMI2 | `keycode_hdmi2` | 功放切换到HDMI2 |
| AMP:HDMI3 | `keycode_hdmi3` | 功放切换到HDMI3 |
| AMP:BT | `keycode_bt` | 功放切换到蓝牙 |

---

## 6. Field-verified quirks (more important than the vendor table)

| # | Behaviour | What to do |
|---|---|---|
| 1 | Second command on the same connection is ignored | open a **new connection per command** |
| 2 | Mode keys do nothing in standby | send `keycode_on` first, then the mode |
| 3 | `workmode` is often empty in movie mode | keep the last known mode; don't overwrite with empty |
| 4 | Status frame is preceded by command echoes | regex-locate `\{...\}` in the buffer |
| 5 | No ACK; a successful write ≠ executed | read the status frame back; retry once on failure |
| 6 | Unknown keycodes are silently ignored | validate against a whitelist client-side |
| 7 | No "previous track" | the protocol only has `keycode_skip_rev` (rewind) |
| 8 | `keycode_next` behaves as fast-forward in movie mode | firmware behaviour, mode dependent |
| 9 | No volume value / position / playlist | don't promise these upstream |
| 10 | The device may accept only a few concurrent connections | poll at ≥ 8 s per device |

---

## 7. Implementation notes

```python
def send(host, keycode, timeout=6):
    with socket.create_connection((host, 33080), timeout=timeout) as s:
        s.sendall(("CMD,%s,END\r\n" % keycode).encode("ascii"))
        buf = b""
        s.settimeout(1.5)
        try:
            while b"}" not in buf:
                chunk = s.recv(256)
                if not chunk:
                    break
                buf += chunk
        except socket.timeout:
            pass
    return parse_state(buf.decode("utf-8", "ignore"))

def parse_state(text):
    m = re.search(r"\{([^{}]*)\}", text)
    if not m:
        return {}
    return {k: (None if v.lower() in ("null", "") else v)
            for k, v in re.findall(r'(\w+)="([^"]*)"', m.group(1))}
```

Key points:

- Parsing must be **tolerant**: missing fields, reordering and echoes must not raise
- Run state polling in its own task/thread and **serialise** it with commands per device
- Failures must be **observable**: log host, keycode, latency, whether a frame was read

---

## 8. Security

The protocol has **no authentication**: anything on the same subnet can power the unit on/off,
switch modes and reboot it.

Recommendations:

1. Put the AV unit on an isolated VLAN and allow only the control host to reach 33080
2. Any gateway (`snailpower-api`) must add Bearer tokens; never expose the raw protocol wider
3. Log who sent which command and when

---

## 9. Provenance

| Item | Notes |
|---|---|
| Vendor document | `TCPIP.docx` (0719, 60 commands) |
| This document | extends the vendor table with observed behaviour, state semantics and client guidance |
| Maintenance | updated with firmware; new keycodes via PR |

> This document is the shared foundation of `snailpower-api` and `snailpower-mcp`:
> **the protocol is described once, here**; upper layers consume the state model only.
