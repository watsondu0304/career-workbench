# 模型重试与本地代理

看到「5.5 retry」、`Reconnecting… 5/5` 或流式响应中断，先记录客户端、所选模型、失败阶段和最后一个具体错误。型号与重试次数是两个独立字段。整条聊天连第一条回复都收不到时，从本机终端或应用设置执行下面的检查。只在解决当前故障需要时使用本节。

## 先定位哪一段需要修

| 观察 | 下一步 |
| --- | --- |
| 模型回复正常，只有打开某个招聘页失败 | 转到[浏览器复测](browser.md)。工具、站点与模型各有独立连接 |
| 本机代理显示已启动，客户端持续连接失败 | 在代理客户端界面读出**本人信任的 HTTP 或 mixed 监听端口**。在同一台机器上，用下方脚本检查这一个回环地址 |
| 收到 401、403 或 407 | 按响应来源分别处理服务登录、组织/模型权限、代理认证。需要用户登录时转交官方登录界面 |
| 收到 429 或服务端 5xx | 查看服务端错误详情。限频按服务给出的等待时间，配额或计费问题在账户侧处理；临时服务故障恢复后再做一次轻量复测 |
| 初始连接成功，随后在输出中途断开 | 检查宿主的流式连接诊断和当前代理对长连接的支持。先用同一客户端发一条短消息，再用原来容易中断的长度复测 |

从技能目录运行 `python scripts/network_preflight.py`，它只列出当前进程里有值的代理变量名。使用 `--port N` 时，将 `N` 换成本机代理界面显示的端口。默认探测 IPv4 回环，监听 IPv6 时加 `--host ::1`。返回 `reachable` 说明 TCP 可连接；`refused` 时核对地址、端口和代理进程；`permission_denied` 时检查当前执行环境的网络权限。在远程或托管沙箱里，回环指向该沙箱，应在故障发生的本机执行。脚本只需 Python 3，无 Python 时可直接用下述宿主自检。

## Codex 桌面与 CLI

在已安装的 CLI 中运行 `codex doctor --help`。若列有相应选项，执行 `codex doctor --network-only --summary`，查看所选服务的 HTTP、流式连接或 WebSocket 哪一步出错。记录诊断摘要，代理地址、凭据和原始日志留在本地。

如果 Windows 或 macOS 依赖系统代理，而且有效配置显示 Codex 尚未使用它，用 `codex features list` 确认该版提供 `respect_system_proxy`。下面的命令可以先在一个进程里验证这一项。

```console
codex --enable respect_system_proxy doctor --network-only --summary
```

只有这个对照改善连接、且用户要持久应用时，在用户可管理的 Codex 配置现有 `[features]` 表中合并 `respect_system_proxy = true`。保存旧值，按客户端提示重新加载，在原桌面聊天重试。若无改善，恢复旧键值或移除刚新增的键。已启用时直接看故障所在阶段。受管环境沿用管理员提供的路由和证书。原生客户端、沙箱内命令、浏览器工具的代理作用范围分别验证。[Codex 原生客户端系统代理](https://learn.chatgpt.com/docs/enterprise/managed-configuration)

## Claude Code 与 Claude 网页端

Claude Code 中用 `/doctor` 查看当前客户端状况。若本地 CLI 需要显式代理，在用户自己的交互终端执行 `python scripts/network_preflight.py --port N --launch-claude`。脚本先检查指定的本机监听，只为新启动的 Claude Code 设置 HTTP/HTTPS 代理，保留现有的 `NO_PROXY`。退出该子进程即结束本次设置。需要专用凭据或组织 CA 的代理沿用组织配置。[Claude Code 网络配置](https://code.claude.com/docs/en/network-config) · [Claude Code 故障排查](https://code.claude.com/docs/en/troubleshooting)

在 Claude 网页端或远程环境中，先用当前浏览器的原有网络和账户发一条短消息，再试当前任务需要的联网工具。若本机服务不能启动，用户仍可在已可用的宿主上继续使用现有材料。

**验收。** 用同一宿主、同一账户与所选模型收到完整回复，再复测原来失败的操作。一次只改一个条件；同样错误重复出现时保留最后错误及时间，先做可离线完成的部分。投递、邮件或文件写入如已发起，优先回读其结果。
