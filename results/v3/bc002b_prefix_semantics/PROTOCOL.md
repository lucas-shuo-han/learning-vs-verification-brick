# BC-002B 分析协议（在看结果之前固定）

工单：Prefix-only Semantic Evaluation。只允许本地 CPU 渲染与评分；禁止 GPU / Kaggle / 下载权重 / 训练 / 新生成。

## 0. 冻结管线（照抄，不重新设计）

**渲染**：`tools/render4.py::render4(text, path)`，冻结 V3 渲染器。
每张图 1024×1024，2×2 四视角（front-oblique 25/-60、back-oblique 25/120、side 5/0、top 89/-90），
`set_xlim/ylim/zlim = (0, 20)`、`set_box_aspect((1,1,1), zoom=1.25)` —— **世界范围与相机对每个结构完全相同，
渲染器本身没有任何按结构自适应的缩放**。因此工单要求的"prefix 与 full 使用同一缩放策略"由渲染器保证，
本工单不做任何额外裁剪或缩放。

**CLIP**：`open_clip` ViT-B-32 `laion2b_s34b_b79k`（与 `render_clip.py` 完全一致）。
- 21 个类别，顺序照抄 `render_clip.py::CATS`；
- 每个类别 3 个模板：`a LEGO model of a {}` / `a small brick-built {}` / `a toy construction of a {}`，文本向量取 3 个模板的归一化均值；
- 图像：把 1024×1024 切成 2×2 四个 512×512 视角，**四视角分别编码后取平均余弦**；
- 输出 **21 维原始相似度向量**，不校准、不重拟合阈值、不改类别映射。

**离线**：加载前设 `HF_HUB_OFFLINE=1` / `TRANSFORMERS_OFFLINE=1`，不触发任何下载；
若权重无法离线加载则停止并报告，不得下载。

## 1. 样本

只用 BC-002 已审计的 **175 个非空 prefix 结构**（`bc002_fallback_audit/boundaries.json` 中 `prefix_n>0`）。
180 个 B=0（空 prefix）**不进配对比较**，只单列记录（它们的 prefix 不存在，语义无从谈起）。

每个样本记录：`key`、prompt（`caption`）、`ckpt`、`seed`、`cond`、`label`（真实类别）、
prefix 文本、full 文本、以及 BC-002 的三个物理判决（A = prefix-only、B = full、S = stop-variant）。
**不重新生成、不修改结构。**

## 2. 语义口径

- **top-1 正确**：`argmax(21 维相似度) == label`。
- **真实类别排名**：`label` 在 21 类相似度降序中的位次（1 = 第一）。
- **margin**：`sim[label] - max(sim[其他类])`，负数表示真类不是第一名。
- 不设"冻结阈值下的语义通过率"：`render_clip.py` 明确不校准阈值，本项目也没有可转移的冻结阈值。
  这一项按"不适用"报告，并说明理由（工单允许 "if applicable"）。

## 3. 联合分析的四向表

物理取 BC-002 的冻结口径（`check()` = R1+R3+R5）。语义取 top-1。

主表 = `prefix 物理 × prefix 语义 × full 语义 × full 物理` 的 16 格完整计数（空格记 0）。
另给 `prefix 物理 × prefix 语义` 与 `full 物理 × full 语义` 两张 2×2。

## 4. 不确定性

prompt 是抽样单位（30 个 prompt），不是样本单位。因此：
- 点估计按样本给，**置信区间按 prompt 做 cluster bootstrap**（resample 30 个 prompt，2000 次，
  固定种子 `sha256("bc002b")`），报告 2.5/97.5 分位；
- 同一 prompt 的多个 seed 视为聚类内的重复，**不当作独立观测**；
- 类别n<5 的类别只给计数，不给百分比结论。

## 5. Bad Case 图册的选择规则（在看图之前固定）

分层 = `(prefix 物理有效?, prefix 语义正确?, full 语义正确?)` 共 8 个格。
每格按 `sha256(key)` 升序取前 2 个，得到 ≤16 对；空格跳过。
唯一例外：把"prefix 物理有效且语义正确"这一格**全量列出**在报告表格里（不止 2 个），因为它是工单问题 5。

每个案例同时给：prefix 四视角图、full 四视角图、原始 prompt、两者物理状态、top-1、真实类别排名、margin。
不做人工挑选，不因为"图好看"替换案例。

## 6. 结论分层（报告必须分开写）

1. **物理结果** —— BC-002 的冻结 Gurobi 判决 + 本工单复核；
2. **OpenCLIP 代理结果** —— 明确标注是 21 类强制选择的代理量，不是人类语义判断；
3. **人工尚未确认的语义判断** —— 任何"这看起来像桌子"的说法都属此列，本工单没有人工标注；
4. **研究假设** —— 由上面三层推出的解释，必须标注为假设。
