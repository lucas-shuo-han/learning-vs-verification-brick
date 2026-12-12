import os

LOG = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "/RESEARCH_LOG.md")

SEC = """
### EVAL-0 补记：200/200 跑满，协议升级为 FROZEN（2026-11-30）

后台并行任务已完成全部 200 个参考结构（400 次求解，零失败）：

- official 与 patched 一致率 **72.5%（145/200）**；分歧 **55 例，全部为 official=UNSTABLE / patched=STABLE，反向 0 例**；两实现 **400/400 求解状态 OPTIMAL**。
- patched（残差容差 1e-6）下 **200/200 参考结构全部稳定**；official（残差 `>0`）下仅 145/200——即 vendor 的精确判据在真值数据上产生 **27.5% 假不稳**。
- 与数据集"只收录稳定结构"的生产声明对照：**只有 P-frozen 口径与数据自洽**，这是选取主指标的外部证据（不是为了让结果好看）。
- 分歧率在各砖数桶为 17–36%（0-50: 5/21，50-100: 28/89，100-150: 11/43，150-200: 3/18，200-300: 4/18，300-500: 4/11），**不随规模单调上升**；此前 58 例时"集中在 50–100"的判断是小样本假象，已修正。
- 输入合法性：碰撞 0、floating 0、坐标往返失败 0、连通 200/200。

因此 EVAL-0 的 6 条冻结标准**全部通过**，`FROZEN_PROTOCOL.md` 由 PROVISIONAL 升级为 **FROZEN**（复核条件：换 gurobipy 主版本 / 换 solver 参数 / 出现反向分歧）。

**EVAL-1 仍是下一步**（用 P-frozen 重标定已存盘的历史结果，约 1 CPU 小时、零生成），MECH-1 等 EVAL-1 之后再授权。
"""

old = open(LOG, encoding='utf-8', newline='').read()
if 'EVAL-0 补记' in old:
    raise SystemExit('already present')
if not old.endswith('\n'):
    old += '\n'
new = old + SEC
open(LOG, 'w', encoding='utf-8', newline='').write(new)
print('bytes', len(old.encode()), '->', len(new.encode()),
      'FFFD', new.count('\ufffd'), 'CR', new.count('\r'))
