# 教师成功示例：矩形篮子

- sample：`sample-0001`
- object：`91b15dd98a6320afc26651d9d35b77ca`
- 描述：`Rectangular basket with raised sides and open top.`
- 决策轮数：12
- 原始返回模型：`deepseek-flash`；调用别名：`deepseek-v4-flash`
- 结果：框架验证与导出成功；没有独立人工语义评分。

| 文件 | 内容 |
|---|---|
| [turns.json](turns.json) | 12 轮可见回答、工具参数、finish reason 和 usage |
| [messages.json](messages.json) | 可见完整对话，包含工具反馈与图像输入 |
| [build.py](build.py) | 最终实际生成代码 |
| [result.json](result.json) | 最终结构检查结果 |
| `images/` | 对话中图片，按内容 SHA-256 去重命名 |

图片 URL 已从内嵌 base64 改为相对路径，图片字节不变；隐藏推理字段已移除。因此这些 JSON 是可读交接版本，不是原 HTTP 请求的字节级复制。`usage` 保留原 API 总计，可能包括未交付的隐藏推理 token，不能用其反推可见回答长度。

![教师篮子四视图](../../figures/teacher_basket.png)

