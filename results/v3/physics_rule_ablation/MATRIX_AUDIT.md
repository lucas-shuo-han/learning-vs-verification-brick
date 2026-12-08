# 540 输出 manifest 核对

对照表：预注册矩阵为 2 checkpoint × 3 条件 × 3 seed × 30 提示 = 540 个输出。

- 已生成并在本地的输出：**540** 个
- 缺失输出：**0** 个，分布在 0 个 run 上
- 已完成的 run：**18/18**

## 逐 run 状态

| checkpoint | 条件 | seed | 输出数 | 状态 | 所在目录 |
|---|---|---|---|---|---|
| ep1 | B0 | 0 | 30/30 | 完整 | brickexp-abl-run1 |
| ep1 | B0 | 1 | 30/30 | 完整 | brickexp-abl-run1 |
| ep1 | B0 | 2 | 30/30 | 完整 | brickexp-abl-s2 |
| ep1 | B50_sup | 0 | 30/30 | 完整 | brickexp-abl-run1 |
| ep1 | B50_sup | 1 | 30/30 | 完整 | brickexp-abl-run1 |
| ep1 | B50_sup | 2 | 30/30 | 完整 | brickexp-abl-s2 |
| ep1 | B50_nosup | 0 | 30/30 | 完整 | brickexp-abl-run1 |
| ep1 | B50_nosup | 1 | 30/30 | 完整 | brickexp-abl-s1b |
| ep1 | B50_nosup | 2 | 30/30 | 完整 | brickexp-abl-s2 |
| ep5 | B0 | 0 | 30/30 | 完整 | brickexp-abl-run1 |
| ep5 | B0 | 1 | 30/30 | 完整 | brickexp-abl-s1b |
| ep5 | B0 | 2 | 30/30 | 完整 | brickexp-abl-s2 |
| ep5 | B50_sup | 0 | 30/30 | 完整 | brickexp-abl-run1 |
| ep5 | B50_sup | 1 | 30/30 | 完整 | brickexp-abl-s1b |
| ep5 | B50_sup | 2 | 30/30 | 完整 | brickexp-abl-s2 |
| ep5 | B50_nosup | 0 | 30/30 | 完整 | brickexp-abl-run1 |
| ep5 | B50_nosup | 1 | 30/30 | 完整 | brickexp-abl-s1b |
| ep5 | B50_nosup | 2 | 30/30 | 完整 | brickexp-abl-s2 |

## 缺失的 300 个输出（逐 run）

| run | 缺失输出数 | 该 seed 是否只差这一个 |
|---|---|---|

## 批次划分（每批结束后矩阵都可分析）


按 seed 分批而不是按条件分批，是为了让每批结束后都有整数个**完整的** 2×3 设计：补完 s1 后可用 seed 0+1，补完 s2 后可用全部 3 个 seed。任何一批超时或失败，已经完整的那部分仍然可做平衡分析。

