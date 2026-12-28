# 评分报告格式

报告是一个 UTF-8 编码的 `report.json`，看板页面和检查脚本都读它。完整例子见 [report.json](../examples/synthetic/report.json)。

```json
{
  "format": "wechat-relationship-report",
  "version": 1,
  "generated_at": "2026-11-16",
  "contacts": [
    {
      "id": "demo-sample",
      "name": "阿禾",
      "period": {"start": "2026-08-01", "end": "2026-11-15"},
      "scores": {
        "intensity": 9, "recent": 7, "stability": 11, "reciprocity": 6,
        "warmth": 8, "depth": 5, "overlap": 4, "special": 0
      },
      "total": 50,
      "previous_total": 47,
      "confidence": "中",
      "comment": "每周聊一两回，多是分享做菜。11 月约了吃火锅，去没去看不出来。",
      "reasons": {"overlap": "约过一次火锅，没有见面后的消息"},
      "evidence": [
        {"time": "2026-11-08T20:16:00+08:00", "message_id": "demo-sample-0132", "note": "对方约你周末吃火锅"}
      ],
      "gaps": ["9 月有几条语音，内容没有记录"]
    }
  ],
  "pending": [{"name": "老许", "reason": "导出文件打不开，需要重新导出"}]
}
```

| 字段 | 说明 |
| --- | --- |
| `generated_at` | 必填。生成报告的日期 |
| `period` | 读过的时段，`end` 填最后包含的那一天 |
| `id` | 必填。用导出文件里的 `metadata.chat_username`，页面靠它把评分和聊天对上。TXT 没有这个字段，写 `name:会话名`，会话名取文件里「会话：」后面的名字，没有就用文件名（不带 .txt）。两个人的文件不能同名 |
| `name` | 必填。有备注名就用备注名 |
| `scores`、`total` | 必填。八项都要有，总分等于八项之和 |
| `confidence` | 必填。高、中、低 |
| `comment` | 必填。两句以内 |
| `reasons` | 每项一句理由 |
| `evidence` | `time` 照抄原消息的时间，`note` 写它说明什么，不要贴大段原文。JSON 里有 `server_id` 的，写进 `message_id`，同一分钟有几条消息时靠它区分。依据来自群聊时，加 `chat`，填那个群的 id |
| `gaps` | 缺了什么材料 |
| `previous_total` | 上期总分，没有就不写 |
| `scored_at` | 这个人的评分时间，和 `generated_at` 不同时才写 |
| `first_message` | 页面保存 TXT 评分时自动写入，用来认人，不用手填 |
| `pending` | 没读完或读不了的联系人，不给分 |

如有稳定标识，给 pending 条目也填上 id，避免和同名联系人混淆。所有标识都用字符串。报告只接受表中列出的字段，不要附加聊天全文。

群聊 JSON 须在 metadata 中写明 chat_type 为 group，或使用明确的群会话标识。时间和消息编号只能核对消息位置。群聊中的对话对象、TXT 的发言人及评分理由是否符合原话仍需人工或获授权的模型复核。

报告里有真实姓名和账号标识，要和聊天记录一样保管。
