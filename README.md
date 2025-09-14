# Trae 聊天记录导出工具（Python）

一个用于批量从 Trae/Trae CN 的本地工作区数据库（state.vscdb）中提取聊天会话，并生成按工作区分组的 Markdown 文件与汇总报告的脚本。

## 功能特性
- 自动扫描本机 Trae/Trae CN 工作区 storage 目录，收集所有 state.vscdb。
- 支持从 EFU/CSV 文件中预筛选候选数据库路径（如 Everything 导出的列表），并自动回退到本地扫描。
- 解析聊天数据，按“工作区ID/会话标题.md”的目录结构输出。
- 文件名做了严格清理：去除非法字符、折叠空白（换行/制表符）、限制长度、避免 Windows 保留名，防止路径无效导致写入失败。
- 生成汇总报告：trae_extraction_report.md，包含每个工作区的统计信息。

## 环境要求
- 操作系统：Windows（默认扫描路径基于 Windows 用户目录）。
- Python：3.8+（建议 3.10/3.11）。
- 依赖：仅使用标准库（sqlite3、json、argparse、csv 等），无需安装第三方库。

## 目录结构（示例）
```
trae-chat-export-to-markdown/
├─ extract_all_trae_chats.py
├─ trae_extraction_report.md
└─ trae_all_chats/
   ├─ <工作区ID>/
   │  ├─ <会话标题>.md
   │  ├─ <会话标题>_1.md
   │  └─ ...
   └─ ...
```

## 使用方法
1) 基本用法（直接扫描本机 Trae 工作区目录）
```
python extract_all_trae_chats.py
```
2) 使用 EFU/CSV 预筛选（优先从文件筛选到的路径中导出）
```
python extract_all_trae_chats.py --efu "C:\\path\\to\\chat_history.efu"
```
- 脚本会尝试自动识别表头中的 Filename 或 Path 列；若无表头，也会兼容纯路径列表。

执行完成后，将看到类似输出：
```
开始扫描Trae工作区数据库...
找到 8 个工作区数据库
处理工作区: 31ecbedaeac68074add25c0a80b83f06 (大小: 454656 字节)
  提取到 1 个会话，12 条消息
...
提取完成!
- 处理了 8 个工作区
- 从 5 个工作区提取了 6 个聊天会话
- 生成了 6 个Markdown文件
- 详细报告保存到: trae_extraction_report.md
```

## 输出说明
- 会话文件命名：使用“会话标题.md”，若重名自动追加“_1/_2 …”。
- 会话文件内容：包含会话元信息（会话ID、工作区ID、标题、创建/更新时间）以及逐条消息（角色、时间、正文）。
- 时间格式：优先按毫秒时间戳解析（> 1e12 视为毫秒），否则原样写入。
- 图片/多媒体：当前仅尽可能抽取“文本内容”。若图片 URL 在消息正文中（例如 Markdown 的 ![](url)），会原样保留；脚本不会下载或内嵌图片文件。

## 常见问题（FAQ）
1) 为什么有的会话没有导出？
- 可能该数据库没有匹配到聊天数据键（脚本主要匹配 memento/icube-ai-agent-storage 相关键）。如果你使用了不同的存储键，欢迎反馈或自行扩展查询条件。

2) 为什么文件名很长或含有下划线？
- 为了兼容 Windows 文件系统，脚本会：
  - 替换非法字符（<>:"/\|?* 与控制字符），
  - 折叠空白（含换行/制表符）为下划线，
  - 限制最大长度（默认 120），
  - 避免保留名（CON/PRN/AUX/NUL/COM*/LPT*）。

3) 生成的 Markdown 中为什么出现了“# Trae 聊天会话 …”这样的片段嵌套？
- 若你在聊天过程中粘贴过其它会话的导出示例或代码块，脚本会按“原文”保留它们，因此会在正文中出现类似段落。这是正常现象。

## 扩展建议（可选）
- 图片保存：可新增“下载媒体到本地并相对引用”的选项（例如 --save-media），便于离线查看。
- 角色过滤：仅导出 user/assistant 等指定角色。
- 内容清理：自动去除消息中嵌入的重复“导出头片段”，或对超长代码块折叠。

## 开发者指南（简述）
- 入口文件：extract_all_trae_chats.py
- 关键函数：
  - get_all_workspace_databases：扫描本机 Trae 工作区目录。
  - get_databases_from_efu：从 EFU/CSV 文件筛选出有效的 state.vscdb 路径。
  - parse_single_database：读取 SQLite 并解析聊天存储键。
  - extract_message_text：从复杂结构中尽量抽取消息文本。
  - generate_markdown_file：生成单个会话的 Markdown。

如需定制行为（例如新增参数、改名规则、图片下载），欢迎直接修改上述函数或提出需求。