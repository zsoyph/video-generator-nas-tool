#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建便携版压缩包
"""

import os
import zipfile

# 定义要包含的文件和目录
sources = [
    'dist/video_generator_app.exe',
    'templates',
    'readme.md'
]

# 目标压缩包路径
target = 'video_generator_portable.zip'

print(f"创建便携版压缩包: {target}")
print("包含的文件和目录:")
for item in sources:
    print(f"- {item}")

try:
    # 创建压缩包
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for item in sources:
            if os.path.isfile(item):
                # 添加文件
                zipf.write(item, os.path.basename(item))
                print(f"添加文件: {item}")
            elif os.path.isdir(item):
                # 添加目录及其内容
                for root, dirs, files in os.walk(item):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, os.getcwd())
                        zipf.write(file_path, arcname)
                        print(f"添加文件: {file_path}")
    
    print(f"\n便携版压缩包创建成功: {target}")
    print(f"文件大小: {os.path.getsize(target) / (1024 * 1024):.2f} MB")
    
except Exception as e:
    print(f"创建压缩包失败: {e}")
