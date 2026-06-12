"""
Dify 工作流去重分析脚本

用于分析和清理重复的工作流文件
使用方法:
  python scripts/deduplicate_workflows.py          # 仅分析
  python scripts/deduplicate_workflows.py --remove # 分析并删除带 _1 后缀的文件
  python scripts/deduplicate_workflows.py --keep-newer # 保留较新的文件（根据文件大小或修改时间
"""

import os
import sys
import shutil
from pathlib import Path

def analyze_duplicates(base_dir=None):
    """分析重复文件"""
    if base_dir is None:
        base_dir = str(Path(__file__).parent.parent)

    print(f"分析目录: {base_dir}\n")

    categories = sorted([d for d in os.listdir(base_dir) 
                       if os.path.isdir(os.path.join(base_dir, d)) and d.startswith('0')])

    total_duplicates = 0
    duplicate_details = []

    for cat in categories:
        cat_path = os.path.join(base_dir, cat)
        files = sorted([f for f in os.listdir(cat_path) if f.endswith('.yml')])
        
        # 查找带 _1 后缀的文件
        dup_files = [f for f in files if '_1' in f]

        if dup_files:
            print(f"=== {cat} ({len(dup_files)} 个重复文件) ===")
            
            for f in dup_files:
                original = f.replace('_1.yml', '.yml')
                orig_path = os.path.join(cat_path, original)
                dup_path = os.path.join(cat_path, f)

                if os.path.exists(orig_path):
                    orig_size = os.path.getsize(orig_path)
                    dup_size = os.path.getsize(dup_path)
                    size_diff = dup_size - orig_size
                    size_diff_pct = (size_diff / orig_size * 100) if orig_size > 0 else 0

                    orig_mtime = os.path.getmtime(orig_path)
                    dup_mtime = os.path.getmtime(dup_path)

                    status = "相同大小" if size_diff == 0 else "不同大小"
                    print(f"  ✓ {original} ({orig_size} bytes ↔ {f} ({dup_size} bytes) [{status}")
                    if size_diff != 0:
                        print(f"      差异: {size_diff:+d} bytes ({size_diff_pct:+.1f}%)")

                    total_duplicates += 1
                    duplicate_details.append((cat, original, f, orig_size, dup_size))
                else:
                    # 如果原文件不存在，可能 _1 可能是文件名的一部分
                    pass

            print()

    return total_duplicates, duplicate_details

def remove_duplicates(base_dir, dry_run=True):
    """删除带 _1 后缀的重复文件"""
    removed_count = 0

    categories = sorted([d for d in os.listdir(base_dir)
                       if os.path.isdir(os.path.join(base_dir, d)) and d.startswith('0')])

    for cat in categories:
        cat_path = os.path.join(base_dir, cat)
        files = sorted([f for f in os.listdir(cat_path) if f.endswith('.yml')])

        for f in files:
            if '_1.yml' in f:
                # 确保存在对应的原始文件
                original = f.replace('_1.yml', '.yml')
                if os.path.exists(os.path.join(cat_path, original)):
                    file_path = os.path.join(cat_path, f)
                    if dry_run:
                        print(f"[DRY RUN] 将删除: {cat}/{f}")
                    else:
                        os.remove(file_path)
                        print(f"已删除: {cat}/{f}")
                    removed_count += 1

    return removed_count

if __name__ == '__main__':
    base_dir = str(Path(__file__).parent.parent)

    if '--remove' in sys.argv:
        print("=" * 60)
        print("去重模式：删除带 _1 后缀的文件")
        print("=" * 60)
        if '--dry-run' in sys.argv:
            removed = remove_duplicates(base_dir, dry_run=True)
            print(f"\n预计删除: {removed} 个文件")
        else:
            confirm = input("\n确认要删除所有带 _1 后缀的文件吗？(y/N): ")
            if confirm.lower() == 'y':
                removed = remove_duplicates(base_dir, dry_run=False)
                print(f"\n已删除: {removed} 个文件")
            else:
                print("已取消")
    else:
        print("=" * 60)
        print("分析模式：检查重复文件")
        print("=" * 60)
        total, details = analyze_duplicates(base_dir)
        print(f"\n总计: {total} 个重复文件组")
        print(f"\n提示: 运行 'python scripts/deduplicate_workflows.py --remove --dry-run' 查看要删除的文件")
        print(f"     运行 'python scripts/deduplicate_workflows.py --remove' 实际删除")
