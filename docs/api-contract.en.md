# snailpower-api · Interface Contract (v1 draft)

> Status: **draft, not implemented.** This is the shared contract of `snailpower-api` and
> `snailpower-mcp`: semantics first, code second. The OpenAPI 3.1 document is derived from
> this contract when the repository is created, and validated in CI.
>
> Protocol reference: [protocol.en.md](protocol.en.md). **This layer is the only consumer of
> the TCP protocol**; upper layers never talk to the device directly.

---

## 0. Why a contract before an OpenAPI file

| Approach | Problem |
|---|---|
| OpenAPI first | Only 7 endpoints; most YAML is description, not design; SSE is poorly modelled; nothing validates it before implementation |
| Code first | State model and error codes get defined ad hoc, and MCP/HA each invent their own |
| **Contract first (this doc)** | Locks down the three things that always diverge: state model, error model, versioning rules |

**Rule**: the contract is the source of truth; OpenAPI is a generated artifact. Never hand-maintain both.

---

## 1. Principles

1. **Enumerated state** — raw device strings (`online_special`, …) are not exposed; they map to a fixed enum, with a `raw` field preserved.
2. **Key whitelist** — `/key` accepts only documented keycodes.
3. **Auth by default** — `Authorization: Bearer <token>` even on LAN; disabling auth must be explicit and logs a warning.
4. **Additive only** — within v1 only optional fields/endpoints may be added; semantic changes require `/v2`.
5. **Observability** — every request logs `device_id`, command, latency, whether a state frame was read.

---

## 2. Resource model

```
device
 ├─ id            string   stable id (MAC or derived from host)
 ├─ name          string   user editable
 ├─ model         string   "MK-3" / "MU-1" / "unknown"
 ├─ ip            string
 └─ online        boolean  a state frame was read on the last poll
```

### 2.1 `state`

```json
{
  "device_id": "mu1-a1b2c3",
  "online": true,
  "mode": "ktv",
  "playing": "play",
  "track": "我和我的祖国(MTV)",
  "raw": { "workmode": "ktv", "playingstatus": "play", "track": "...", "volume": null, "playmode": null },
  "updated_at": "2026-12-04T16:40:00+08:00"
}
```

### 2.2 Enum mapping (must be pure functions, unit-tested)

| Device `workmode` | API `mode` |
|---|---|
| `ktv` / `music` / `movie` | same |
| `""` (common in movie mode) | keep last known `mode`; `unknown` if never seen |
| other (`online_special`, …) | `unknown`, raw value kept in `raw.workmode` |

| Device `playingstatus` | API `playing` |
|---|---|
| `play` / `pause` | same |
| `null` / missing | `stopped` |
| other | `unknown` |

### 2.3 `capabilities`

```json
{ "power": true, "mode": true, "transport": true, "volume_step": true,
  "volume_absolute": false, "position": false, "playlist": false, "raw_key": true }
```

Must report **false** honestly: the protocol has no volume value, no position and no playlist.

---

## 3. Endpoints (v1)

| Method | Path | Notes |
|---|---|---|
| GET | `/v1/devices` | list with `online` and `capabilities` |
| GET | `/v1/devices/{id}` | device detail |
| GET | `/v1/devices/{id}/state` | current state |
| POST | `/v1/devices/{id}/power` | `{"on": true}` |
| POST | `/v1/devices/{id}/mode` | `{"mode": "ktv"}` |
| POST | `/v1/devices/{id}/playback` | `{"action": "play"}` |
| POST | `/v1/devices/{id}/volume` | `{"action":"up"}` or `{"action":"set","value":0.3}` (400 when unsupported) |
| POST | `/v1/devices/{id}/key` | `{"key": "keycode_info"}` (whitelist) |
| GET | `/v1/devices/{id}/events` | SSE state stream |

Write endpoints return the latest state object: `{ "ok": true, "state": {…} }`.

Semantics: `/power`, `/mode`, `/playback` are idempotent; `/key` is not.

### SSE

```
event: state
data: {"device_id":"mu1-a1b2c3","mode":"ktv","playing":"play"}

event: offline
data: {"device_id":"mu1-a1b2c3"}
```

Immediate first frame on connect, `state` on change, `offline` after two consecutive read failures,
comment ping every 30 s.

---

## 4. Errors

```json
{ "ok": false, "error": { "code": "device_offline", "message": "device did not return a state frame" } }
```

| HTTP | code |
|---|---|
| 400 | `invalid_mode` / `invalid_key` / `unsupported_capability` |
| 401 | `unauthorized` |
| 404 | `device_not_found` |
| 409 | `device_busy` |
| 503 | `device_offline` |
| 504 | `device_timeout` |

`device_offline` (device absent) and `device_timeout` (device present, silent) must stay distinct —
they lead to completely different troubleshooting.

---

## 5. Auth and limits

- Bearer tokens, generated in config, multiple tokens allowed (one per client)
- `auth: false` is possible but logs a startup warning
- Per-device serialisation, queue depth 8, overflow → `device_busy`
- Poll every 8 s per device (same as the HA integration)

---

## 6. Open questions (must be settled before the repo is created)

1. Device discovery: static IP only, or mDNS later?
2. Device id: MAC or `host:port`? Does the device expose a MAC?
3. Token distribution: single shared token, or per-client / read-only tokens?
4. Should the HA integration switch to the API, or keep direct TCP as default with an optional API mode?
5. Is SSE enough, or is bidirectional WebSocket needed?

---

## 7. Acceptance (M1)

```text
□ 7 endpoints implemented exactly as specified
□ mode/playing mapping unit-tested (empty string, unknown values)
□ all error codes reachable; offline vs timeout distinguishable
□ auth-disabled mode logs a warning
□ SSE: immediate frame, change push, 30 s heartbeat
□ OpenAPI 3.1 generated from this contract; CI runs spectral lint + contract tests
□ all endpoints verified against a real unit (including offline/timeout)
```
