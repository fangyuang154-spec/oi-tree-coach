# OI Tree Coach（信奥 C++ 真题树状拆解笔记 & Agent Skill v2.1）

> **对标考纲**：CCF《全国青少年信息学奥林匹克系列竞赛大纲（2025 年修订版）》  
> **核心理念**：**自顶向下拆树（从真实 NOIP / 省选真题一层层拆到 `for`、`if`、数组等最底层语法） → 自底向上爬树（严格学练分离、先暴力后优化、一题四吃）**

---

## 一、仓库内容一览

### 1. 总控地图与随身避坑卡
- [00_总目录与学练分离手册.md](./00_总目录与学练分离手册.md) — 总入口与学练分离操作手册
- [真题树状拆解_总规划（NOIP与省选8棵大树）.md](./真题树状拆解_总规划（NOIP与省选8棵大树）.md) — 8 棵 NOIP / 省选真题大树总规划
- [S1_考场实操与C++微观陷阱卡片.md](./S1_考场实操与C++微观陷阱卡片.md) — `freopen`、NOI Linux 8MB 栈、I/O 解绑红线、常见微观陷阱、对拍脚本与 4.5 小时复赛时间分配
- [全景知识地图_对标NOI2025大纲.md](./全景知识地图_对标NOI2025大纲.md) — NOI 2025 大纲 1–10 级全部细目与新旧版变化对照
- [高阶到基础_语法拆解与对比总表.md](./高阶到基础_语法拆解与对比总表.md) — 中高级算法到底层单纯 C++ 语法的逐项拆解与对比

### 2. 热身讲 + 8 棵 NOIP / 省选真题大树（共 57 道精选洛谷题）
> 每棵树均包含**双文件分离**：主拆解笔记（看结构 + 手写抄记卡 + 爬树通关表）+ 独立精解手册（每题 **2–3 种常见 AC 解法 + 1 种培养高阶思维解法**，AC 后再开守住防剧透）。

| 模块 | 树根真题 | 题数 | 主拆解笔记 | 配套多解法精解 |
| :---: | :--- | :---: | :--- | :--- |
| **热身 01** | 循环与数位拆解 | 9 | [01_循环与数位拆解题型通法.md](./01_循环与数位拆解题型通法.md) | [01_精解与多解法思维拆解.md](./01_精解与多解法思维拆解.md) |
| **树 01** | `P8865 [NOIP2022] 种花` | 8 | [树01_NOIP2022种花_树状拆解笔记.md](./树01_NOIP2022种花_树状拆解笔记.md) | [树01_精解与多解法思维拆解.md](./树01_精解与多解法思维拆解.md) |
| **树 02** | `P1083 [NOIP2012提高] 借教室` | 5 | [树02_NOIP2012借教室_树状拆解笔记.md](./树02_NOIP2012借教室_树状拆解笔记.md) | [树02_精解与多解法思维拆解.md](./树02_精解与多解法思维拆解.md) |
| **树 03** | `P1514 [NOIP2010提高] 引水入城` | 6 | [树03_NOIP2010引水入城_树状拆解笔记.md](./树03_NOIP2010引水入城_树状拆解笔记.md) | [树03_精解与多解法思维拆解.md](./树03_精解与多解法思维拆解.md) |
| **树 04** | `P1972 [SDOI2009] HH的项链`（省选） | 5 | [树04_SDOI2009HH的项链_树状拆解笔记.md](./树04_SDOI2009HH的项链_树状拆解笔记.md) | [树04_精解与多解法思维拆解.md](./树04_精解与多解法思维拆解.md) |
| **树 05** | `P1967 [NOIP2013提高] 货车运输` | 6 | [树05_NOIP2013货车运输_树状拆解笔记.md](./树05_NOIP2013货车运输_树状拆解笔记.md) | [树05_精解与多解法思维拆解.md](./树05_精解与多解法思维拆解.md) |
| **树 06** | `P1131 [ZJOI2007]` + `P2831 [NOIP2016]` | 6 | [树06_ZJOI2007时态同步与NOIP2016愤怒的小鸟_树状拆解笔记.md](./树06_ZJOI2007时态同步与NOIP2016愤怒的小鸟_树状拆解笔记.md) | [树06_精解与多解法思维拆解.md](./树06_精解与多解法思维拆解.md) |
| **树 07** | `P2272 [ZJOI2007] 最大半连通子图`（省选） | 4 | [树07_ZJOI2007最大半连通子图_树状拆解笔记.md](./树07_ZJOI2007最大半连通子图_树状拆解笔记.md) | [树07_精解与多解法思维拆解.md](./树07_精解与多解法思维拆解.md) |
| **树 08** | `P7114` + `P2486 [SDOI2011]` + `P3857 [TJOI2008]` | 8 | [树08_字符串树剖与线性基封顶_树状拆解笔记.md](./树08_字符串树剖与线性基封顶_树状拆解笔记.md) | [树08_精解与多解法思维拆解.md](./树08_精解与多解法思维拆解.md) |

### 3. 标准 Agent Skill 包（支持 ChatGPT 网页/手机端 & Antigravity）
- **成品压缩包**：[`oi-tree-coach-skill/oi-tree-coach.zip`](./oi-tree-coach-skill/oi-tree-coach.zip)（28 个文件，开箱导入 ChatGPT 网页/桌面端并自动同步至手机端）
- **技能源目录**：[`oi-tree-coach-skill/oi-tree-coach/`](./oi-tree-coach-skill/oi-tree-coach/)
  - [`SKILL.md`](./oi-tree-coach-skill/oi-tree-coach/SKILL.md) — 严格学练分离防剧透教练协议（v2.1 终版）
  - [`references/index.json`](./oi-tree-coach-skill/oi-tree-coach/references/index.json) — 57 道题题意摘要与精确行号路由索引
  - [`references/flashcards.json`](./oi-tree-coach-skill/oi-tree-coach/references/flashcards.json) — 68 张翻转闪卡（含 16 张初赛第一轮卡）
  - [`references/quizzes.json`](./oi-tree-coach-skill/oi-tree-coach/references/quizzes.json) — 42 道防翻车微测验（含 12 道初赛题）
  - [`scripts/oi_coach_cli.py`](./oi-tree-coach-skill/oi-tree-coach/scripts/oi_coach_cli.py) — 纯 Python 标准库一键同步、红线质检、打包与抽题 CLI

---

## 二、手机端快捷口令速查

导入 `oi-tree-coach.zip` 到 ChatGPT 后，可在手机上直接发送极短口令：
- **主线爬树**：`学 树01-1` ｜ `练 树01-1` ｜ `提示` ｜ `诊错 <代码与报错>` ｜ `过关 P2241` / `解锁 P2241`
- **碎片与初赛**：`闪卡 初赛` / `闪卡 S1` ｜ `测验 初赛` / `测验 树01` ｜ `语音复盘 S1`
- **抗遗忘与考试周**：`今日热身` ｜ `错题记 <题号/错因>` ｜ `15分钟`
- **考场与拓展**：`暴力骗分 <题号或题意>` ｜ `拆新题 Pxxxx` ｜ `避坑 freopen` ｜ `进度`

---

## 三、修改笔记后如何一键重新打包

```bash
python oi-tree-coach-skill/oi-tree-coach/scripts/oi_coach_cli.py sync --source "." --skill-dir "oi-tree-coach-skill/oi-tree-coach" --output oi-tree-coach-skill/sync_report.json
python oi-tree-coach-skill/oi-tree-coach/scripts/oi_coach_cli.py audit --skill-dir "oi-tree-coach-skill/oi-tree-coach" --output oi-tree-coach-skill/audit_report.json
python oi-tree-coach-skill/oi-tree-coach/scripts/oi_coach_cli.py package --skill-dir "oi-tree-coach-skill/oi-tree-coach" --zip-path "oi-tree-coach-skill/oi-tree-coach.zip" --output oi-tree-coach-skill/package_report.json
```
