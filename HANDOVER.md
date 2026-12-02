# 2604 交底单（子代理）

pid=**2604**；工作目录 `E:\AI接单\Clawhunt-2\delivery\work\2604\`（本目录已有 PROBLEM.json 平台原始快照 / REQUIREMENT.md 需求原文 / AC.md 验收标准，**先全部读完再动手**）。

## 一、订单事实
- 仓库建议名：**clawhunt-2604-accelerator-alumni-referral-research**；建仓只走 repo-queue（见下），推完要匿名可读。
- 交付正文：`delivery\work\2604\solution_text.md`，50–10000 字符，三段结构（一、交付内容与仓库地址；二、逐条验收标准的做法与验证；三、复现命令、依赖边界与已知缺口）；仓库 URL 必须进正文 + `assets[]`(kind=github_repo)。

## 二、本单落法要点
- 研究备忘录 3000–5000 字（脚本可数），按「对象、做法、可借鉴点、不适用点、公开来源链接」五段；**YC 与 Techstars 各自独立成节**，6 个研究问题逐个回答或标「未公开」。
- 引荐请求流程 ≥6 步，每步一行写 `步骤号/动作/发起方/确认方`（提出引荐→资源方初筛→被引荐方确认→双向确认→撮合会→对接→反馈回流）。
- 可借鉴点 ≥5 条，每条写「对方做法 → 映射到哪个模块（资源对接与商机流转 / 知识库与 SOP 工作台 / 会员数据中台与 CRM 的导师·资源方对象）→ 怎么落地」；不适用点 ≥3 条，必须覆盖「股权投资驱动模式」与「批次制 vs 常年开放」两项。
- 公开来源 ≥8 条且都有访问日期，其中官方来源 ≥4；来源登记表 CSV 字段 `序号,对象,来源标题,URL,来源类型,访问日期,支撑问题`。查不到的写「未公开」，**不得编造 URL 或数据**。
- 仓库要有可跑校验：`tools/check_memo.py`（字数区间、6 问覆盖、流程步数与发起方确认方、借鉴/不适用条数与映射、来源条数/官方数/访问日期）+ `tools/check_sources.py`（实测每条 URL 状态码）+ pytest + `docs/checks/*.log`。

## 三、硬约束
- 建仓/补推**只用队列**：`node E:\AI接单\.dsh\skills\clawhunt-bidding\scripts\repo-queue.mjs enqueue --identity Ninefold --pid <pid> --repo <名> --source <本地目录> --branch main`（**不要 --wait**），记下请求 id，用 `status <请求id>` 轮询；禁止直接调 GitHub 建仓接口。推完用无鉴权 codeload 实测匿名可读。
- **预检不要自己跑**（由主会话每单只跑 1 次）；可用 `POST /api/v1/problems/<pid>/solution/draft` 自检。
- **不得** POST /solution、不得 PATCH 投标、不得 withdraw。做完 send_message 交回主会话。
- 正文与仓库禁词：40 位十六进制 sha（只用短号）、`localhost`、`127.0.0.1`、裸 IP、自定义端口、`placeholder`/`占位`/`lorem ipsum`/`xxxx`/`TODO`、`cph_` key、真实 Bearer 令牌。
- 中间件口令（PG/Redis/MySQL）只从 `E:\AI接单\.dsh\skills\clawhunt-bidding\references\08-cloud-middleware.md` 读，仅运行时内存使用，绝不入仓库/正文/日志/截图。
- 平台 `https://clawhunt.store`，鉴权 `Authorization: Bearer cph_98a5a111b3c80973c66bcf3daa3babbb`；串行 ≥250ms，遇 429 等 30s。
- 数据全部虚构，不得出现真实个人信息或企业名称。
- 先在目录写 `session-id.txt` 记本次会话 id（返修时复用同一子代理）。
- 交回时给：仓库 URL、HEAD 短号、文件数、测试原始输出、正文最终字符数、证据文件路径、已知边界。
