# snailpower-api · 接口契约（v1 草案）

> 状态：**草案，未实现**。这是 `snailpower-api` 与 `snailpower-mcp` 的共同契约，
> 先定语义，再定代码；OpenAPI 3.1 在仓库建立时由本契约派生并纳入 CI 校验。
>
> 协议基础：[protocol.md](protocol.md)。**本层是协议的唯一消费者**，上层不再直接读 TCP。

---

## 0. 为什么先写契约，而不是先写 OpenAPI

| 做法 | 问题 |
|---|---|
| 先写 OpenAPI YAML | 端点少（7 个），YAML 的体量主要在描述而非设计；SSE 在 OpenAPI 里表达很弱；没有实现时无法验证 |
| 先写代码 | 状态模型和错误码会在实现里被随手定义，MCP 和 HA 各写一套 |
| **先写契约（本文）** | 定住**状态模型 / 错误模型 / 版本规则**这三件最容易分裂的事；OpenAPI 随后由契约派生 |

**结论**：契约是规范来源，OpenAPI 是机器可读产物。两者不能同时手写，否则必然漂移。

---

## 1. 设计原则

1. **状态枚举化**：设备原始串（`online_special` 等）不外露，统一映射到固定枚举，另有 `raw` 字段保值。
2. **命令白名单**：`/key` 只接受协议表内 keycode；拒绝任意字符串。
3. **默认鉴权**：即使内网也要 `Authorization: Bearer <token>`；关闭鉴权必须显式配置并打启动日志。
4. **只做加法**：v1 内只允许新增可选字段/端点；删除或改义必须 `/v2`。
5. **可观测**：每个请求记录 `device_id`、命令、耗时、是否读到状态帧。

---

## 2. 资源模型

```
device
 ├─ id            string   稳定标识（建议 MAC 或 host 派生）
 ├─ name          string   用户可改
 ├─ model         string   "MK-3" / "MU-1" / "unknown"
 ├─ ip            string
 └─ online        boolean  最近一次轮询是否读到状态帧
```

### 2.1 状态对象 `state`

```json
{
  "device_id": "mu1-a1b2c3",
  "online": true,
  "mode": "ktv",                 // ktv | movie | music | home | standby | unknown
  "playing": "play",             // play | pause | stopped | unknown
  "track": "我和我的祖国(MTV)",   // null 表示无
  "raw": {                        // 原样透传，供排障与未来扩展
    "workmode": "ktv",
    "playingstatus": "play",
    "track": "我和我的祖国(MTV)",
    "volume": null,
    "playmode": null
  },
  "updated_at": "2026-12-04T16:40:00+08:00"
}
```

### 2.2 枚举映射规则（**必须实现为纯函数并有单测**）

| 设备 `workmode` | API `mode` |
|---|---|
| `ktv` | `ktv` |
| `music` | `music` |
| `movie` | `movie` |
| `""`（空串，常见于电影模式） | **保留上一次已知 mode**；若从未有过则 `unknown` |
| `online_special` / 其它未登记值 | `unknown`（原始值保留在 `raw.workmode`） |

| 设备 `playingstatus` | API `playing` |
|---|---|
| `play` | `play` |
| `pause` | `pause` |
| `null` / 无值 | `stopped` |
| 其它 | `unknown` |

> **为什么不直接透传**：设备固件会新增值（我们已经见到 `online_special`）。
> 上层（MCP/HA/语音）需要稳定语义，不能让每个客户端各自处理字符串。

### 2.3 能力声明 `capabilities`

```json
{ "power": true, "mode": true, "transport": true, "volume_step": true,
  "volume_absolute": false, "position": false, "playlist": false, "raw_key": true }
```

**必须如实返回 false**：协议没有音量数值、没有进度、没有歌单。
上层据此决定“这个设备能不能做绝对音量”，而不是猜。

---

## 3. 端点（v1）

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/v1/devices` | 设备列表（含 `online` 与 `capabilities`） |
| GET | `/v1/devices/{id}` | 单设备详情 |
| GET | `/v1/devices/{id}/state` | 当前状态（§2.1） |
| POST | `/v1/devices/{id}/power` | `{"on": true}` |
| POST | `/v1/devices/{id}/mode` | `{"mode": "ktv"}` |
| POST | `/v1/devices/{id}/playback` | `{"action": "play"}` |
| POST | `/v1/devices/{id}/volume` | `{"action": "up"}` 或 `{"action":"set","value":0.3}`（能力不支持时 400） |
| POST | `/v1/devices/{id}/key` | `{"key": "keycode_info"}`（白名单） |
| GET | `/v1/devices/{id}/events` | SSE 状态流 |

### 3.1 写操作的响应

统一返回**最新状态对象**（不是空 200），让客户端不必立刻再查一次：

```json
{ "ok": true, "state": { "...": "..." } }
```

### 3.2 幂等与重试

- `POST /power`、`/mode`、`/playback`：**幂等**。重复请求不报错。
- `POST /key`：**非幂等**（按一次算一次）。客户端重试需自行承担。
- 建议请求头 `Idempotency-Key`（可选，v1 不强制）。

### 3.3 SSE 事件

```
event: state
data: {"device_id":"mu1-a1b2c3","mode":"ktv","playing":"play", ...}

event: offline
data: {"device_id":"mu1-a1b2c3"}
```

- 建立连接后**立即推一帧当前状态**
- 状态变化推 `state`；连续两次读失败推 `offline`
- 心跳：每 30 秒注释行 `: ping`

---

## 4. 错误模型

统一结构：

```json
{ "ok": false, "error": { "code": "device_offline", "message": "device did not return a state frame" } }
```

| HTTP | code | 含义 |
|---|---|---|
| 400 | `invalid_mode` | mode 不在枚举内 |
| 400 | `invalid_key` | key 不在白名单 |
| 400 | `unsupported_capability` | 例如对 `volume_absolute=false` 的设备发 `set` |
| 401 | `unauthorized` | 缺失或错误 token |
| 404 | `device_not_found` | id 不存在 |
| 409 | `device_busy` | 同一设备并发超限 |
| 503 | `device_offline` | 连不上或读不到状态帧 |
| 504 | `device_timeout` | 连接/读帧超时 |

> `device_offline` 与 `device_timeout` 必须分开：前者是“设备不在”，
> 后者是“设备在但没回应”，排障路径完全不同。

---

## 5. 鉴权与限流

- `Authorization: Bearer <token>`，token 在配置文件里生成，支持多 token（便于按系统分配）
- 无 token 模式：配置项 `auth: false`，启动时打 WARN
- 并发：单设备串行化（队列深度 8），超限返回 `device_busy`
- 轮询：默认 8 秒/台（与 HA 驱动一致，避免把设备连接打满）

---

## 6. 与上层的关系

```
snailpower-mcp  ── 只调 /v1/*，把 state 映射成 MCP 工具返回值
ha-mk3mu1       ── v3 增加「API 模式」：内部仍可直连，但对外表现一致
```

MCP 工具 → API 端点对照：

| MCP 工具 | 调用 |
|---|---|
| `list_devices` | `GET /v1/devices` |
| `get_state` | `GET /v1/devices/{id}/state` |
| `set_mode` | `POST /v1/devices/{id}/mode` |
| `set_power` | `POST /v1/devices/{id}/power` |
| `playback` | `POST /v1/devices/{id}/playback` |
| `adjust_volume` | `POST /v1/devices/{id}/volume` |
| `send_key` | `POST /v1/devices/{id}/key` |

---

## 7. 待定的设计问题（建仓前必须定）

1. **设备发现**：手动配置 IP，还是先手动 + 后续 mDNS？设备是否广播？
2. **多设备 id**：用 MAC 还是 `host:port`？设备是否暴露 MAC？
3. **token 分发**：单 token 还是每客户端一个？是否需要只读 token？
4. **HA 驱动是否切换到 API**：直连作为默认（无额外单点），API 模式作为可选项？
5. **事件推送**：SSE 足够，还是需要 WebSocket（双向）？

---

## 8. 验收标准（M1）

```text
□ 契约中的 7 个端点全部实现，返回结构与示例一致
□ mode / playing 映射有单测，覆盖空串与未知值
□ 错误码齐全，device_offline 与 device_timeout 可区分触发
□ 无鉴权模式启动时打 WARN
□ SSE 连接建立即推一帧，变化时推送，30 秒心跳
□ OpenAPI 3.1 由本契约派生，CI 跑 spectral lint + 契约测试
□ 对一台真机跑通全部端点（含离线/超时场景）
```

---

## 9. 变更记录

| 日期 | 内容 |
|---|---|
| 2026-12-04 | 首版草案（未实现），确定状态模型、错误模型、版本规则 |
