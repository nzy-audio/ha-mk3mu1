# Changelog

本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## 2.1.6 — 2026-12-04

### 变更
- 设备离线时不再抛异常、不再记录 ERROR 日志，改为实体 `unavailable`
- 轮询失败降级为 debug 日志，避免主机断电时刷屏
## 2.1.5 — 2026-12-04

### 变更
- 品牌图标替换为 SNAIL POWER 官方 LOGO（`brand/icon.png` 256、`icon@2x.png` 512）
## 2.1.4 — 2026-12-04

### 变更
- 仓库迁移到组织账号 `nzy-audio`（原 `vesen68`，GitHub 自动 301 重定向）
- README / manifest 内的仓库地址同步更新
## 2.1.3 — 2026-12-04

### 修复
- manifest 键按字母序排列（hassfest 要求）
- 补齐 `CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)`
## 2.1.2 — 2026-12-04

### 文档
- README 增加中英文社区入口与支持邮箱（gmo@snailpower.net）
- manifest 补齐 `documentation`、`issue_tracker`、`codeowners`
## 2.1.1 — 2026-12-04

### 安全
- `wecool.send_key` 服务仅限管理员调用，非管理员抛 `ServiceValidationError`
- 移除 `button.mu1_zhong_qi`（一键重启）实体，避免误触

### 其他
- 清理诊断用 `shell_command` 服务

## 2.1.0 — 2026-12-04

### 新增
- 30 个遥控按键实体（方向、导航、翻页、重唱、KTV、气氛、影音、演示、功放）
- `wecool.send_key` 通用服务，覆盖协议全部 60 条指令
- 三页仪表盘：影音室 / 遥控器 / KTV

## 2.0.0 — 2026-12-04

### 新增
- 状态回读：解析设备状态帧，`source` / `state` / `media_title` 实时更新
- Options Flow：面板里直接改 IP/端口，无需删除重建
- 可用性：读不到状态帧时实体变 `unavailable`
- 乐观更新：指令发出后立即反馈，稍后以设备真实状态校正
- 模式键自动「先进场再切模式」，解决待机状态不响应问题

### 变更
- 改用 `DataUpdateCoordinator`，8 秒轮询
- 未知模式原样展示（兼容固件新增的 `online_special` 等）

## 1.0.0 — 2026-07

- 厂家原始版本：14 条基础指令，无状态回读，需删除重建才能换 IP





