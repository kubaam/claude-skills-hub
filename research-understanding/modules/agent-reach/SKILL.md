---
name: agent-reach
description: "Use for read-only reading of social/video platforms (X, Reddit, YouTube transcripts, Bilibili, XHS, LinkedIn, Instagram, V2EX, GitHub) when built-in web tools fail. Also install/login/status of Agent Reach."
metadata:
  homepage: https://github.com/Panniantong/Agent-Reach
  version: "1.6.0"
---

# Agent Reach

YT factory use: see C:/Users/jakub/Desktop/chackere/!_AI/uzvicneplsnotere/.agents/skills/ideation/modules/research-sources.md

一个命令读所有平台：`agent-reach`。只读，JSON输出。

说"用 agent-reach skill"后全程有效。

## 选路

公开内容先用自带搜索（可`site:`）。够了直接答，不装、不登。缺内容或站内动作才用Reach。不确定参数跑`agent-reach channels`。渠道已加→直接用；未加→先试公开网页(`backend: public-web`)。平台名/链接不自动安装登录。摘要≠正文，分别说明。

```bash
agent-reach channels
agent-reach <渠道> <动作> [参数]
agent-reach read <链接>
```

## 错误

`ok: true` → `items` (title/url/author/text), `raw`原始数据。`ok: false` → 看`error.code`:

`NEED_SETUP` → `add <渠道>`, 要密钥请用户提供. `NEED_LOGIN` → 保留结果，`login <渠道>`开浏览器，用户登(不代登不要密码). `UPSTREAM_BROKEN` → 平台问题，告诉用户，不循环重试. `TIMEOUT` → `doctor --text`. `RATE_LIMITED` → 等`retry_after_seconds`, 不换后端. `PLATFORM_BLOCKED` → 停，请用户官方处理. `BUSY` → 等/用户说登好再试. `NOT_FOUND`/`BAD_INPUT` → 核对.

遇`PLATFORM_BLOCKED`/`RATE_LIMITED`/`NEED_LOGIN`/`BUSY`停本次，不换账号/后端/浏览器重试。

## 浏览器

专用浏览器(CloakBrowser或Chrome)，无头，闲10分钟关。并行：同平台≤2，全平台≤4，排队；同平台搜索间隔≥10秒。首次用站时OpenCLI自动复制登录。失效时`login <渠道>`。详见`references/sessions.md`。

## 注意

小红书read只文字(不看图视频). Boss搜索`salary_encoded=true`不猜数字，read拿详情薪资. 详见`references/capabilities.md`.

## 渠道

github(search/read), twitter(search/profile/tweets/thread, login), youtube(read/search/subtitle/transcribe), reddit(search/read/subreddit, opt), facebook/instagram(search/profile/posts, login, exp), bilibili(search/read/hot/subtitle, login), xiaohongshu(search/read/comments, login, opt), linkedin/boss(jobs/search/read, login, opt), v2ex(hot/node/read/user), xueqiu(quote/search/hot, login, opt), xiaoyuzhou(transcribe, opt), web(search/read).

Default默认安装. Login认证入口非公开前提.

## 管理

加:`add <渠道>`. 删:`remove`. 登/退:`login`/`logout <渠道>`. 状态:`doctor --text`, 测`check <渠道> --text`. 更新:`update`. 卸:`uninstall --dry-run`确认后`uninstall`. Link:`skill link <dir>`. 详见`references/maintenance.md`.

Setup后展示`result.installation_report.markdown`原样. 新版`meta.update`→告诉版本+要点(1-3个)，问更新同意后才跑.

## 红线

只读. 不发帖评论赞私信. 不代登不要密码Cookie. 普通查询不改依赖不自动更新.
