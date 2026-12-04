# 浏览器接通与复测

按故障发生的顺序检查。搜索能返回网页摘要、系统能打开浏览器、标签能读 DOM、控件能响应，是四种不同的观测。用户指定后台时，所有动作都留在当前任务拥有的后台标签中。

1. **连接宿主。** Codex 桌面可用 `@Browser` 关联内置浏览器或目标标签。查看本聊天实际暴露的浏览器及标签接口。若某个入口报告 `Browser is not available: iab` 或 `Trusted RPC service is not configured: browser`，重新关联当前聊天的浏览器；当前版本如另提供官方 Browser 插件，可从该入口做相同测试。每次换入口都重新取得标签句柄。[Codex 内置浏览器](https://learn.chatgpt.com/docs/browser?surface=app)
2. **创建并回读。** 在当前任务中新建一个临时标签，支持后台时设为后台。先打开 `about:blank`，读回标签身份与 DOM。然后在同一标签打开一个允许的、无需登录的简单测试页。可使用 Selenium 项目的 Web form，读出 `Default checkbox` 的初始状态，点一次，再读回状态变化。[Selenium 测试表单](https://www.selenium.dev/selenium/web/web-form.html)
3. **找出失败范围。** 创建前失败，查宿主工具是否启用、此聊天是否关联。空白标签可读、外部页超时，查目标站、证书与代理。测试页读写正常、单个招聘站白屏或要求验证，保留站点状态，改查雇主其他原始发布渠道。读回超时先按原任务和标签重新连接并检查状态，尤其是已点击提交的表单。
4. **完成原任务。** 将字段区分为已核、待平台核验或需要本人登录。用户在场且选择前台浏览器时，再进入指定浏览器核对搜索结果和完整 JD；有人工接管工具时，将登录或验证码页交给本人。关闭这次创建的测试标签，保留用户的登录标签和正在使用的页面。

**Claude Code。** 当前环境提供 Claude in Chrome 时，通过 `/chrome` 查看连接状态，若显示断开，选 `Reconnect extension`，确认扩展使用相同的账户与组织，再做上述页面回读与点击复测。该连接操作 Chrome 的标签。Claude 网页端则使用当前界面实际提供的搜索或连接器；需要已登录页面而无控制能力时，请用户提供 JD 文字或截图，仍可继续简历与面试工作。[Claude Code 与 Chrome](https://code.claude.com/docs/en/chrome)
