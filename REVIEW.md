# REVIEW — 订单 2604 交付自查

研究对象：Y Combinator 与 Techstars 的校友网络与引荐机制；平台阶段：Stage i 蓝图与命名；需求标注依赖：无。

## 一、产物清单

| 文件 | 说明 | 实测 |
| --- | --- | --- |
| memo.md | 五段研究备忘录，中文字符 3857（要求 3000–5000） | tools/check_memo.py 全 41 项 PASS |
| referral-flow.md | 引荐流程 8 步（要求 ≥6），每步标注发起方与确认方 | 同脚本「流程」组 PASS |
| sources/source-register.csv | 来源 20 条（要求 ≥8），官方 20 条（要求 ≥4），均带访问日期 | 「来源」组 PASS + check_sources.py 20/20 返回 200 |
| tools/check_memo.py | 备忘录与流程、来源表的一致性自检 | 退出码 0 |
| tools/check_sources.py | 来源 URL 匿名实测 | 退出码 0 |
| tests/test_checks.py | 12 个用例 | pytest 12 passed |
| docs/checks/*.log | 三份原始日志 | 见下 |
| README.md | 安装、运行、预期输出、对接点、边界 | 与实测一致 |

## 二、验收标准逐条核对

1. 两个对象各有独立做法小节，六个研究问题都有回答或标注未公开。
   核对：做法段下有两个三级小节，编号小节内部逐条对应六个问题；公开页面没有写的（例如 YC 未公开校友引荐的计分规则、Techstars 未公开引荐转化的内部统计）在正文里写成未公开，未做补写。

2. 引荐流程不少于 6 步，每步有发起方和确认方。
   核对：8 步，四列表格，另附状态机与退回规则；脚本校验了两个角色列非空、步骤号连续、含双向确认与反馈环节。

3. 可借鉴点不少于 5 条并映射平台模块，不适用点不少于 3 条。
   核对：可借鉴点 6 条，映射模块只取需求点名的三个（资源对接与商机流转、知识库与 SOP 工作台、会员数据中台与 CRM），三个模块各至少覆盖一次；不适用点 3 条，覆盖股权投资、批次制、文化互惠假设三项差异。

4. 来源不少于 8 条、官方不少于 4 条、均有访问日期。
   核对：20 条全部来自两家机构的公开官网，访问日期 2026-12-02；正文 [S1]–[S20] 与登记表双向一一对应，无漏引无空引。

## 三、测试原始输出

    python tools/check_memo.py
    SUMMARY total=41 pass=41 fail=0
    （进程退出码 0）

    python tools/check_sources.py
    SUMMARY total=20 ok=20 fail=0
    （进程退出码 0，逐条状态码见 docs/checks/check_sources.log）

    python -m pytest -v
    12 passed in 0.10s
    （进程退出码 0）

## 四、已知边界

- YC 的文库页与 Startup School 页由前端渲染，抓取取不到正文，只用其结构和入口作来源，不引用具体课程内容。
- 两家页面口径偶有不一致（Demo Day 参会人数、Techstars 创始人计数与公司计数口径），备忘录并列如实记录，不做对齐或推断。
- 来源为 2026-12-02 快照，官网改版后需重跑 check_sources.py 复验。
- 字数按中文字符统计，不含标点与拉丁字母；该口径与需求要求的字符区间一致。
- 仓库不含 HANDOVER.md、PROBLEM.json、REQUIREMENT.md、AC.md 等工作单内部材料，也不含平台密钥。
