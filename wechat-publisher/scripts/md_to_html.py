#!/usr/bin/env python3
"""
修复版的Markdown到微信公众号HTML转换
解决列表显示问题：使用微信公众号兼容的列表格式
"""

import re
import json
import sys
from pathlib import Path

# 微信公众号安全的内联样式
STYLES = {
    "body": "font-family: -apple-system, 'PingFang SC', 'Microsoft YaHei', sans-serif; font-size: 17px; line-height: 1.8; color: #333; padding: 0 16px; max-width: 100%; box-sizing: border-box;",
    "h1": "font-size: 24px; font-weight: bold; color: #1a1a1a; margin: 24px 0 12px; line-height: 1.4;",
    "h2": "font-size: 20px; font-weight: bold; color: #1a1a1a; margin: 20px 0 10px; border-left: 4px solid #07C160; padding-left: 10px;",
    "h3": "font-size: 18px; font-weight: bold; color: #333; margin: 16px 0 8px;",
    "p": "margin: 12px 0; line-height: 1.8;",
    "p_list": "margin: 12px 0; line-height: 1.8; padding-left: 24px;",  # 列表专用样式
    "blockquote": "border-left: 4px solid #07C160; margin: 16px 0; padding: 8px 16px; background: #f9f9f9; color: #666;",
    "strong": "font-weight: bold; color: #1a1a1a;",
    "em": "font-style: italic;",
    "hr": "border: none; border-top: 1px solid #eee; margin: 24px 0;",
    "img": "max-width: 100%; height: auto; display: block; margin: 16px auto;",
    "code": "background: #f4f4f4; padding: 2px 6px; border-radius: 3px; font-size: 14px; font-family: monospace;",
}

def inline(text):
    """处理内联格式：加粗、斜体、代码、链接、图像"""
    # 图像 - 必须在链接之前处理
    text = re.sub(r'!\[(.*?)\]\((.*?)\)', rf'<img src="\2" alt="\1" style="{STYLES["img"]}">', text)
    # 加粗
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong style="font-weight: bold; color: #1a1a1a;">\1</strong>', text)
    text = re.sub(r'__(.+?)__', r'<strong style="font-weight: bold; color: #1a1a1a;">\1</strong>', text)
    # 斜体
    text = re.sub(r'\*(.+?)\*', r'<em style="font-style: italic;">\1</em>', text)
    # 行内代码
    text = re.sub(r'`(.+?)`', r'<code style="background: #f4f4f4; padding: 2px 6px; border-radius: 3px; font-size: 14px; font-family: monospace;">\1</code>', text)
    # 链接
    text = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2">\1</a>', text)
    return text

def convert_markdown_to_wechat(md_text):
    """将Markdown转换为微信公众号兼容的HTML"""
    lines = md_text.split('\n')
    html_lines = []
    
    in_list = False  # 是否在列表中
    list_type = None  # 'ol' 或 'ul'
    list_items = []  # 收集列表项
    list_counter = 1  # 有序列表计数器
    in_blockquote = False
    in_codeblock = False
    code_lines = []
    
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        # 处理代码块
        if stripped.startswith("```"):
            if not in_codeblock:
                # 开始代码块
                in_codeblock = True
                code_lines = []
                # 如果之前有列表，先渲染
                if in_list:
                    html_lines.append(render_wechat_list(list_type, list_items, list_counter))
                    in_list = False
                    list_items = []
                    list_counter = 1
                if in_blockquote:
                    html_lines.append('</blockquote>')
                    in_blockquote = False
            else:
                # 结束代码块
                in_codeblock = False
                code_content = '\n'.join(code_lines)
                html_lines.append(f'<pre style="background: #f4f4f4; padding: 12px; border-radius: 4px; overflow-x: auto;"><code style="font-family: monospace; font-size: 14px;">{code_content}</code></pre>')
            i += 1
            continue
            
        if in_codeblock:
            code_lines.append(line)
            i += 1
            continue
            
        # 处理空行
        if not stripped:
            # 空行表示段落分隔
            if in_list:
                html_lines.append(render_wechat_list(list_type, list_items, list_counter))
                in_list = False
                list_items = []
                list_counter = 1
            if in_blockquote:
                html_lines.append('</blockquote>')
                in_blockquote = False
            i += 1
            continue
            
        # 处理标题
        m = re.match(r'^(#{1,4})\s+(.+)', stripped)
        if m:
            level = len(m.group(1))
            content = m.group(2)
            tag = f'h{level}'
            style = STYLES.get(tag, STYLES['h3'])
            
            # 如果之前有列表，先渲染
            if in_list:
                html_lines.append(render_wechat_list(list_type, list_items, list_counter))
                in_list = False
                list_items = []
                list_counter = 1
            if in_blockquote:
                html_lines.append('</blockquote>')
                in_blockquote = False
                
            html_lines.append(f'<{tag} style="{style}">{content}</{tag}>')
            i += 1
            continue
            
        # 处理引用
        if stripped.startswith('> '):
            if not in_blockquote:
                html_lines.append(f'<blockquote style="{STYLES["blockquote"]}">')
                in_blockquote = True
            content = stripped[2:]
            html_lines.append(f'<p style="{STYLES["p"]}">{inline(content)}</p>')
            i += 1
            continue
            
        # 处理无序列表
        m = re.match(r'^[-*+]\s+(.+)', stripped)
        if m:
            content = m.group(1)
            if not in_list or list_type != 'ul':
                # 如果之前有不同类型的列表，先渲染
                if in_list:
                    html_lines.append(render_wechat_list(list_type, list_items, list_counter))
                in_list = True
                list_type = 'ul'
                list_items = []
            list_items.append(inline(content))
            i += 1
            continue
            
        # 处理有序列表
        m = re.match(r'^(\d+)\.\s+(.+)', stripped)
        if m:
            content = m.group(2)
            if not in_list or list_type != 'ol':
                # 如果之前有不同类型的列表，先渲染
                if in_list:
                    html_lines.append(render_wechat_list(list_type, list_items, list_counter))
                in_list = True
                list_type = 'ol'
                list_items = []
                list_counter = int(m.group(1))  # 从当前数字开始
            list_items.append(inline(content))
            i += 1
            continue
            
        # 处理普通文本
        # 如果之前有列表，先渲染
        if in_list:
            html_lines.append(render_wechat_list(list_type, list_items, list_counter))
            in_list = False
            list_items = []
            list_counter = 1
        if in_blockquote:
            html_lines.append('</blockquote>')
            in_blockquote = False
            
        html_lines.append(f'<p style="{STYLES["p"]}">{inline(line)}</p>')
        i += 1
    
    # 处理最后未闭合的列表或引用
    if in_list:
        html_lines.append(render_wechat_list(list_type, list_items, list_counter))
    if in_blockquote:
        html_lines.append('</blockquote>')
    
    # 添加外层div
    body_html = '\n'.join(html_lines)
    final_html = f'<div style="{STYLES["body"]}">\n{body_html}\n</div>'
    
    return final_html

def render_wechat_list(list_type, items, start_counter=1):
    """渲染微信公众号兼容的列表格式"""
    if not items:
        return ''
    
    lines = []
    if list_type == 'ol':
        # 有序列表：1. 内容<br>2. 内容<br>...
        for i, item in enumerate(items):
            lines.append(f'{start_counter + i}. {item}')
    else:
        # 无序列表：• 内容<br>• 内容<br>...
        for item in items:
            lines.append(f'• {item}')
    
    list_html = '<br>\n'.join(lines)
    return f'<p style="{STYLES["p_list"]}">\n{list_html}\n</p>'

def strip_empty_list_items(html: str) -> str:
    """移除空的列表项"""
    # 移除空的列表项
    html = re.sub(r'<p[^>]*>\s*(?:\d+\.\s*|•\s*)<br>\s*</p>', '', html)
    html = re.sub(r'<p[^>]*>\s*(?:\d+\.\s*|•\s*)<br>\s*', '', html)
    return html

def apply_image_map(html: str, image_map: dict) -> str:
    """替换本地图片为微信公众号CDN URL"""
    for local_name, wx_url in image_map.items():
        html = html.replace(f'src="{local_name}"', f'src="{wx_url}"')
        html = re.sub(
            rf'src="[^"]*{re.escape(local_name)}"',
            f'src="{wx_url}"',
            html
        )
    return html

def convert(md_path: str, image_map_path: str = None) -> str:
    """主转换函数"""
    md_text = Path(md_path).read_text(encoding="utf-8")
    
    # 移除Markdown frontmatter
    md_text = re.sub(r'^---\n.*?\n---\n', '', md_text, flags=re.DOTALL)
    
    # 转换
    html = convert_markdown_to_wechat(md_text)
    
    # 应用图片映射
    if image_map_path:
        image_map = json.loads(Path(image_map_path).read_text())
        html = apply_image_map(html, image_map)
    
    # 移除空的列表项
    html = strip_empty_list_items(html)
    
    return html

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 md_to_html.py article.md [--image-map images.json]", file=sys.stderr)
        sys.exit(1)
    
    md_path = sys.argv[1]
    image_map_path = None
    if "--image-map" in sys.argv:
        idx = sys.argv.index("--image-map")
        if idx + 1 < len(sys.argv):
            image_map_path = sys.argv[idx + 1]
    
    print(convert(md_path, image_map_path))