# Tailscale 与 Clash Verge TUN 冲突排查（已定位并解决）

最后核验：2026-11-12 10:15
状态：**根因已确证，本机已恢复（Clash 关闭状态，9ms 直连）**
用途：交接给其他机器排查同类问题时参考

---

## 零、结论先行

**Clash Verge 的 TUN 模式是唯一干扰源。** 有 Clash TUN 时，tailscaled 到 DERP 的 IPv6 连接会被 TUN 接管，导致数据发不出去；关掉 Clash 后 9ms 直连恢复。

`exclude-process: tailscaled.exe` 只对 IPv4 生效，**对 IPv6 不生效**——这是本次故障的全部原因。

---

## 一、决定性对照实验（2026-11-12）

唯一变量：Clash Verge 是否运行。

| 项 | 10:04（Clash TUN 开） | 10:12（Clash 关） |
|---|---|---|
| `tailscale ping 100.117.48.128` | `no reply` × 3 | **`pong in 9ms`** |
| peer 状态 | `relay "hkg"`，`CurAddr` 空 | `active; direct 220.202.202.21:14796` |
| tx / rx | 800 / 1184 | 40880 / 26892 |
| DERP 连接 | `[fdfe:dcba:9876::1]:61781 → [2403:2500:8000:1::ef6]:443` | `192.168.0.186:64370 → 103.6.84.152:443` |
| DERP 走哪 | **IPv6，经 Meta TUN** | **IPv4，走物理网卡** |
| `::/0` 路由 | `fdfe:dcba:9876::2`（Meta） | 无 |
| Meta 网卡 | Up | 不存在 |

### 关键证据链

```
1. tailscale status            → relay "hkg"
2. netstat -ano                → [fdfe:dcba:9876::1]:61781 → [2403:2500:8000:1::ef6]:443 ESTABLISHED
3. tailscale debug derp-map    → 2403:2500:8000:1::ef6 = hkg 的 derp20b 节点 IPv6
4. ipconfig                    → 只有 fdfe:dcba:9876::1（Meta ULA），无任何公网 IPv6
5. Get-NetRoute ::/0           → fdfe:dcba:9876::2（Meta TUN）
```

串起来：tailscaled 连 hkg DERP 走 IPv6 → 源地址是 TUN 的 ULA → 整条连接在 Clash 内部 → 没有真实 IPv6 出口 → TCP 握手被 Clash 本地接住（假 ESTABLISHED）→ 数据全部丢弃。

### 为什么只有 DESKTOP-SPUM3LS 不通

| 节点 | 分配的 DERP | 连接方式 | 结果 |
|---|---|---|---|
| cpa-vps | sfo | IPv4 物理网卡 | 通（198ms 直连） |
| VM-0-14-ubuntu | sfo | IPv4 物理网卡 | 通（DERP 319ms） |
| **DESKTOP-SPUM3LS** | **hkg** | **IPv6 经 TUN** | **不通** |

hkg 是唯一被系统选中走 IPv6 的 DERP 节点，所以只有连它的那条链路挂了。

### 恢复时间（重要）

关掉 Clash 后**不会立刻恢复**。tailscaled 会攥着被 TUN 污染过的连接状态，需要 **5–10 分钟**才重新打洞、重新选 DERP。

在恢复期内测试会看到仍然超时，容易误判为"方案无效"。**关掉后至少等 5 分钟再测。**

---

## 二、环境

| 项 | 值 |
|---|---|
| 本机主机名 | DESKTOP-S198BKV（Tailscale 名 `desktop-s198bkv`） |
| 本机 Tailscale IP | 100.102.6.42 |
| 本机内网 | 192.168.0.186 / 网关 192.168.0.1 |
| 本机公网 | 湖南电信，218.76.30.131（动态）；**无公网 IPv6** |
| Tailscale 版本 | 1.104.6 |
| Clash Verge Rev | 2.5.10 |
| mihomo 内核 | v1.19.33 |
| TUN 网卡 | `Meta`，ifIndex 29，网关 `fdfe:dcba:9876::2` |
| Clash 配置目录 | `C:\Users\<user>\AppData\Roaming\io.github.clash-verge-rev.clash-verge-rev\` |

### Tailnet 节点

| Tailscale IP | 主机名 | OS | 备注 |
|---|---|---|---|
| 100.102.6.42 | desktop-s198bkv | Windows | 本机 |
| 100.124.203.125 | cpa-vps | Linux | 公网 `192.220.105.228`，可直连 |
| 100.117.48.128 | DESKTOP-SPUM3LS | Windows | 公网 `220.202.202.21`，可直连 |
| 100.118.34.98 | VM-0-14-ubuntu | Linux | 显示名 vps-mytent |

---

## 三、三个踩过的坑

### 坑 1：fake-ip DNS 死锁（已修复）

Clash 的 fake-ip DNS 把 `controlplane.tailscale.com` 解析成 `198.18.0.74`，而 `tun.exclude-process` 又把 tailscaled 踢出 TUN。fake-ip 网段只有经 TUN 才可达，于是 SYN 永远卡住：

```
192.168.0.186:59354 -> 198.18.0.74:443   SYN_SENT   ← 死锁
```

症状：`Peers = 0`，`tailscale ping` 报 `no matching peer`，Health 显示 `You are logged out`。

**修复**：全局 `Script.js` 里给 `dns.fake-ip-filter` 追加 tailscale 域名（已生效，9→12 条）。

### 坑 2：TUN 吞掉 DERP 回包（已缓解）

曾出现 `tx 2028 rx 0`、`tx 3588 rx 0`。发得出去、收不回来。

**缓解**：`exclude-process` + `route-exclude-address` + DIRECT 规则三层，但**这三层都只覆盖 IPv4**。

### 坑 3：IPv6 路由被 TUN 接管（真正的元凶）

本机没有任何公网 IPv6，但 TUN 建了 `::/0 → fdfe:dcba:9876::2`。`exclude-process` 对 IPv6 无效，tailscaled 的 IPv6 DERP 连接仍被 TUN 接管 → 假 ESTABLISHED → 数据全丢。

**这是 "Clash 开着就不通" 的唯一原因。**

---

## 四、修复方案

### 方案 A：不用 TUN（当前采用，已验证有效）

Clash Verge 里关闭 TUN 模式，改用系统代理（`enable_system_proxy: true`）。

Tailscale 是底层网络驱动，不读系统代理设置，两者物理隔离，永久不冲突。

代价：不读系统代理的程序（部分游戏、客户端）不走代理。

### 方案 B：保留 TUN，堵住 IPv6（未实测）

二选一：

1. `profiles/Merge.yaml` 的 `tun.route-exclude-address` 加 `"::/0"`：
   ```yaml
   tun:
     route-exclude-address:
       - 100.64.0.0/10
       - 10.0.0.0/8
       - 172.16.0.0/12
       - 192.168.0.0/16
       - 169.254.0.0/16
       - 127.0.0.0/8
       - 224.0.0.0/4
       - 255.255.255.255/32
       - "::/0"          # 新增：IPv6 完全绕过 TUN
   ```
2. 或在 Clash Verge GUI 里关掉「IPv6」开关。

效果：IPv6 不进 TUN → 系统立刻返回 ENETUNREACH → tailscaled 秒回落 IPv4 → 用 `103.6.84.152`（hkg 的 IPv4）连 DERP。

改完必须重启内核，并等 5 分钟再测。

---

## 五、本机当前配置

### 5.1 `verge.yaml` 开关

```yaml
enable_tun_mode: true           # 当前实测时 Clash 已整体退出
enable_auto_launch: false
enable_system_proxy: false
enable_dns_settings: false      # dns_config.yaml 不生效，DNS 全由 Script.js 处理
```

`clash-verge-service` 服务 StartType = Automatic，**开机即启，不需要用户打开 GUI**。这是"我没开 Clash 但它在跑"的原因。

### 5.2 `profiles/Merge.yaml`（全局扩展，对所有订阅生效）

```yaml
profile:
  store-selected: true

find-process-mode: always

ipv6: false          # 注意：被 GUI 的 IPv6 开关覆盖，运行时实际是 true

tun:
  enable: true
  stack: mixed
  mtu: 1500
  auto-route: true
  strict-route: false
  auto-detect-interface: true
  dns-hijack:
    - any:53
  exclude-process:
    - tailscaled.exe
    - "Tailscale\\tailscaled.exe"
  route-exclude-address:
    - 100.64.0.0/10
    - 10.0.0.0/8
    - 172.16.0.0/12
    - 192.168.0.0/16
    - 169.254.0.0/16
    - 127.0.0.0/8
    - 224.0.0.0/4
    - 255.255.255.255/32

prepend-rules:
  - DOMAIN-SUFFIX,tailscale.com,DIRECT
  - DOMAIN-SUFFIX,tailscale.io,DIRECT
  - DOMAIN-SUFFIX,ts.net,DIRECT
  - DOMAIN,controlplane.tailscale.com,DIRECT
  - DOMAIN,login.tailscale.com,DIRECT
  - IP-CIDR,100.64.0.0/10,DIRECT,no-resolve
```

### 5.3 `profiles/Script.js` 关键片段

```js
function main(config) {
  if (config.tun) {
    config.tun.stack = "mixed";
    config.tun.mtu = config.tun.mtu || 1500;
  }

  const tsRules = [
    "PROCESS-NAME,tailscaled.exe,DIRECT",
    "PROCESS-NAME,tailscale.exe,DIRECT",
    "DOMAIN-SUFFIX,tailscale.com,DIRECT",
    "DOMAIN-SUFFIX,tailscale.io,DIRECT",
    "DOMAIN-SUFFIX,ts.net,DIRECT",
    "IP-CIDR,100.64.0.0/10,DIRECT,no-resolve"
  ];

  // 2026-11-12：tailscale 域名绕过 fake-ip（追加，不覆盖订阅原有条目）
  config.dns = config.dns || {};
  config.dns["fake-ip-filter"] = config.dns["fake-ip-filter"] || [];
  for (const d of ["+.tailscale.com", "+.tailscale.io", "+.ts.net"]) {
    if (!config.dns["fake-ip-filter"].includes(d)) {
      config.dns["fake-ip-filter"].push(d);
    }
  }
  // ... 后面还有美国节点分组、负载均衡组等逻辑
}
```

### 5.4 运行时实际生效值（`clash-verge.yaml`，已验证）

```
ipv6: True                                  ← GUI 开关覆盖了 Merge.yaml 的 false
tun.enable: True | stack: gvisor            ← GUI 又覆盖了 Script.js 的 mixed
tun.exclude-process: ['tailscaled.exe', 'Tailscale\\tailscaled.exe']
dns.fake-ip-filter: 12 条（订阅自带 9 条 + tailscale 3 条）
prepend-rules: 6 条 tailscale DIRECT 规则
```

**优先级：GUI 内置设置 > 全局 Script.js > 全局 Merge.yaml > 订阅 profile。**

---

## 六、Clash Verge Rev 配置机制（避免重复劳动）

| 文件 | uid | 作用范围 |
|---|---|---|
| `profiles/Merge.yaml` | `Merge` | **所有订阅**，YAML 深合并（数组是**替换**） |
| `profiles/Script.js` | `Script` | **所有订阅**，JS 处理（可 push **追加**数组） |
| `rXXXX.yaml` / `gXXXX.yaml` / `pXXXX.yaml` | 随机 uid | **只对绑定它的那一个订阅** |

- 规则类加在 `Merge.yaml` 的 `prepend-rules` 或 `Script.js` 的 tsRules → 全局一次生效。
- 数组类（如 `fake-ip-filter`）必须走 `Script.js` 用 push，走 Merge.yaml 会把订阅原有条目全部覆盖。
- 每个订阅在 `profiles.yaml` 的 `option:` 下有独立的 `merge/script/rules/proxies/groups` 五个片段，改那些只影响单个订阅。

---

## 七、排查命令速查

```bash
# Tailscale 状态
tailscale status
tailscale status --json
tailscale ping -c 3 --timeout 3s <IP>
tailscale netcheck
tailscale debug derp-map          # 查 DERP 节点的 IPv4/IPv6

# DERP 连接走 IPv4 还是 IPv6（关键）
powershell -c "$p=(Get-Process tailscaled).Id -join ','; netstat -ano | Select-String 'ESTABLISHED' | ForEach-Object { $l=$_.ToString(); foreach($id in $p.Split(',')){ if($l -match \"\s$id\$\"){ $l } } }"
# 出现 fdfe:dcba:9876::1 开头的源地址 = 进了 TUN

# IPv6 默认路由（指向 Meta 就是被 TUN 接管）
powershell -c "Get-NetRoute -DestinationPrefix '::/0' | ft ifIndex,NextHop,InterfaceAlias"

# DNS 是否被 fake-ip 劫持
nslookup controlplane.tailscale.com
# 正常返回 192.200.0.x；异常返回 198.18.x

# Clash 是否真的退出（GUI 关闭 ≠ 内核退出）
tasklist | findstr /i "mihomo verge clash"
```

---

## 八、给其他机器排查时的提醒

1. **`ping`（ICMP）不通不代表 Tailscale 不通**。Windows Defender 默认阻止入站 ICMP echo，这是出厂行为。`tailscale ping` 走 disco 协议，不经过 ICMP 规则。不要顺着防火墙方向查。
2. **"我关了 Clash 还是超时"** —— 先确认 `mihomo` 进程真的没了（`tasklist | findstr mihomo`），再等 5 分钟让 tailscaled 重建连接。
3. **GUI 里关窗口 ≠ 退出**。`clash-verge-service` 是 Automatic 服务，会自行拉起内核和 TUN。
4. 判断 TUN 是否在干扰，只看一条：`netstat` 里 tailscaled 有没有源地址为 `fdfe:dcba:9876::1` 的连接。有 = 被接管。
