# 教师数据与样本构造

## 来源与生成

- **任务描述：**BrickGPT 的 StableText2Brick 数据，本地快照名为 `stabletext2brick_raw_v1`。使用 caption，不向教师提供目标积木代码或目标图片。
- **教师：**调用名为 `deepseek-v4-flash`；真实篮子样例的 API 返回 `model=deepseek-flash`。论文中应区分调用别名与服务端返回名，当前记录不提供服务商内部不可变权重版本。
- **交互环境：**Brickwright；工具定义见 [tools.json](../prompts/tools.json)，系统提示见 [system_message.json](../prompts/system_message.json)。
- **英文结尾指令：**`Once the result matches the description, finalize it. Do not repeatedly refine minor details.`
- **成功定义：**框架内验证及导出成功；275 个作品没有经过独立人工语义质量评分。

## 规模与划分

| 集合 | 作品数 | 决策数 |
|---|---:|---:|
| train | 247 | 5,052 |
| validation | 17 | 328 |
| test | 11 | 213 |
| 总计 | 275 | 5,593 |

每作品 5–50 轮，中位数 19 轮，平均 20.34 轮；图片去重后共 1,255 张。这里的长度是**模型决策轮数**，不是 token 数，也不是工具调用数；同一轮可以调用多个工具。原始文本字符长度和图像分布见 [数据统计](../data/teacher_dataset_summary.json)，不能将字符数当成 token 数。

以 `object_id` 为单位固定划分。计算 `sha256("brickwright-sft-v1:42:" + object_id)`，取前 8 位十六进制转换为整数并模 10,000：小于 9,000 为训练集，小于 9,500 为验证集，其余为测试集。这是哈希桶规则，实际数量不要求恰好 90% / 5% / 5%。

[works.csv](../data/works.csv) 列出全部作品、caption、来源 parquet 行号、轨迹长度、集合和原始记录相对路径；[split_manifest.json](../data/split_manifest.json) 保留原始划分。

## 决策监督

每条 SFT 样本对应一个决策：

1. `prompt` 是系统指令、用户描述、此前助手回答、工具调用与反馈，以及已经观察到的渲染图。
2. `completion` 是当前教师可见回答及结构化工具调用。
3. 不使用 `reasoning_content` 或 `thinking_blocks` 训练思维链；历史消息不计算 loss。
4. 由学生 Qwen 的官方 tokenizer 和聊天模板重新编码；训练和评测关闭 thinking。
5. 冻结视觉 backbone 与 merger，将视觉特征缓存用于训练。缓存依赖模型、processor 和图片，换模型或预处理配置时不能直接复用。

源数据最初有一条作品轨迹因非法控制字符被隔离，未进入这里的 275 个作品；原因保留在统计 JSON 中。不要将隔离数据补入训练集后继续沿用本次计数。

## 全量数据与训练、评测子集的区别

- **全量冻结语料：**275 个作品 / 5,593 个决策。
- **本次训练选集：**229 个训练作品 / 4,317 个决策，由训练集中的轨迹长度筛选得到。
- **最终模型测试：**测试集中 10 个符合本轮任务长度范围的作品；不代表全量 11 个测试作品均已评估。
- **配对诊断：**验证集中固定 3 个作品，每个种子 42、43、44 各一次；这是 9 次运行、3 个独立作品。

验证与测试作品未参与原 SFT 参数更新。由于已使用验证任务诊断与设计后续方法，不能将这些验证结果改称独立测试结果。

## 真实教师样例

[sample-0001](../examples/teacher_basket/README.md) 是 12 轮生成矩形篮子的完整可见轨迹，包含每轮教师回答、工具参数、工具反馈、最终代码和渲染图片。图片的内嵌 base64 已替换为同目录相对文件路径，内容仍为原始图片字节；教师隐藏思维链未包含在交付示例中。

