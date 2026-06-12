"""
Dify 工作流敏感信息扫描脚本

扫描所有 .yml 文件，查找潜在的 API Key 和敏感信息
使用方法:
  python scripts/sanitize_check.py           # 仅扫描
  python scripts/sanitize_check.py --clean   # 扫描并清理
"""

import os
import re
import sys
from pathlib import Path

# 常见 API Key 模式
API_KEY_PATTERNS = [
    (re.compile(r'sk-[A-Za-z0-9]{20,}'), 'OpenAI API Key'),
    (re.compile(r'APIKey["\']?\s*[:=]\s*["\']?([A-Za-z0-9]{20,})'), 'API Key'),
    (re.compile(r'api[_-]?key["\']?\s*[:=]\s*["\']?([A-Za-z0-9_-]{20,})', re.IGNORECASE), 'API Key'),
    (re.compile(r'secret["\']?\s*[:=]\s*["\']?([A-Za-z0-9_-]{16,})', re.IGNORECASE), 'Secret Key'),
    (re.compile(r'token["\']?\s*[:=]\s*["\']?([A-Za-z0-9_-]{16,})', re.IGNORECASE), 'Token'),
    (re.compile(r'ak-[A-Za-z0-9]{20,}'), '可能的 Access Key'),
    (re.compile(r'Bearer\s+[A-Za-z0-9_-]{20,}'), 'Bearer Token'),
]

# YAML 中的环境变量部分包含 value 字段
ENV_VALUE_PATTERN = re.compile(
    r'name:\s*([\'"]?\w+[\'"]?)\s*\n\s*value:\s*([\'"]?[^\n\'"]+[\'"]?)',
    re.MULTILINE
)

def scan_file(file_path):
    """扫描单个文件"""
    issues = []

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        return [(f'读取错误: {e}')]

    lines = content.split('\n')

    # 检查 API Key 模式
    for line_num, line in enumerate(lines, 1):
        for pattern, desc in API_KEY_PATTERNS:
            match = pattern.search(line)
            if match:
                matched_text = match.group(0)[:50]  # 截断显示
                issues.append(f'  第 {line_num} 行: [{desc}] {matched_text}...')

    # 检查环境变量中的 value 字段
    for match in ENV_VALUE_PATTERN.finditer(content):
        var_name = match.group(1).strip('"\'')
        var_value = match.group(2).strip().strip('"\'')

        # 检查是否为真实密钥（长度、格式
        if len(var_value) > 10 and re.match(r'^[A-Za-z0-9_-]{10,}$', var_value):
            # 找到匹配的行号
            match_start = match.start()
            line_num = content[:match_start].count('\n') + 1
            truncated_value = var_value[:20] + '...' if len(var_value) > 20 else var_value
            issues.append(f'  第 {line_num} 行: [环境变量] {var_name} = {truncated_value}')

    return issues

def scan_directory(base_dir):
    """扫描目录中的所有文件"""
    print(f"扫描目录: {base_dir}\n")

    categories = sorted([d for d in os.listdir(base_dir)
                       if os.path.isdir(os.path.join(base_dir, d)) and d.startswith('0')])

    total_issues = 0
    files_with_issues = 0

    for cat in categories:
        cat_path = os.path.join(base_dir, cat)
        files = sorted([f for f in os.listdir(cat_path) if f.endswith('.yml')])

        for f in files:
            file_path = os.path.join(cat_path, f)
            issues = scan_file(file_path)

            if issues:
                print(f"📄 {cat}/{f}")
                for issue in issues:
                    print(issue)
                print()
                files_with_issues += 1
                total_issues += len(issues)

    return total_issues, files_with_issues

def clean_file(file_path, dry_run=True):
    """清理单个文件中的敏感信息"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        return False, f'读取错误: {e}'

    original_content = content

    # 清理常见的 API Key 模式
    for pattern, desc in API_KEY_PATTERNS:
        def replace_func(m):
            matched = m.group(0)
            # 保留前缀，替换中间部分
            if matched.startswith('sk-'):
                return 'sk-YOUR-API-KEY-HERE'
            return 'YOUR-KEY-HERE'

        content = pattern.sub(replace_func, content)

    # 清理环境变量中的 value
    def replace_env_value(m):
        full_match = m.group(0)
        name_part = m.group(1)
        # 保留 name，替换 value
        lines = full_match.split('\n')
        if len(lines) >= 2:
            indent = len(lines[1]) - len(lines[1].lstrip())
            lines[1] = ' ' * indent + 'value: YOUR-VALUE-HERE'
        return '\n'.join(lines)

    content = ENV_VALUE_PATTERN.sub(replace_env_value, content)

    if content != original_content:
        if dry_run:
            return True, f'[DRY RUN] 发现可清理内容'
        else:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True, '已清理'
    return False, '无敏感信息'

def clean_directory(base_dir, dry_run=True):
    """清理目录中的所有文件"""
    print(f"清理目录: {base_dir}")
    print(f"模式: {'仅扫描' if dry_run else '实际清理'}\n")

    categories = sorted([d for d in os.listdir(base_dir)
                       if os.path.isdir(os.path.join(base_dir, d)) and d.startswith('0')])

    cleaned_files = 0
    total_files = 0

    for cat in categories:
        cat_path = os.path.join(base_dir, cat)
        files = sorted([f for f in os.listdir(cat_path) if f.endswith('.yml')])

        for f in files:
            file_path = os.path.join(cat_path, f)
            total_files += 1
            cleaned, status = clean_file(file_path, dry_run=dry_run)

            if cleaned:
                print(f"✓ {cat}/{f} - {status}")
                cleaned_files += 1

    print(f"\n总计: 检查了 {total_files} 个文件，清理了 {cleaned_files} 个文件")
    return cleaned_files

if __name__ == '__main__':
    base_dir = str(Path(__file__).parent.parent)

    if '--clean' in sys.argv:
        print("=" * 60)
        print("敏感信息清理模式")
        print("=" * 60)

        dry_run = '--dry-run' in sys.argv or '--dryrun' in sys.argv
        if not dry_run:
            confirm = input("\n确认要清理所有文件中的敏感信息吗？(y/N): ")
            if confirm.lower() != 'y':
                print("已取消")
                sys.exit(0)

        clean_directory(base_dir, dry_run=dry_run)
    else:
        print("=" * 60)
        print("敏感信息扫描模式")
        print("=" * 60)
        total_issues, files_with_issues = scan_directory(base_dir)
        print(f"\n总计: {files_with_issues} 个文件包含 {total_issues} 处潜在敏感信息")
        print(f"提示: 运行 'python scripts/sanitize_check.py --clean --dry-run' 查看要清理的内容")
        print(f"     运行 'python scripts/sanitize_check.py --clean' 实际清理")
