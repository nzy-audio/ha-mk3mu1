# MK-3MU-1 · Home Assistant 集成 / Integration

蜗牛音响 **MK-3 / MU-1** 家庭影院主机的 Home Assistant 自定义集成（TCP/IP 控制，端口 33080）。

Home Assistant custom integration for **WeCool / SNAIL POWER MK-3 / MU-1** AV head units (TCP 33080).

[![hassfest](https://github.com/nzy-audio/ha-mk3mu1/actions/workflows/hassfest.yml/badge.svg)](https://github.com/nzy-audio/ha-mk3mu1/actions/workflows/hassfest.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)

| | |
|---|---|
| **仓库 / Repository** | https://github.com/nzy-audio/ha-mk3mu1 |
| **最新版本 / Version** | 2.1.6 |
| **HA 版本 / Requires** | 2025.9+ |
| **协议 / Protocol** | TCP `33080`，`CMD,keycode_xxx,END` |

> 安装时请填写完整仓库地址：
> `https://github.com/nzy-audio/ha-mk3mu1`
> When adding the custom repository in HACS, use the full URL above.

**社区与支持 / Community & Support**

| 渠道 / Channel | 地址 / Link |
|---|---|
| 中文社区 / Chinese community | https://www.nzy-audio.com/community/ |
| 国际官网 / International site | https://www.snailpower.net/ |
| English community | https://www.nzy-audio.com/en/community/ |
| 邮箱 / Email | gmo@snailpower.net |
| 问题反馈 / Issues | https://github.com/nzy-audio/ha-mk3mu1/issues |

[中文说明](#中文) · [English](#english)

---

> **协议文档 / Protocol reference:** [中文](docs/protocol.md) · [English](docs/protocol.en.md)
> 60 条指令、状态帧语义、实测怪癖与客户端实现建议

---

## 中文

### 支持的型号

| 型号 | 类型 | 协议 | 验证状态 |
|---|---|---|---|
| MK-3 | 4K 影音主机 | TCP 33080 | 已验证 |
| MU-1 | 8K 影音主机 | TCP 33080 | 已验证 |

> 其他型号未验证。同一台主机只能装一个集成：厂家的 `MK-3MU-1` 与本集成二选一。

### 安装

**方式 A：HACS 自定义仓库（推荐，可一键升级）**

1. HACS → 右上角三个点 → **自定义存储库**
2. 地址填 `https://github.com/nzy-audio/ha-mk3mu1`，类别选 **Integration**
3. 搜索 `MK-3MU-1` → 下载
4. 重启 Home Assistant（设置 → 系统 → 电源 → 重启 Home Assistant）

**方式 B：手动安装**

从 [Releases](https://github.com/nzy-audio/ha-mk3mu1/releases) 下载 `MK-3MU-1.zip`，
解压后把 `custom_components/wecool` 整个文件夹放到：

```
/config/custom_components/wecool
```

重启 Home Assistant。

> **目录名必须是 `wecool`**（等于集成 domain）。如果之前装过厂家的 `MK-3MU-1`
> 目录，先删掉再装，两个目录不能同时存在。

### 添加设备

设置 → 设备与服务 → 添加集成 → 搜 `MK-3MU-1` → 填 IP、端口（33080）、名称。

### 实体

| 实体 | 说明 |
|---|---|
| `media_player.<设备名>` | 开关机、播放/暂停/停止、上下曲、音量±、静音、4 种模式 |
| `button.*`（30 个） | 方向、确认、返回、菜单、主页、翻页、快退快进、重唱、原伴唱、升降调、气氛、字幕、音轨、信息、演示、HDMI、蓝牙 |
| 服务 `wecool.send_key` | 发任意 keycode（仅管理员） |

状态属性：`设备模式`、`播放状态`、`media_title`（曲目）、`设备地址`。

### 已知限制（协议决定）

| 限制 | 原因 |
|---|---|
| 没有音量数值 | 协议只有「音量±/静音」，无读数 |
| 没有播放进度 | 协议无进度帧 |
| 没有播放列表 | 只推送当前曲目 |
| 没有「上一曲」 | 协议只有「快退」 |
| 电影模式下 `切歌` 表现为快进 | 固件在不同模式下语义不同 |
| 待机不响应模式键 | 集成已自动「先进场再切模式」 |

### 常见问题

- **换 IP 了？** 设备与服务 → MK-3MU-1 → 配置 → 直接改，无需重建
- **实体不可用？** 8 秒内读不到状态帧，检查主机电源 / IP / 33080 连通性
- **升级后实体重复？** 确认 `custom_components` 下只有 `wecool` 一个目录
- **HACS 商店里搜不到？** 还在 HACS 默认仓库审核中；先用上面的「自定义存储库」方式，合并后可直接搜到
- **需要公网或云吗？** 不需要，局域网直连即可；不要把 33080 映射到公网
- **为什么没有音量数值 / 上一曲？** 协议只提供「音量±/静音」和「快退」，不是集成漏做
- **多区 / 多台主机？** 一台主机一个集成实例，多台分别添加

### 安全

设备协议是**无认证的明文 TCP**，同网段任意设备都能控制它。
建议将影音主机划入独立 VLAN，只放行 Home Assistant 的 IP 访问 33080。

### 社区与支持

- 中文社区：https://www.nzy-audio.com/community/
- 国际官网：https://www.snailpower.net/
- 技术支持邮箱：**gmo@snailpower.net**
- 问题反馈：https://github.com/nzy-audio/ha-mk3mu1/issues

### 许可

MIT，见 [LICENSE](LICENSE)。

---

## English

### Supported models

| Model | Type | Protocol | Verified |
|---|---|---|---|
| MK-3 | 4K AV head unit | TCP 33080 | Yes |
| MU-1 | 8K AV head unit | TCP 33080 | Yes |

> Other models are unverified. Only one integration can own a unit: the factory
> `MK-3MU-1` integration or this one, not both.

### Installation

**Option A — HACS custom repository (recommended, one-click updates)**

1. HACS → three-dot menu → **Custom repositories**
2. Repository: `https://github.com/nzy-audio/ha-mk3mu1`, Category: **Integration**
3. Search `MK-3MU-1` → Download
4. Restart Home Assistant

**Option B — manual**

Download `MK-3MU-1.zip` from [Releases](https://github.com/nzy-audio/ha-mk3mu1/releases)
and extract it so the integration lives at:

```
/config/custom_components/wecool
```

Restart Home Assistant.

> The folder **must** be named `wecool` (the integration domain). Remove any
> previous `MK-3MU-1` folder first — two copies cannot coexist.

### Add the device

Settings → Devices & Services → Add Integration → search `MK-3MU-1` → enter IP,
port (33080) and a name.

### Entities

| Entity | Description |
|---|---|
| `media_player.<name>` | Power, play/pause/stop, previous/next, volume ±, mute, 4 modes |
| `button.*` (30) | D-pad, OK, back, menu, home, page up/down, rewind/fast-forward, replay, voice, key ±, sound effects, subtitle, audio, info, demos, HDMI, Bluetooth |
| Service `wecool.send_key` | Send any keycode (admin only) |

Attributes: device mode, play status, current track, device address.

### Known limitations (protocol)

| Limitation | Reason |
|---|---|
| No volume level | Protocol only exposes volume ±/mute |
| No playback position | No progress frame |
| No playlist | Only the current track is pushed |
| No "previous track" | Protocol has rewind only |
| `Next` behaves as fast-forward in movie mode | Firmware semantics differ per mode |
| Mode keys ignored in standby | Integration sends "enter" first automatically |

### FAQ

- **Device changed IP?** Settings → Devices & Services → MK-3MU-1 → Configure → edit in place
- **Entity unavailable?** No status frame within 8 s — check power, IP, port 33080
- **Duplicate entities after upgrade?** Ensure only `wecool` exists under `custom_components`
- **Not in the HACS store yet?** The default-repository PR is still under review; use the custom-repository route above until it is merged
- **Does it need cloud or port forwarding?** No. It talks to the unit on your LAN; never expose 33080 to the internet
- **Why no volume level or previous track?** The protocol only exposes volume ±/mute and rewind; the integration cannot invent them
- **Multiple units or zones?** One integration entry per unit; add each unit separately

### Security

The device speaks **unauthenticated plaintext TCP** on port 33080; anyone on the
same subnet can control it. Put the unit on an isolated VLAN and allow only the
Home Assistant host to reach port 33080.

### Community & Support

- Chinese community: https://www.nzy-audio.com/community/
- International site: https://www.snailpower.net/
- English community: https://www.nzy-audio.com/en/community/
- Support email: **gmo@snailpower.net**
- Issues: https://github.com/nzy-audio/ha-mk3mu1/issues

### License

MIT — see [LICENSE](LICENSE).




