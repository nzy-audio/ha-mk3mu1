# 蜗牛 MK-3 / MU-1 TCP/IP 控制协议

> 适用机型：蜗牛动力音响（SNAIL POWER）MK-3 / MU-1 系列影音主机
> 传输：TCP，端口 **33080**，设备为服务端
> 文档版本：2026-12 · 基于厂家 `TCPIP.docx`（0719 版）与实机验证补充
> 英文版：[protocol.en.md](protocol.en.md)

---

## 1. 概览

设备开放一个 TCP 端口，客户端连上后发送**一行 ASCII 命令**，设备执行完即断开。
同时在连接建立时，设备会**主动推送一帧状态**（JSON 风格字符串）。

```
客户端 ──connect 33080──▶ 设备
客户端 ──CMD,keycode_ktv,END\r\n──▶ 设备
设备   ──{workmode="ktv",...}CMD,keycode_ktv,END──▶ 客户端
设备   ──close──▶ 客户端
```

**没有认证、没有加密、没有会话**——这是协议本身的设计，部署时请按“内网设备”对待（见 §8）。

---

## 2. 连接与传输

| 项 | 值 |
|---|---|
| 端口 | 33080（固定） |
| 传输 | 明文 TCP |
| 编码 | ASCII（命令）/ UTF-8（状态帧，曲目名可能是中文） |
| 命令结束符 | `\r\n`（建议带上；实测不带也能执行，但不保证） |
| 连接生命周期 | **一条连接只发一条命令**，设备处理完立即断开 |
| 状态推送 | 连接建立后设备会主动发一帧（见 §3） |

> **一次一连接**是实测结论：沿用长连接时，第二条命令之后设备不再响应（“静默成功”）。
> 正确做法是每条命令都新建连接。

---

## 3. 帧格式

### 3.1 命令帧（客户端 → 设备）

```
CMD,<keycode>,END\r\n
```

例：

```
CMD,keycode_media_play,END
```

- 固定三段：`CMD` / `<keycode>` / `END`，逗号分隔，大写
- `keycode` 只接受 §5 表中的值；**未知 keycode 被静默忽略**（不报错、不响应）

### 3.2 状态帧（设备 → 客户端）

```
{workmode="ktv", volume="null", track="null", playingstatus="null", playmode="null"}
```

- 类 JSON，但**不是合法 JSON**：值用双引号包裹，键不加引号
- 顺序固定为 `workmode, volume, track, playingstatus, playmode`
- 无值时为字符串 `"null"`；空字符串 `""` 也表示无值

### 3.3 回显

同一连接内，设备常把**刚收到的命令**回显在状态帧前后，例如：

```
CMD,keycode_on,END{workmode="", volume="null", ...}
```

> 解析时不要假设“帧一定从 `{` 开始”，应当**在缓冲区里定位 `{...}` 再解析**。

---

## 4. 状态字段

| 字段 | 实测取值 | 可靠性 | 说明 |
|---|---|---|---|
| `workmode` | `ktv` / `music` / `movie` / `online_special` / `""` | 中 | **电影模式下常为空串**；空值不代表关机 |
| `playingstatus` | `play` / `pause` / `"null"` | 低 | 空闲时为 `null` |
| `track` | 曲目名，如 `我和我的祖国(MTV)` / `"null"` | 中 | 仅播放时有值 |
| `volume` | 恒为 `"null"` | 无 | 协议**不提供音量数值** |
| `playmode` | 恒为 `"null"` | 无 | 未观察到有效值 |

**推论**：客户端只能可靠回答“大致在什么模式、是否在播放、当前曲目”，
**无法**回答“音量多少、是否开机、播放进度、播放列表”。

---

## 5. 命令全表（60 条）

| 功能键 | keycode | 说明 |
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

## 6. 实测怪癖（比厂家文档更重要）

| # | 现象 | 应对 |
|---|---|---|
| 1 | 一条连接发第二条命令无响应 | **每条命令开新连接** |
| 2 | 待机状态下模式键无效 | 先发 `keycode_on`（进场），再发模式 |
| 3 | 电影模式 `workmode` 常为空串 | 保留上一次已知模式，空值不覆盖 |
| 4 | 状态帧前会混入回显命令 | 在缓冲区里正则定位 `\{...\}` 再解析 |
| 5 | 无 ACK，写成功≠执行成功 | 读回状态帧确认；失败重试一次 |
| 6 | 未知 keycode 静默忽略 | 客户端自己做白名单校验 |
| 7 | 无“上一曲” | 协议只有 `keycode_skip_rev`（快退） |
| 8 | `keycode_next` 在电影模式下表现为快进 | 模式相关，固件行为 |
| 9 | 无音量数值 / 进度 / 列表 | 上层不要承诺这些能力 |
| 10 | 设备可能同时只接受少量连接 | 轮询间隔建议 ≥ 8 秒/台 |

---

## 7. 客户端实现建议

```python
def send(host, keycode, timeout=6):
    # 1) 新建连接
    with socket.create_connection((host, 33080), timeout=timeout) as s:
        # 2) 发命令
        s.sendall(("CMD,%s,END\r\n" % keycode).encode("ascii"))
        # 3) 读一帧（可选，用于确认）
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
    # 4) 解析
    return parse_state(buf.decode("utf-8", "ignore"))

def parse_state(text):
    m = re.search(r"\{([^{}]*)\}", text)
    if not m:
        return {}
    return {k: (None if v.lower() in ("null", "") else v)
            for k, v in re.findall(r'(\w+)="([^"]*)"', m.group(1))}
```

要点：

- 解析要**容错**：缺字段、乱序、混入回显都不能抛异常
- 状态轮询建议独立线程/任务，与命令发送**互斥**（同一设备串行化）
- 失败要**可观测**：记录 host、keycode、耗时、是否读到帧

---

## 8. 安全

协议**没有认证**：同一网段内任意设备连上 33080 就能开关机、切模式、重启。

部署建议：

1. 影音主机划入独立 VLAN，只放行控制端 IP 访问 33080
2. 对外网关（`snailpower-api`）必须加 Bearer Token，不能把裸协议暴露到更大范围
3. 日志记录“谁在何时发了什么命令”，便于追溯

---

## 9. 版本与来源

| 项 | 说明 |
|---|---|
| 厂家文档 | `TCPIP.docx`（0719 版，60 条指令） |
| 本文档 | 在厂家表格基础上，补充实测行为、状态语义与客户端建议 |
| 维护 | 随固件升级更新；新发现的 keycode 走 PR |

> 本文档是 `snailpower-api` 与 `snailpower-mcp` 的共同地基：
> **协议只在这一层描述一次**，上层只消费状态模型，不重复实现。
