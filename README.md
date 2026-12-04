# MK-3MU-1 · Home Assistant 集成

蜗牛音响 **MK-3 / MU-1** 家庭影院主机的 Home Assistant 自定义集成（TCP/IP 控制，端口 33080）。

[![hassfest](https://github.com/vesen68/ha-mk3mu1/actions/workflows/hassfest.yml/badge.svg)](https://github.com/vesen68/ha-mk3mu1/actions/workflows/hassfest.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)

- 支持版本：Home Assistant **2025.9+**
- 当前版本：**2.1.1**
- 控制协议：TCP `33080`，`CMD,keycode_xxx,END`，设备主动推送状态帧

---

## 安装

### 方式 A：HACS 自定义仓库（推荐，可一键升级）

1. HACS → 右上角三个点 → **自定义存储库**
2. 填入本仓库地址，类别选 **Integration**
3. 搜索「MK-3MU-1」→ 下载
4. 重启 Home Assistant

### 方式 B：手动安装

把 `custom_components/wecool` 整个文件夹放到：

```
/config/custom_components/wecool
```

重启 Home Assistant。

> **注意目录名**：本集成 domain 是 `wecool`，文件夹必须叫 `wecool`。
> 如果你之前装过厂家的 `MK-3MU-1` 目录版本，**先把旧目录删掉再装**，否则会重复加载。

### 添加设备

设置 → 设备与服务 → 添加集成 → 搜 `MK-3MU-1` → 填 IP、端口（33080）、名称。

---

## 实体

| 实体 | 说明 |
|---|---|
| `media_player.<设备名>` | 开关机、播放/暂停/停止、上下曲、音量±、静音、4 种模式 |
| `button.*`（30 个） | 遥控按键：方向、确认、返回、菜单、主页、翻页、快退快进、重唱、原伴唱、升降调、气氛、字幕、音轨、信息、演示、HDMI、蓝牙 |
| 服务 `wecool.send_key` | 发任意 keycode（仅管理员），覆盖协议剩余指令 |

状态属性：`设备模式`、`播放状态`、`media_title`（曲目）、`设备地址`。

---

## 已知限制（TCP/IP 协议决定）

| 限制 | 原因 |
|---|---|
| 没有音量数值 | 协议只有「音量±/静音」，无读数 |
| 没有播放进度 | 协议无进度帧 |
| 没有播放列表 | 只推送当前曲目 |
| 没有「上一曲」 | 协议只有「快退」，无上一曲键码 |
| 电影模式下 `切歌` 表现为快进 | 固件在不同模式下语义不同 |
| 待机时不响应模式键 | 集成已自动「先进场再切模式」 |

---

## 常见问题

**主机换了 IP？**
设备与服务 → MK-3MU-1 → **配置** → 直接改，不用删除重建。

**实体不可用？**
8 秒内读不到状态帧：检查主机是否开机、IP 是否变化、33080 是否可连通。

**升级后实体重复？**
确认 `/config/custom_components/` 下只有 `wecool` 一个目录。

---

## 安全

设备协议是**无认证的明文 TCP**，同网段任意设备都能控制它。
建议将影音主机划入独立 VLAN，只放行 Home Assistant 的 IP 访问 33080。

---

## 许可

MIT，见 [LICENSE](LICENSE)。

