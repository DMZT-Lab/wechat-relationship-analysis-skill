# 增量更新

第一次分析完，在私人目录里存一份 `progress.json`，下次从这里接着读。

```json
{
  "account": "账号标识的哈希",
  "cutoff": "2026-12-21T00:00:00+08:00",
  "chats": {
    "demo-orange": {"last_message_id": "demo-orange-0045", "message_count": 45, "status": "done"}
  },
  "failed": [{"chat": "会话标识", "range": "没读成的时段", "reason": "原因"}]
}
```

## 每次更新

1. 核对账号，再读每个会话 `last_message_id` 之后的消息，用消息 ID 去重。旧消息有补录或改动，或者上次把两个人弄混了，就重读受影响的那段时间。
2. 只给有新证据或修订的人重新评分。没有新证据时，保留上次的分项、总分和评分日期（`scored_at`）。可另列最近 28 天的活动变化及距离上次联系的天数。
3. 上期总分写进 `previous_total`，新报告另存一份，不覆盖旧的。
4. 报告通过检查后，再更新 `progress.json`。中途失败就保留原来的位置，把没读成的时段记到 `failed`，下次补上。
