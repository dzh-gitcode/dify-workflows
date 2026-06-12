#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
复制依赖文件到 dify-workflows/dependencies/
排除：.idea、__pycache__、超大字体文件 (>10MB)
"""

import io
import sys

# 设置 UTF-8 输出编码（解决 Windows 中文问题）
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
import shutil
from pathlib import Path

NEW_FOLDER = r"f:\BaiduNetdiskDownload\Dify\可参考的dify工作流模板\一些dify工作流模板中用到的依赖文件"
TARGET_DIR = r"f:\BaiduNetdiskDownload\Dify\dify-workflows\dependencies"

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

EXCLUDE_DIRS = {'.idea', '__pycache__', '.git'}


def should_copy_file(filepath: Path) -> bool:
    """判断是否应该复制文件"""
    # 排除隐藏文件
    if filepath.name.startswith('.'):
        return False
    # 排除编译后的 Python 文件
    if filepath.suffix in {'.pyc', '.pyo'}:
        return False
    # 排除超大文件
    if filepath.stat().st_size > MAX_FILE_SIZE:
        print(f"  跳过超大文件 (>10MB): {filepath.name} ({filepath.stat().st_size / 1024 / 1024:.1f}MB)")
        return False
    return True


def main():
    src = Path(NEW_FOLDER)
    dst = Path(TARGET_DIR)

    if not src.exists():
        print(f"❌ 源目录不存在: {src}")
        return

    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)

    print(f"📂 从 {src} 复制依赖文件到 {dst}")
    print(f"   排除目录: {EXCLUDE_DIRS}")
    print(f"   排除文件大小: > {MAX_FILE_SIZE / 1024 / 1024:.0f}MB")
    print("-" * 60)

    copied_count = 0
    skipped_count = 0

    for item in src.rglob('*'):
        # 计算相对路径
        rel_path = item.relative_to(src)
        rel_str = str(rel_path).replace('\\', '/')

        # 排除不需要的目录
        path_parts = set(rel_path.parts)
        if path_parts & EXCLUDE_DIRS:
            continue

        if item.is_dir():
            # 创建目录
            new_dir = dst / rel_path
            new_dir.mkdir(parents=True, exist_ok=True)
        elif item.is_file() and should_copy_file(item):
            # 复制文件
            new_file = dst / rel_path
            new_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, new_file)
            copied_count += 1
            print(f"  ✓ {rel_str}")
        elif item.is_file():
            skipped_count += 1

    print("-" * 60)
    print(f"✅ 完成！")
    print(f"   复制: {copied_count} 个文件")
    print(f"   跳过: {skipped_count} 个文件")

    # 统计复制后的目录结构
    print("\n📁 复制后的目录结构:")
    for subdir in sorted(dst.iterdir()):
        if subdir.is_dir():
            file_count = sum(1 for _ in subdir.rglob('*') if _.is_file())
            print(f"   {subdir.name}/  [{file_count} 个文件]")


if __name__ == "__main__":
    main()
