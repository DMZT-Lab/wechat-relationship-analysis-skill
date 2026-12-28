# WeChat relationship analysis Skill

> 在本机导出微信聊天记录，按统一标准整理互动关系。适合需要可复核、可增量更新、重视隐私的个人工作流。

![Windows](https://img.shields.io/badge/Windows-WeChat%204.x-2f6f58?style=flat-square)
![TXT%20%2B%20JSON](https://img.shields.io/badge/export-TXT%20%2B%20JSON-4b7bec?style=flat-square)
![Privacy](https://img.shields.io/badge/data-local%20by%20default-e67e22?style=flat-square)

## 这是什么

这是一个 Codex Skill。它把指定的微信好友或群聊导出为 TXT 和 JSON，再用八个可解释维度分析互动关系。

**首次运行建立历史基线，后续只处理新增消息。** 原始聊天、联系人身份、头像和详细证据默认留在本机。

## 安装

把本目录安装到 Codex skills 目录，或在 Codex 中引用 `$wechat-relationship-analysis`。

```powershell
scripts/setup.ps1 -WithTests
```

需要 Python 3.11 或更高版本。安装脚本使用隔离虚拟环境，并从 `requirements.txt` 安装依赖。

## 使用

```text
使用 $wechat-relationship-analysis，列出名称包含“项目”的微信会话。
```

确认准确会话后，再请求导出最近时间段或全部历史。关系分析需要用户明确授权读取文本上下文。

## 能做什么

- 按准确会话 ID、备注或昵称选择会话
- 导出 TXT 和 JSON，保留时间、发言人、正文、引用和会话标识
- 首次全量导出，后续按稳定消息 ID 增量更新
- 将可明确归属的群聊互动纳入联系人分析
- 区分互动强度、近期活跃、稳定性、双向性、情感温度、关系深度、生活交集和特殊关系
- 保留评分依据、置信度、历史版本和数据缺口

## 隐私和限制

只处理当前 Windows 微信本机可读取的记录。图片、语音、视频和附件可能只有类型或描述，不能宣称导出本体。群聊中的非通讯录成员不建立个人档案。

公开仓库不包含任何真实联系人、聊天正文、微信号、手机号、头像、数据库、密钥、导出结果、日志或个人路径。发布前请运行 `python scripts/public_audit.py`，并人工检查 Git diff。

密钥读取辅助程序只允许在用户明确授权的本机环境中使用。它不会上传或持久化 passphrase，主流程不会发送微信消息，也不会修改微信数据库。

## 开源范围

仓库只包含通用代码、规则、合成测试和示例。不要提交真实聊天记录、联系人资料、头像、数据库、日志、密钥或个人路径。

## 许可证

见 `LICENSE` 和 `licenses/`。第三方依赖说明见原项目许可证文件。
