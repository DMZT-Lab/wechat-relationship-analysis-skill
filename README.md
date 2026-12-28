# WeChat relationship analysis Skill

一个用于 Windows 微信本地聊天导出与关系分析的 Codex Skill。

它可以把指定会话导出为 TXT 和 JSON，并按统一八维标准分析互动关系。首次运行建立历史基线，后续按消息 ID 增量处理。原始聊天、联系人身份、头像和详细证据留在本机。

## 安装

把本目录安装到 Codex skills 目录，或在 Codex 中引用 `$wechat-relationship-analysis`。

```powershell
scripts/setup.ps1 -WithTests
```

## 使用

```text
使用 $wechat-relationship-analysis，列出名称包含“项目”的微信会话。
```

确认准确会话后，再请求导出最近时间段或全部历史。关系分析需要用户明确授权读取文本上下文。

## 限制

只处理当前 Windows 微信本机可读取的记录。图片、语音、视频和附件可能只有类型或描述，不能宣称导出本体。群聊中的非通讯录成员不建立个人档案。

## 开源范围

仓库只包含通用代码、规则、合成测试和示例。不要提交真实聊天记录、联系人资料、头像、数据库、日志、密钥或个人路径。

## 许可证

见 `LICENSE` 和 `licenses/`。第三方依赖说明见原项目许可证文件。
