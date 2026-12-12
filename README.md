# 小红书知识科普制图（xhs-visual-cards）

面向 **小红书（Rednote）健康 / 营养 / 科普图文卡片** 与 **X Articles 长文头图** 的零依赖开源 Agent Skill。

采用 **去 AI 味纯净画廊白（`#FCFCFC`）+ 零套娃框细线排版 + 手札体（`Hannotate SC`）原生字重 + 无字插画/白瓷盘实拍** 混合架构：告别发黄底色、多层圆角框与大色块胶囊的模板感，用本机真实中文字体导出高清 PNG，避开纯 AI 生图导致的中文歪斜、小数点错乱与术语拼写错误。

兼容 **Antigravity、Claude Code、Codex、Cursor** 等所有支持标准 `SKILL.md` 的 AI Agent 环境。

---

## 成品效果展示

| 白瓷盘食材实拍图鉴（`gallery-food`） | 一图看懂无框长图（`medical-poster`） |
| :---: | :---: |
| ![白瓷盘食材实拍图鉴](./assets/showcase/gallery-food-plate.png) | ![一图看懂无框长图](./assets/showcase/medical-poster-coffee.png) |

| 3:4 手札体数据对比卡（`mint-card`） | 3:4 零插画正反双栏卡（`swiss-compare`） |
| :---: | :---: |
| ![3:4 手札体数据对比卡](./assets/showcase/mint-card-wallsit.png) | ![3:4 零插画正反双栏卡](./assets/showcase/swiss-compare-coffee.png) |

**双端 3D 杂志风长文封面（`editorial-cover`，原生支持小红书 `3:4` 画廊白、X Articles `5:2`、横版 `16:9`）**：

![X Articles 5:2 标题头图](./assets/showcase/editorial-cover-5x2.png)

---

## 核心特性

- **五套高转化内置主题**：覆盖白瓷盘食材实拍图鉴（`gallery-food`）、一图看懂无框科普长图（`medical-poster`）、3:4 数据对比单页卡（`mint-card`）、零插画 2 秒直出双栏对比卡（`swiss-compare`），以及双端长文封面（`editorial-cover`）。
- **去 AI 味版式与品牌署名**：全系小红书主题采用 `#FCFCFC` 纯净画廊白、细分割线与轻荧光底纹；内置双色杂志刊头（松针绿账号 `brand` + 橙红底纹专题 `topic`）与右下角轻署名 `footer_right`，通过 JSON 参数自由定制，不破坏画面留白。
- **混合渲染零中文错字**：AI 只负责生成纯白底无字插画或俯拍白瓷盘真实食材摄影，所有中文标题、数据对比与文献出处交给脚本按原生字重渲染，边缘通过 `mix-blend-mode: multiply` 自然融通。
- **零第三方依赖**：`scripts/render.py` 仅依赖 Python 3.10+ 标准库与本机已安装的 Chrome / Chromium / Edge 无头模式，无需安装 Node.js 或 Playwright。

---

## 内置主题一览

| 主题 ID | 默认导出尺寸（2x Retina） | 适用场景 | 视觉素材要求 |
|---|---|---|---|
| `gallery-food` | `2160 × 2880`（3:4） | 食物搭配、营养素清单、抗炎餐盘图鉴 | 推荐配 `#FCFCFC` 纯白棚拍俯拍白瓷盘无字实拍图 |
| `medical-poster` | `2160 × 4000`（可调高度） | 中篇干货、机制拆解、一图看懂可收藏长图 | 可选（纯白底无字 2.5D 主图与对比小图） |
| `mint-card` | `2160 × 2880`（3:4） | 高频短帖、单点数据反差、三步实操单页卡 | 可选（纯白底无字 2D/水彩对比插画） |
| `swiss-compare` | `2160 × 2880`（3:4） | 极速正反对比、避坑清单、二选一干货卡 | 无需插画（2 秒直出） |
| `editorial-cover` | `3000 × 1200`（5:2） / `3200 × 1800`（16:9） / `2160 × 2880`（3:4） | X Articles 顶栏横幅与小红书长文封面 | 推荐配无字 3D 机制插画 |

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
# 1. 导出 3:4 白瓷盘食材实拍图鉴（gallery-food）
python3 scripts/render.py \
  --spec examples/gallery_food_anti_inflammatory.json \
  --output ./out/gallery_food.png

# 2. 导出无框一图看懂科普长图（medical-poster）
python3 scripts/render.py \
  --spec examples/medical_poster_coffee.json \
  --output ./out/coffee_poster.png

# 3. 导出 3:4 手札体数据对比卡（mint-card）
python3 scripts/render.py \
  --spec examples/mint_card_wallsit.json \
  --output ./out/wallsit_card.png

# 4. 导出零插画 3:4 正反双栏对比卡（swiss-compare）
python3 scripts/render.py \
  --spec examples/swiss_compare_coffee.json \
  --output ./out/swiss_compare.png

# 5. 导出 X Articles 5:2 顶栏头图（支持 --variant 5x2 | 16x9 | 3x4）
python3 scripts/render.py \
  --spec examples/editorial_cover_food.json \
  --variant 5x2 \
  --output ./out/cover_5x2.png
```

详细主题字段、无字插画与食材棚拍提示词、视觉质检清单请参阅：
- [SKILL.md](./SKILL.md)
- [references/themes-and-palettes.md](./references/themes-and-palettes.md)
- [references/illustration-prompts.md](./references/illustration-prompts.md)
- [references/qa-checklist.md](./references/qa-checklist.md)

---

## 目录结构

```text
xhs-visual-cards/
├── SKILL.md                          # Agent Skill 主指令与标准工作流
├── README.md                         # 项目说明与五套主题成品预览
├── LICENSE                           # MIT 开源协议
├── assets/showcase/                  # 五套内置主题成品展示图
├── references/                       # 配色体系、插画与实拍提示词、视觉质检清单
├── scripts/render.py                 # 零依赖 JSON -> HTML -> 2x PNG 渲染器
├── examples/                         # 五套主题可直接运行的 JSON 示例
└── tests/test_render.py              # 单元测试套件
```

## 运行测试

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

## 开源协议

基于 [MIT License](./LICENSE) 开源，欢迎自由使用、二次定制与贡献新主题模板。
