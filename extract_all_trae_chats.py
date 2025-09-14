#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Trae 聊天记录提取工具 (Python版本)
从所有Trae工作区数据库中提取聊天记录并生成Markdown文件
"""

import os
import sqlite3
import json
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Tuple
# 新增：命令行与CSV解析
import argparse
import csv

def get_all_workspace_databases() -> List[str]:
    """获取所有Trae工作区数据库路径"""
    trae_paths = [
        os.path.expanduser("~\\AppData\\Roaming\\Trae\\User\\workspaceStorage"),
        os.path.expanduser("~\\AppData\\Roaming\\Trae CN\\User\\workspaceStorage")
    ]
    
    databases = []
    for trae_path in trae_paths:
        if os.path.exists(trae_path):
            for workspace_dir in os.listdir(trae_path):
                workspace_path = os.path.join(trae_path, workspace_dir)
                if os.path.isdir(workspace_path):
                    db_path = os.path.join(workspace_path, "state.vscdb")
                    if os.path.exists(db_path):
                        databases.append(db_path)
    
    return databases

# 新增：从 EFU/CSV 文件中获取 Trae 的数据库路径
def get_databases_from_efu(efu_path: str) -> List[str]:
    """从 chat_history.efu/CSV 中筛选 Trae 的 state.vscdb 路径"""
    results: List[str] = []
    if not os.path.exists(efu_path):
        print(f"EFU 文件不存在: {efu_path}")
        return results
    try:
        # 兼容带 BOM 的 UTF-8
        with open(efu_path, 'r', encoding='utf-8-sig', newline='') as f:
            reader = csv.reader(f)
            # 读取表头并确定 Filename 列索引
            header = next(reader, None)
            filename_idx = 0
            if header:
                lowered = [h.strip().lower() for h in header]
                if 'filename' in lowered:
                    filename_idx = lowered.index('filename')
                elif 'path' in lowered:
                    filename_idx = lowered.index('path')
                else:
                    # 如果表头不包含常见列名，则将表头作为第一条数据重新读取
                    f.seek(0)
                    reader = csv.reader(f)
            # 遍历数据行
            for row in reader:
                if not row:
                    continue
                # 防御：行长度不足
                if filename_idx >= len(row):
                    continue
                raw_path = row[filename_idx].strip().strip('"')
                if not raw_path:
                    continue
                norm = os.path.normpath(raw_path)
                low = norm.lower()
                if (low.endswith('state.vscdb') and 
                    ('\\trae\\user\\workspacestorage\\' in low or '\\trae cn\\user\\workspacestorage\\' in low)):
                    if os.path.exists(norm):
                        results.append(norm)
        return results
    except Exception as e:
        print(f"读取 EFU 文件失败 {efu_path}: {e}")
        return []

def parse_single_database(db_path: str) -> Tuple[List[Dict], int]:
    """解析单个数据库文件"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 查询聊天相关数据
        query = """
        SELECT key, value FROM ItemTable 
        WHERE key LIKE ? OR key LIKE ? OR key LIKE ? OR key LIKE ?
        """
        
        cursor.execute(query, [
            '%chat%',
            '%message%', 
            '%icube-ai-agent-storage%',
            '%memento/icube-ai-agent-storage%'
        ])
        
        rows = cursor.fetchall()
        conn.close()
        
        chat_sessions = []
        total_messages = 0
        
        for key, value in rows:
            if key.startswith('memento/icube-ai-agent-storage'):
                try:
                    data = json.loads(value)
                    if isinstance(data, dict) and 'list' in data:
                        for item in data['list']:
                            if isinstance(item, dict) and 'messages' in item:
                                messages = item.get('messages', [])
                                if messages:
                                    session_data = {
                                        'workspace_id': os.path.basename(os.path.dirname(db_path)),
                                        'session_id': item.get('sessionId', 'unknown'),
                                        'title': item.get('title', '未命名会话'),
                                        'created_at': item.get('createdAt', ''),
                                        'updated_at': item.get('updatedAt', ''),
                                        'messages': messages
                                    }
                                    chat_sessions.append(session_data)
                                    total_messages += len(messages)
                except (json.JSONDecodeError, KeyError) as e:
                    print(f"解析数据时出错 {key}: {e}")
                    continue
        
        return chat_sessions, total_messages
        
    except Exception as e:
        print(f"解析数据库失败 {db_path}: {e}")
        return [], 0

def sanitize_filename(filename: str, max_length: int = 120) -> str:
    """清理文件名中的非法字符，兼容 Windows 限制，并限制长度
    - 移除/替换非法字符：<>:"/\\|?* 和控制字符(\x00-\x1F)
    - 折叠所有空白字符(含换行/制表)为下划线
    - 去除首尾空白与结尾的点/空格
    - 避免保留字 (CON, PRN, AUX, NUL, COM1..9, LPT1..9)
    - 限制最大长度，避免超过路径长度限制
    """
    if not isinstance(filename, str):
        filename = str(filename)
    # 替换非法字符与控制字符
    name = re.sub(r'[<>:"/\\|?*\x00-\x1F]', '_', filename)
    # 折叠所有空白为下划线（包含空格、\t、\r、\n 等）
    name = re.sub(r'\s+', '_', name).strip('_')
    # 剪裁长度
    if len(name) > max_length:
        name = name[:max_length]
    # 去除尾部的点或空格
    name = name.rstrip('. ')
    # 避免特殊名称和空名称
    if not name:
        name = '未命名'
    reserved = {
        'CON', 'PRN', 'AUX', 'NUL',
        'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
        'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
    }
    if name.upper() in reserved or name in {'.', '..'}:
        name = f'_{name}_'
    return name


def extract_message_text(message: Dict[str, Any]) -> str:
    """尽可能从多种结构中提取消息文本内容"""
    # 1) 直接文本字段
    for key in ("text", "content", "message", "value"):
        val = message.get(key)
        if isinstance(val, str) and val.strip():
            return val

    # 2) content 为列表（多模态/分片）
    content = message.get("content")
    parts: List[str] = []
    if isinstance(content, list):
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                # 常见形态：{"type": "text", "text": "..."}
                if isinstance(item.get("text"), str):
                    parts.append(item.get("text", ""))
                elif isinstance(item.get("content"), str):
                    parts.append(item.get("content", ""))
                elif isinstance(item.get("value"), str):
                    parts.append(item.get("value", ""))
                # 部分工具调用/函数结果中，可能嵌套在 data/args/results 等
                elif isinstance(item.get("data"), dict):
                    data = item["data"]
                    for k in ("text", "content", "value", "output", "result", "markdown", "md"):
                        v = data.get(k)
                        if isinstance(v, str) and v.strip():
                            parts.append(v)
                            break
                # 兼容 item 内的 parts 嵌套
                nested_parts = item.get("parts")
                if isinstance(nested_parts, list):
                    for p in nested_parts:
                        if isinstance(p, str):
                            parts.append(p)
                        elif isinstance(p, dict):
                            for k in ("text", "content", "value", "markdown", "md"):
                                pv = p.get(k)
                                if isinstance(pv, str) and pv.strip():
                                    parts.append(pv)
        if parts:
            # 去重保持顺序
            seen = set()
            uniq = []
            for p in parts:
                if not isinstance(p, str):
                    continue
                ps = p.strip()
                if ps and ps not in seen:
                    seen.add(ps)
                    uniq.append(ps)
            if uniq:
                return "\n\n".join(uniq)

    # 3) 其它常见字段（字符串）
    for key in ("args", "result", "output", "markdown", "md"):
        val = message.get(key)
        if isinstance(val, str) and val.strip():
            return val

    # 4) 深度遍历提取（兼容 blocks/children/parts 等复杂结构）
    TEXT_KEYS = {"text", "content", "value", "markdown", "md", "message", "output", "result", "delta"}
    SKIP_KEYS = {"role", "timestamp", "time", "date", "id", "sessionId", "createdAt", "updatedAt", "from", "speaker", "type"}

    def gather_strings(obj: Any, bucket: List[str]):
        if isinstance(obj, str):
            s = obj.strip()
            if s:
                bucket.append(s)
            return
        if isinstance(obj, list):
            for it in obj:
                gather_strings(it, bucket)
            return
        if isinstance(obj, dict):
            # Slate/富文本：children
            if "children" in obj and isinstance(obj["children"], list):
                gather_strings(obj["children"], bucket)
            # 常见分块：blocks/parts/segments
            for key in ("blocks", "parts", "segments", "items"):
                if key in obj and isinstance(obj[key], list):
                    gather_strings(obj[key], bucket)
            # 抽取文本字段
            for k, v in obj.items():
                if k in SKIP_KEYS:
                    continue
                if k in TEXT_KEYS and isinstance(v, str):
                    s = v.strip()
                    if s:
                        bucket.append(s)
                elif isinstance(v, (dict, list)):
                    gather_strings(v, bucket)
            return

    bucket: List[str] = []
    gather_strings(message, bucket)
    if bucket:
        # 去重保持顺序，过滤非常短的碎片（例如只有括号或单个符号）
        seen2 = set()
        merged: List[str] = []
        for s in bucket:
            if not isinstance(s, str):
                continue
            ss = s.strip()
            if not ss or len(ss) < 2:
                continue
            if ss in seen2:
                continue
            seen2.add(ss)
            merged.append(ss)
        if merged:
            return "\n\n".join(merged)

    # 5) 兜底为空字符串
    return ""

def generate_markdown_file(session: Dict[str, Any], output_dir: str) -> str:
    """生成单个会话的Markdown文件"""
    workspace_id = session['workspace_id']
    session_id = session['session_id']
    title = session['title']
    
    # 新增：为每个工作区创建独立文件夹
    workspace_folder = os.path.join(output_dir, sanitize_filename(workspace_id))
    os.makedirs(workspace_folder, exist_ok=True)
    
    # 按标题命名（不再使用 id），并确保文件名可用且不冲突
    sanitized_title = sanitize_filename(title).strip() or '未命名会话'
    filename = f"{sanitized_title}.md"
    filepath = os.path.join(workspace_folder, filename)
    if os.path.exists(filepath):
        base = sanitized_title
        idx = 1
        while os.path.exists(filepath):
            filename = f"{base}_{idx}.md"
            filepath = os.path.join(workspace_folder, filename)
            idx += 1
    
    # 生成Markdown内容
    content = f"""# Trae 聊天会话

**会话ID**: {session_id}
**工作区ID**: {workspace_id}
**标题**: {title}
**创建时间**: {session.get('created_at', 'N/A')}
**更新时间**: {session.get('updated_at', 'N/A')}

---

"""
    
    messages = session.get('messages', [])
    for i, message in enumerate(messages, 1):
        role = message.get('role') or message.get('from') or message.get('speaker') or 'unknown'
        text = extract_message_text(message)
        timestamp = (
            message.get('timestamp')
            or message.get('createdAt')
            or message.get('time')
            or message.get('date')
            or ''
        )
        
        # 格式化时间戳
        if timestamp:
            try:
                # 大概率为毫秒时间戳
                ts = float(timestamp)
                if ts > 1e12:
                    ts = ts / 1000.0
                dt = datetime.fromtimestamp(ts)
                formatted_time = dt.strftime('%Y-%m-%d %H:%M:%S')
            except Exception:
                formatted_time = str(timestamp)
        else:
            formatted_time = 'N/A'
        
        content += f"""## 消息 {i}

**角色**: {role}
**时间**: {formatted_time}

{text}

---

"""
    
    # 写入文件
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return filepath

def main():
    """主函数"""
    # 新增：命令行参数
    parser = argparse.ArgumentParser(description='Trae 聊天记录提取工具')
    parser.add_argument('--efu', type=str, default=None, help='包含候选数据库路径的 EFU/CSV 文件 (首列为文件路径)')
    args = parser.parse_args()

    print("开始扫描Trae工作区数据库...")
    
    # 获取所有数据库（优先从 EFU 文件筛选）
    databases: List[str] = []
    if args.efu:
        print(f"从 EFU 文件中筛选 Trae 数据库: {args.efu}")
        databases = get_databases_from_efu(args.efu)
        print(f"从 EFU 文件筛选到 {len(databases)} 个 Trae 数据库")
        if not databases:
            print("EFU 未筛选到任何 Trae 数据库，回退为扫描本机 Trae 工作区目录。")
            databases = get_all_workspace_databases()
    else:
        databases = get_all_workspace_databases()

    print(f"找到 {len(databases)} 个工作区数据库")
    
    # 创建输出目录
    output_dir = "trae_all_chats"
    os.makedirs(output_dir, exist_ok=True)
    
    # 统计信息
    total_sessions = 0
    total_messages = 0
    processed_workspaces = 0
    workspace_stats = []
    
    # 处理每个数据库
    for db_path in databases:
        workspace_id = os.path.basename(os.path.dirname(db_path))
        db_size = os.path.getsize(db_path)
        
        print(f"处理工作区: {workspace_id} (大小: {db_size} 字节)")
        
        sessions, messages_count = parse_single_database(db_path)
        
        if sessions:
            processed_workspaces += 1
            
            # 生成Markdown文件
            for session in sessions:
                generate_markdown_file(session, output_dir)
            
            total_sessions += len(sessions)
            total_messages += messages_count
            
            workspace_stats.append({
                'workspace_id': workspace_id,
                'db_size': db_size,
                'sessions': len(sessions),
                'messages': messages_count
            })
            
            print(f"  提取到 {len(sessions)} 个会话，{messages_count} 条消息")
        else:
            print(f"  未找到聊天数据")
    
    # 生成汇总报告
    report_content = f"""# Trae 聊天记录提取报告

**扫描时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**扫描的工作区数量**: {len(databases)}
**包含聊天数据的工作区**: {processed_workspaces}
**提取的聊天会话总数**: {total_sessions}
**消息总数**: {total_messages}

## 详细统计

| 工作区ID | 数据库大小(字节) | 会话数 | 消息数 |
|----------|------------------|--------|--------|
"""
    
    for stat in workspace_stats:
        report_content += f"| {stat['workspace_id']} | {stat['db_size']:,} | {stat['sessions']} | {stat['messages']} |\n"
    
    # 写入报告
    with open('trae_extraction_report.md', 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    print(f"\n提取完成!")
    print(f"- 处理了 {len(databases)} 个工作区")
    print(f"- 从 {processed_workspaces} 个工作区提取了 {total_sessions} 个聊天会话")
    print(f"- 生成了 {total_sessions} 个Markdown文件")
    print(f"- 详细报告保存到: trae_extraction_report.md")

if __name__ == "__main__":
    main()