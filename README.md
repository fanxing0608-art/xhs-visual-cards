# 小红书知识科普制图（xhs-visual-cards）

面向 **小红书（Rednote）健康 / 医学 / 科普图文卡片** 与 **X Articles 长文头图** 的零依赖开源 Agent Skill。

采用 **无字 2D / 2.5D / 3D 定制插画 + 2x Retina 高清 HTML/CSS 精排** 混合架构：既具备高点击、高收藏的小红书模块化视觉饱满度，又使用本机真实中文字体与结构化模板导出高清 PNG，避免纯 AI 生图导致的中文歪斜、小数点错乱与医学术语拼写错误。

兼容 **Antigravity、Claude Code、Codex、Cursor** 等所有支持标准 `SKILL.md` 的 AI Agent 环境。

---

## 成品效果展示

| 模块化一图看懂科普长图（`medical-poster`） | 3:4 清新薄荷医疗单页卡（`mint-card`） | 3:4 瑞士高对比双栏卡（`swiss-compare`） |
| :---: | :---: | :---: |
| ![模块化一图看懂科普长图](./assets/showcase/medical-poster-coffee.png) | ![3:4 清新薄荷医疗单页卡](./assets/showcase/mint-card-wallsit.png) | ![3:4 瑞士高对比双栏卡](./assets/showcase/swiss-compare-meals.png) |

**双端 3D 杂志风长文封面（`editorial-cover`，原生支持小红书 `3:4`、X Articles `5:2`、横版 `16:9`）**：

![X Articles 5:2 标题头图](./assets/showcase/editorial-cover-5x2.png)

---

## 核心特性

- **四套高转化内置主题**：覆盖小红书一图看懂长图、3:4 单页干货卡、零 AI 生图 2 秒直出对比卡，以及双端长文封面。
- **混合渲染零中文错字**：AI 只负责绘制与容器底色匹配的纯无字插画，所有中文标题、数据对比与文献出处通过脚本精确渲染。
- **零第三方依赖**：`scripts/render.py` 仅依赖 Python 3.10+ 标准库与本机已安装的 Chrome / Chromium / Edge 无头模式，无需安装 Node.js 或 Playwright。
- **自动发现跨平台中文字体**：自动扫描 macOS / Linux / Windows 本地常见中文展示字体并优雅回退，开箱即用。

---

## 内置主题一览

| 主题 ID | 默认导出尺寸（2x Retina） | 适用场景 | 是否需要插画 |
|---|---|---|---|
| `medical-poster` | `2160 × 4000`（`1080×2000`） | 中篇干货、机制拆解、一图看懂可收藏长图 | 可选（推荐配 `#faf9f4` 顶图与对比小图） |
| `mint-card` | `2160 × 2880`（3:4） | 高频短帖、单点数据反差、三步实操单页卡 | 可选（推荐配 `#f7f3e7` 温暖手绘对比图） |
| `swiss-compare` | `2160 × 2880`（3:4） | 极速正反对比、避坑清单、二选一干货卡 | 无需插画（2 秒直出） |
| `editorial-cover` | `3000 × 1200`（5:2） / `3200 × 1800`（16:9） / `2160 × 2880`（3:4） | X Articles 顶栏横幅与小红书长文杂志封面 | 推荐配暖象牙底无字 3D 插画 |

---

## 安装为 Agent Skill

### 方式一：通过 Skills CLI 一键安装

```bash
npx skills add fanxing0608-art/xhs-visual-cards
```

### 方式二：克隆到本地 Skills 目录

```bash
# 全局安装（推荐）
git clone https://github.com/fanxing0608-art/xhs-visual-cards.git ~/.agents/skills/xhs-visual-cards

# 或放入当前项目的 .agents/skills/ 目录
git clone https://github.com/fanxing0608-art/xhs-visual-cards.git .agents/skills/xhs-visual-cards
```

---

## 命令行快速上手

运行环境要求：Python 3.10+，本机已安装 Google Chrome / Chromium / Microsoft Edge。

```bash
# 1. 导出模块化一图看懂科普长图（medical-poster）
python3 scripts/render.py \
  --spec examples/medical_poster_coffee.json \
  --output ./out/coffee_poster.png

# 2. 导出 3:4 清新薄荷医疗单页卡（mint-card）
python3 scripts/render.py \
  --spec examples/mint_card_wallsit.json \
  --output ./out/wallsit_card.png

# 3. 导出零插画 3:4 瑞士高对比双栏卡（swiss-compare）
python3 scripts/render.py \
  --spec examples/swiss_compare_coffee.json \
  --output ./out/swiss_compare.png

# 4. 导出 X Articles 5:2 顶栏头图（支持 --variant 5x2 | 16x9 | 3x4）
python3 scripts/render.py \
  --spec examples/editorial_cover_food.json \
  --variant 5x2 \
  --output ./out/cover_5x2.png
```

详细主题字段、无字插画配色提示词与出图质检清单，请参阅：
- [SKILL.md](./SKILL.md)
- [references/themes-and-palettes.md](./references/themes-and-palettes.md)
- [references/illustration-prompts.md](./references/illustration-prompts.md)
- [references/qa-checklist.md](./references/qa-checklist.md)

---

## 目录结构

```text
xhs-visual-cards/
├── SKILL.md                          # Agent Skill 主指令与标准工作流
├── README.md                         # 项目说明与成品预览
├── LICENSE                           # MIT 开源协议
├── assets/showcase/                  # 四套内置主题成品展示图
├── references/                       # 配色体系、无字插画提示词与视觉质检清单
├── scripts/render.py                 # 零依赖 JSON -> HTML -> 2x PNG 渲染器
├── examples/                         # 四套主题可直接运行的 JSON 示例
└── tests/test_render.py              # 单元测试套件
```

## 运行测试

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

## 开源协议

基于 [MIT License](./LICENSE) 开源，欢迎自由使用、二次定制与贡献新主题模板。
