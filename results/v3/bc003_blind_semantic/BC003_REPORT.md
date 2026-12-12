# BC-003 交付说明（Blind Semantic Audit）

工单：为 BC-002B 的 Prefix-only / Full 配对做小规模**人工**语义核验，准备盲评包。
本工单**没有训练、没有生成、没有 GPU**；只做抽样、拼图、写模板。

---

## 1. 交付内容

| 文件 | 内容 |
|---|---|
| `BLIND_REVIEW_PROTOCOL.md` | 给评审者的说明（看什么、不看什么、四个问题、抽样规则、修订记录） |
| `REVIEW_SHEETS/sheet_1..4.png` | 4 张拼版，每张 5 对，共 20 对 |
| `ANNOTATION_TEMPLATE.tsv` | 20 行 × 6 列，答案列**全空** |
| `blind_key.json` | 解码表（哪边是 prefix/full、物理判决、CLIP 分数）——**不随图片发送** |
| `sample_manifest.json` | 抽样规则、配额、分层可用量、prompt 重复、修订 1 |
| `sheet_index.json` | 每张拼版包含哪 5 对 |
| `t1_sample.py` / `t2_sheets.py` | 可复现脚本 |
| `verify_bc003.py` | 独立验证脚本 |

## 2. 抽样（先定后抽）

- 分层：`(prefix 物理有效, prefix 语义正确, full 语义正确)`，8 层。
- 配额：3 / 2 / 3 / 3 / 3 / 1 / 2 / 3 = **20**。
- 层内顺序：`sha256("bc003-blind-review/" + key)`。
- 结果：20 对，**14 个不同 prompt**，5 处 prompt 重复（记录在案）。

**修订 1（必须先说）**：抽样框里排除了 **12 对"prefix 与 full 渲染逐字节相同"**的配对。
原因是这类配对（a）作为二选一无效，（b）会自我泄露（评审会发现 A 与 B 一模一样）。
判据只是渲染是否相同，与物理判决和 CLIP 分数无关，所以不偏向任何一侧。
排除后抽样框 **175 → 163**，8 层配额仍然全部满足。

这 12 对本身是一个值得记下的现象：**兜底只往结构里加了"渲染器画不出来"的砖**
（绝大多数是 `z >= 20` 越界砖），所以图上什么都没变，但 `check()` 因为越界把整个结构判失败。
也就是说这些样本的物理失败**不是可见的几何破坏**，而是规则层面的越界。这一点在 BC-002 的
"跑飞"一节里已经出现过（25/175 结构含 `z>=20`），这里给出它在配对层面的直接后果。

## 3. 盲评材料

- 每对只显示：编号、原始 prompt、两张图 A / B。
- 隐藏：哪边是 prefix/full、物理判决、CLIP top-1 / rank / margin、砖数、checkpoint、seed。
- A/B 位置按 `sha256("side/" + key)` 分配，总体 **10 / 10** 平衡。
- 4 张拼版分别保存，没有做成一张超大图。

**无法消除的泄露**：接了兜底的一侧通常砖更多、更"完整"，所以"看起来更大的是 Full"往往猜得对。
协议里已明确写出，并要求评审判断"哪个更符合 prompt"，而不是"哪个更完整"。

## 4. 验证（`verify_bc003.py`，exit=0）

- 20 对；8 层配额逐一核对；分层标记与源数据一致。
- 抽样规则**从零重放**，与 `sample_manifest.json` 的 20 个 key 完全一致。
- A/B 分配 10/10，`blind_key.json` 与 manifest 一致。
- 40 张源渲染全部存在；**A 与 B 不可能是同一张图**（0 例相同）。
- 4 张拼版、每张 5 对、覆盖 P01–P20、`REVIEW_SHEETS/` 内只有 PNG。
- 泄露检查：拼版上**唯一被绘制的文字**是 `"<pid>   prompt: \"<prompt>\""` 加 `A`/`B`；
  逐对检查 14 个禁用词（prefix/full/valid/invalid/collision/clip/top1/rank/margin/physical/…）均不出现；
  脚本里 `d.text(` 只有 2 处（表头 + A/B），没有别的图像文字调用。
- 模板 20 行 6 列，答案列**全部为空**（未代替 Lucas 填写）。
- 修订 1：排除的 12 对逐一确认**确实**是渲染相同的配对；抽样框 163 与 manifest 一致。

## 5. 这份包要回答什么

填完后用 `blind_key.json` 解码，回答三件事：

1. 人的"更符合 prompt"判断与 CLIP 的 top-1 一致率；
2. 若人更偏向 Prefix → CLIP 的 **+10.29pp 是代理伪影**，BC-002B 的语义结论要降级；
3. 若人更偏向 Full → Full 的语义优势是真的，剩下的就只有物理问题，
   BC-002 与 BC-002B 可以合并成一个问题。

**在 Lucas 填完之前，本阶段停止**：不开始 BC-004，不做任何训练。

---

## 6. 交付方式变更（2026-11-30，晚于第 1–5 节）

Lucas 追加规则：**凡是需要他本人参与的工单，不直接交给他**，改由 Research Worker 用键鼠把完整工单、
材料、验收标准提交到 ChatGPT 研究对话，由 ChatGPT 转成「一次一例、一问一答」的交互，最后把回答整理成
可解析的回收块交还。长期规则存档在 `../HUMAN_REVIEW_HANDOFF_PROTOCOL.md`。

因此本包的实际发放渠道是：**4 张拼版逐张发给 ChatGPT（不是发给 Lucas）**，Lucas 只在同一对话里
看一张图、答一句话，不接触 `ANNOTATION_TEMPLATE.tsv`、不读 `BLIND_REVIEW_PROTOCOL.md`、不记编号。
投递流水见 `HANDOFF_LOG.md`，发给 ChatGPT 的正文存档见 `HANDOFF_BC003_TO_CHATGPT.md`。

不变的部分：`blind_key.json` 仍只在本机、不随图片发送；20 对样本、A/B 分配、修订 1 的抽样规则一字未改；
验收标准（A1–A8）只在原有四问基础上加了「不许代替评审者判断」「不许解码」「保留原话」三条防污染条款。

`ANNOTATION_TEMPLATE.tsv` 现在退化为**回收块的落地格式**：由我从 ChatGPT 的回收块生成，
而不是由 Lucas 手工填写。

---

## 7. 单文件盲评 App（2026-11-30，晚于第 6 节）

Lucas 要求把 BC-003 做成 iPhone 上可用的单文件交互式 HTML。产物：

| 文件 | 内容 |
|---|---|
| `BLIND_REVIEW_APP.html` | **1.51 MB**，单文件，40 张 WebP 全部 Base64 内嵌，零外部依赖、零网络请求 |
| `app/build_app.py` | 构建脚本（裁剪 + 编码 + 注入 payload），可复算 |
| `app/verify_app.py` | 静态验证，27 项，exit=0 |
| `app/uitest.py` | 手机视口（390×844, DPR3）真浏览器交互测试，45 项，exit=0 |
| `app/shots/*.png` | 6 张 iPhone 视口截图 |
| `app/app_build_meta.json` | 每对的裁切框、源文件名、编码字节数 |

### 图片处理（唯一可能影响公平性的地方）

**每对 A/B 共用一个方形裁切框**：取两侧内容 bbox 的并集 + 24 px 边距，扩成正方形，再平移进画幅。
因此 A 和 B 的相机构图与缩放**完全一致**，大小仍可直接比较——这是 BC-002B / BC-003 拼版的原始约定，
没有因为"裁剪"被破坏。两侧各缩放到 800×800、WebP q82（合计 1.11 MB）。

不允许逐图单独裁切：那会把小结构放大、倒过来偏袒某一边。

### 交互

一次一对、一次一问；点答案 130 ms 后自动下一问；`← 上一问` 逐问回退且保留原选择；
「列表」可跳任意一对补改；进度写 localStorage（不可用时降到 sessionStorage / 内存并显式提示）；
备注步可跳过；结束给导出面板，产出两份等价结果：

1. **TSV**：列名与 `ANNOTATION_TEMPLATE.tsv` 逐字节一致（6 列，20 行）；
2. **回收块**：`=== BC-003 HUMAN ANNOTATION RETURN ===` … `=== END ===`，含 completed / abstained / changed / hard / reviewer_notes。

### 盲态

- 文件里只有 `{id, prompt, imageA, imageB}`；**没有** key、uuid、stratum、物理判决、CLIP 分数。
- 可见文字与 JS 均无 prefix / full / valid / clip / top1 / rank 等词（base64 剥离后检查）。
- 修订 1 排除的 12 对"渲染相同"配对不在其中；40 张图两两不同（已逐对校验字节）。

### 已知限制（必须写清楚）

1. **打开方式影响功能**：iOS「文件」里直接点开会走 Quick Look，可能禁止写 localStorage、也禁下载。
   App 会检测并显示橙色提示条；建议在 Safari 中打开，或一次做完后长按导出文本手动复制。
2. **竖屏一次看全两侧**：390×844 上 A/B 各约 250 CSS px 高，两者同时可见但细节小，靠「放大」看。
   更小屏（SE）会缩到 ~120 px。
3. **未做真机测试**：验证用的是 Chromium 手机视口仿真 + iPhone UA，不是真 iPhone Safari。
   已按 iOS 特性处理（`100dvh` 带回退、安全区、`-webkit-` 前缀、键盘聚焦时折叠图片区），但真机行为仍属推断。
4. 导出块里的 `hard_pairs` 定义为"改过答案的配对"，这是 App 能观测到的最接近"难"的代理，不是人判断的难。

### 验证结果

```
verify_app.py   27/27 checks passed
uitest.py       45 passed, 0 failed
```

UI 测试覆盖：开场页 → q1 4 选项 / q2·q3 5 选项 → 点击自动推进 → 上一问回填 → 列表跳转 →
刷新后续跑 → 20 对走完 → 导出 TSV 6 列 20 行、取值全在域内 → 回收块 20/20；
另外断言 A 在图上方（从不同排）、A/B 同高、B 底边不超过问题面板顶边、无横向溢出、无 JS 报错。
