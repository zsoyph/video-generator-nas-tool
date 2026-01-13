#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频生成器Windows应用程序
用于NAS测试的视频文件生成工具
"""

import os
import shutil
import csv
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import logging
from pathlib import Path
import random
import datetime
import requests
import json
import time

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('video_generator.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class VideoGeneratorApp:
    def __init__(self, root):
        """
        初始化应用程序
        """
        self.root = root
        self.root.title("视频生成器 - NAS测试工具")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # 变量
        self.base_video_path = tk.StringVar()
        self.output_dir = tk.StringVar(value=r"D:\test\fakevideo")
        self.movies_data = []
        self.tv_data = []
        self.is_generating = False
        self.total_files = 0
        self.generated_files = 0
        
        # TMDB API配置
        self.tmdb_api_key = self._get_tmdb_api_key()
        self.tmdb_base_url = "https://api.themoviedb.org/3"
        
        # 创建缓存目录
        self.cache_dir = os.path.join(os.getcwd(), ".tmdb_cache")
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # 创建CSV模板文件夹
        self.templates_dir = os.path.join(os.getcwd(), "templates")
        os.makedirs(self.templates_dir, exist_ok=True)
        
        # 创建主界面
        self.create_main_frame()
        
        # 创建CSV模板
        self.create_csv_templates()
    
    def create_main_frame(self):
        """
        创建主界面
        """
        # 创建标签页
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 基本设置标签页
        self.basic_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.basic_frame, text="基本设置")
        self.create_basic_tab()
        
        # 电影设置标签页
        self.movies_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.movies_frame, text="电影设置")
        self.create_movies_tab()
        
        # 电视剧设置标签页
        self.tv_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.tv_frame, text="电视剧设置")
        self.create_tv_tab()
        
        # 设置标签页
        self.settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.settings_frame, text="设置")
        self.create_settings_tab()
        
        # 日志标签页
        self.log_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.log_frame, text="日志")
        self.create_log_tab()
    
    def create_basic_tab(self):
        """
        创建基本设置标签页
        """
        # 主视频文件选择
        ttk.Label(self.basic_frame, text="主视频文件:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        ttk.Entry(self.basic_frame, textvariable=self.base_video_path, width=60).grid(row=0, column=1, padx=10, pady=10)
        ttk.Button(self.basic_frame, text="浏览", command=self.browse_base_video).grid(row=0, column=2, padx=10, pady=10)
        
        # 输出目录选择
        ttk.Label(self.basic_frame, text="输出目录:").grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
        ttk.Entry(self.basic_frame, textvariable=self.output_dir, width=60).grid(row=1, column=1, padx=10, pady=10)
        ttk.Button(self.basic_frame, text="浏览", command=self.browse_output_dir).grid(row=1, column=2, padx=10, pady=10)
        
        # 模板文件夹链接
        ttk.Label(self.basic_frame, text="CSV模板:").grid(row=2, column=0, padx=10, pady=10, sticky=tk.W)
        ttk.Label(self.basic_frame, text=self.templates_dir, foreground="blue", cursor="hand2").grid(row=2, column=1, padx=10, pady=10, sticky=tk.W)
        ttk.Button(self.basic_frame, text="打开模板文件夹", command=self.open_templates_folder).grid(row=2, column=2, padx=10, pady=10)
        
        # 生成按钮
        self.generate_button = ttk.Button(self.basic_frame, text="开始生成", command=self.start_generation)
        self.generate_button.grid(row=3, column=1, padx=10, pady=20, sticky=tk.E)
        
        # 清理按钮
        ttk.Button(self.basic_frame, text="清理生成的文件", command=self.cleanup_files).grid(row=3, column=2, padx=10, pady=20, sticky=tk.W)
        
        # 编辑现有文件按钮
        ttk.Button(self.basic_frame, text="编辑现有文件", command=self.edit_existing_files).grid(row=4, column=1, padx=10, pady=10, sticky=tk.E)
        
        # 进度条
        ttk.Label(self.basic_frame, text="整体进度:").grid(row=4, column=0, padx=10, pady=10, sticky=tk.W)
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.basic_frame, variable=self.progress_var, maximum=100, length=600)
        self.progress_bar.grid(row=4, column=1, columnspan=2, padx=10, pady=10, sticky=tk.W)
        
        # 状态标签
        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(self.basic_frame, textvariable=self.status_var).grid(row=5, column=0, columnspan=3, padx=10, pady=10, sticky=tk.W)
    
    def create_movies_tab(self):
        """
        创建电影设置标签页
        """
        # 导入CSV按钮
        ttk.Button(self.movies_frame, text="导入电影CSV文件", command=self.import_movies_csv).grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        
        # 自动获取电影清单按钮
        ttk.Button(self.movies_frame, text="自动获取电影清单", command=self.fetch_movies_list).grid(row=0, column=1, padx=10, pady=10, sticky=tk.W)
        
        # 编辑操作按钮
        button_frame = ttk.Frame(self.movies_frame)
        button_frame.grid(row=1, column=0, columnspan=3, padx=10, pady=5, sticky=tk.W)
        
        ttk.Button(button_frame, text="添加电影", command=self.add_movie).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="编辑选中", command=self.edit_selected_movie).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="删除选中", command=self.delete_selected_movie).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="批量删除", command=self.batch_delete_movies).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="清空列表", command=self.clear_movies_list).pack(side=tk.LEFT, padx=5)
        
        # 电影数据列表
        ttk.Label(self.movies_frame, text="电影列表:").grid(row=2, column=0, padx=10, pady=5, sticky=tk.W)
        
        # 创建Treeview替代Listbox，支持复选框
        columns = ("select", "name", "year")
        self.movies_tree = ttk.Treeview(self.movies_frame, columns=columns, show="headings", height=20)
        
        # 配置列
        self.movies_tree.heading("select", text="选择")
        self.movies_tree.heading("name", text="电影名称")
        self.movies_tree.heading("year", text="年份")
        
        self.movies_tree.column("select", width=50, anchor=tk.CENTER)
        self.movies_tree.column("name", width=500, anchor=tk.W)
        self.movies_tree.column("year", width=100, anchor=tk.CENTER)
        
        # 添加交替行颜色和选中行高亮效果
        style = ttk.Style()
        style.configure("Treeview", 
                       background="#f5f5f5",
                       foreground="black",
                       rowheight=25,
                       fieldbackground="#f5f5f5")
        style.configure("Treeview.Heading", 
                       background="#e0e0e0",
                       foreground="black",
                       font=("Arial", 10, "bold"))
        style.map("Treeview", 
                  background=[("selected", "#347083"), ("alternate", "#e8e8e8")],
                  foreground=[("selected", "white")])
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(self.movies_frame, orient=tk.VERTICAL, command=self.movies_tree.yview)
        scrollbar.grid(row=3, column=2, sticky=tk.NS, pady=10)
        self.movies_tree.config(yscrollcommand=scrollbar.set)
        
        # 放置Treeview
        self.movies_tree.grid(row=3, column=0, columnspan=2, padx=10, pady=10, sticky=tk.W)
        
        # 绑定事件
        self.movies_tree.bind('<Double-1>', lambda e: self.edit_selected_movie())
        self.movies_tree.bind('<Button-1>', self.on_movie_tree_click)
        
        # 绑定键盘快捷键
        self.movies_frame.bind('<Delete>', lambda e: self.delete_selected_movie())
        self.movies_frame.bind('<Insert>', lambda e: self.add_movie())
        self.movies_frame.focus_set()
    
    def create_tv_tab(self):
        """
        创建电视剧设置标签页
        """
        # 导入CSV按钮
        ttk.Button(self.tv_frame, text="导入电视剧CSV文件", command=self.import_tv_csv).grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        
        # 自动获取电视剧清单按钮
        ttk.Button(self.tv_frame, text="自动获取电视剧清单", command=self.fetch_tv_list).grid(row=0, column=1, padx=10, pady=10, sticky=tk.W)
        
        # 编辑操作按钮
        button_frame = ttk.Frame(self.tv_frame)
        button_frame.grid(row=1, column=0, columnspan=3, padx=10, pady=5, sticky=tk.W)
        
        ttk.Button(button_frame, text="添加电视剧", command=self.add_tv_show).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="编辑选中", command=self.edit_selected_tv_show).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="删除选中", command=self.delete_selected_tv_show).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="批量删除", command=self.batch_delete_tv_shows).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="清空列表", command=self.clear_tv_list).pack(side=tk.LEFT, padx=5)
        
        # 电视剧数据列表
        ttk.Label(self.tv_frame, text="电视剧列表:").grid(row=2, column=0, padx=10, pady=5, sticky=tk.W)
        
        # 创建Treeview替代Listbox，支持复选框
        columns = ("select", "name", "year", "season", "episodes")
        self.tv_tree = ttk.Treeview(self.tv_frame, columns=columns, show="headings", height=20)
        
        # 配置列
        self.tv_tree.heading("select", text="选择")
        self.tv_tree.heading("name", text="电视剧名称")
        self.tv_tree.heading("year", text="年份")
        self.tv_tree.heading("season", text="季数")
        self.tv_tree.heading("episodes", text="集数")
        
        self.tv_tree.column("select", width=50, anchor=tk.CENTER)
        self.tv_tree.column("name", width=400, anchor=tk.W)
        self.tv_tree.column("year", width=80, anchor=tk.CENTER)
        self.tv_tree.column("season", width=80, anchor=tk.CENTER)
        self.tv_tree.column("episodes", width=80, anchor=tk.CENTER)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(self.tv_frame, orient=tk.VERTICAL, command=self.tv_tree.yview)
        scrollbar.grid(row=3, column=2, sticky=tk.NS, pady=10)
        self.tv_tree.config(yscrollcommand=scrollbar.set)
        
        # 放置Treeview
        self.tv_tree.grid(row=3, column=0, columnspan=2, padx=10, pady=10, sticky=tk.W)
        
        # 绑定事件
        self.tv_tree.bind('<Double-1>', lambda e: self.edit_selected_tv_show())
        self.tv_tree.bind('<Button-1>', self.on_tv_tree_click)
        
        # 绑定键盘快捷键
        self.tv_frame.bind('<Delete>', lambda e: self.delete_selected_tv_show())
        self.tv_frame.bind('<Insert>', lambda e: self.add_tv_show())
        self.tv_frame.focus_set()
    
    def create_log_tab(self):
        """
        创建日志标签页
        """
        # 创建文本框
        self.log_text = tk.Text(self.log_frame, width=80, height=30)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 滚动条
        scrollbar = ttk.Scrollbar(self.log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=10)
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        # 加载日志
        self.load_log_file()
    
    def browse_base_video(self):
        """
        浏览主视频文件
        """
        file_path = filedialog.askopenfilename(
            title="选择主视频文件",
            filetypes=[("视频文件", "*.mp4 *.avi *.mov *.mkv"), ("所有文件", "*.*")]
        )
        if file_path:
            self.base_video_path.set(file_path)
            self.log(f"选择主视频文件: {file_path}")
    
    def browse_output_dir(self):
        """
        浏览输出目录
        """
        dir_path = filedialog.askdirectory(
            title="选择输出目录",
            initialdir=self.output_dir.get()
        )
        if dir_path:
            self.output_dir.set(dir_path)
            self.log(f"选择输出目录: {dir_path}")
    
    def open_templates_folder(self):
        """
        打开模板文件夹
        """
        os.startfile(self.templates_dir)
        self.log(f"打开模板文件夹: {self.templates_dir}")
    
    def create_csv_templates(self):
        """
        创建CSV模板文件
        """
        # 电影模板
        movies_template = os.path.join(self.templates_dir, "movies_template.csv")
        if not os.path.exists(movies_template):
            with open(movies_template, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["影片名", "年份"])
                writer.writerow(["电影1", "2023"])
                writer.writerow(["电影2", "2022"])
        
        # 电视剧模板
        tv_template = os.path.join(self.templates_dir, "tv_template.csv")
        if not os.path.exists(tv_template):
            with open(tv_template, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["电视剧名", "年份", "季序号", "集序号"])
                writer.writerow(["电视剧1", "2023", "1", "10"])
                writer.writerow(["电视剧2", "2022", "2", "8"])
        
        self.log(f"创建CSV模板文件到: {self.templates_dir}")
    
    def import_movies_csv(self):
        """
        导入电影CSV文件
        """
        file_path = filedialog.askopenfilename(
            title="选择电影CSV文件",
            filetypes=[("CSV文件", "*.csv"), ("所有文件", "*.*")],
            initialdir=self.templates_dir
        )
        if not file_path:
            return
        
        try:
            self.movies_data = []
            self.movies_listbox.delete(0, tk.END)
            
            # 尝试不同编码格式
            encodings = ['utf-8', 'gbk', 'utf-16', 'latin-1']
            selected_encoding = None
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        reader = csv.DictReader(f)
                        # 测试读取一行
                        next(reader)
                        # 如果成功，记录编码并退出循环
                        selected_encoding = encoding
                        break
                except UnicodeDecodeError:
                    continue
                except StopIteration:
                    # 文件为空
                    selected_encoding = encoding
                    break
            
            # 读取文件内容
            if selected_encoding:
                with open(file_path, 'r', encoding=selected_encoding) as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        movie_name = row.get("影片名", "")
                        year = row.get("年份", "")
                        if movie_name and year:
                            try:
                                self.movies_data.append((movie_name, int(year)))
                                self.movies_listbox.insert(tk.END, f"{movie_name} ({year})")
                            except ValueError:
                                # 年份格式错误
                                self.log(f"年份格式错误: {year}，跳过此记录")
            else:
                # 尝试使用错误处理模式
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        movie_name = row.get("影片名", "")
                        year = row.get("年份", "")
                        if movie_name and year:
                            try:
                                self.movies_data.append((movie_name, int(year)))
                                self.movies_listbox.insert(tk.END, f"{movie_name} ({year})")
                            except ValueError:
                                # 年份格式错误
                                self.log(f"年份格式错误: {year}，跳过此记录")
            
            if not self.movies_data:
                self.log(f"CSV文件中没有有效的电影数据: {file_path}")
                messagebox.showwarning("警告", "CSV文件中没有有效的电影数据")
                return
            
            self.log(f"成功导入电影CSV文件: {file_path}, 共 {len(self.movies_data)} 部电影")
            messagebox.showinfo("成功", f"成功导入 {len(self.movies_data)} 部电影")
        except Exception as e:
            error_msg = f"导入电影CSV文件失败: {e}"
            self.log(error_msg)
            messagebox.showerror("错误", f"导入电影CSV文件失败\n\n{error_msg}\n\n请检查文件格式是否正确")
    
    def import_tv_csv(self):
        """
        导入电视剧CSV文件
        """
        file_path = filedialog.askopenfilename(
            title="选择电视剧CSV文件",
            filetypes=[("CSV文件", "*.csv"), ("所有文件", "*.*")],
            initialdir=self.templates_dir
        )
        if not file_path:
            return
        
        try:
            self.tv_data = []
            self.tv_listbox.delete(0, tk.END)
            
            # 尝试不同编码格式
            encodings = ['utf-8', 'gbk', 'utf-16', 'latin-1']
            selected_encoding = None
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        reader = csv.DictReader(f)
                        # 测试读取一行
                        next(reader)
                        # 如果成功，记录编码并退出循环
                        selected_encoding = encoding
                        break
                except UnicodeDecodeError:
                    continue
                except StopIteration:
                    # 文件为空
                    selected_encoding = encoding
                    break
            
            # 读取文件内容
            if selected_encoding:
                with open(file_path, 'r', encoding=selected_encoding) as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        tv_name = row.get("电视剧名", "")
                        year = row.get("年份", "")
                        season = row.get("季序号", "")
                        episodes = row.get("集序号", "")
                        if tv_name and year and season and episodes:
                            try:
                                self.tv_data.append((tv_name, int(year), int(season), int(episodes)))
                                self.tv_listbox.insert(tk.END, f"{tv_name} ({year}) - 第{season}季, {episodes}集")
                            except ValueError:
                                # 数字格式错误
                                self.log(f"数字格式错误: 年份={year}, 季序号={season}, 集序号={episodes}，跳过此记录")
            else:
                # 尝试使用错误处理模式
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        tv_name = row.get("电视剧名", "")
                        year = row.get("年份", "")
                        season = row.get("季序号", "")
                        episodes = row.get("集序号", "")
                        if tv_name and year and season and episodes:
                            try:
                                self.tv_data.append((tv_name, int(year), int(season), int(episodes)))
                                self.tv_listbox.insert(tk.END, f"{tv_name} ({year}) - 第{season}季, {episodes}集")
                            except ValueError:
                                # 数字格式错误
                                self.log(f"数字格式错误: 年份={year}, 季序号={season}, 集序号={episodes}，跳过此记录")
            
            if not self.tv_data:
                self.log(f"CSV文件中没有有效的电视剧数据: {file_path}")
                messagebox.showwarning("警告", "CSV文件中没有有效的电视剧数据")
                return
            
            self.log(f"成功导入电视剧CSV文件: {file_path}, 共 {len(self.tv_data)} 部电视剧")
            messagebox.showinfo("成功", f"成功导入 {len(self.tv_data)} 部电视剧")
        except Exception as e:
            error_msg = f"导入电视剧CSV文件失败: {e}"
            self.log(error_msg)
            messagebox.showerror("错误", f"导入电视剧CSV文件失败\n\n{error_msg}\n\n请检查文件格式是否正确")
    
    def estimate_file_size(self):
        """
        估算文件大小
        """
        if not self.base_video_path.get():
            messagebox.showerror("错误", "请先选择主视频文件")
            return False
        
        if not os.path.exists(self.base_video_path.get()):
            messagebox.showerror("错误", "主视频文件不存在")
            return False
        
        # 计算主视频文件大小
        base_size = os.path.getsize(self.base_video_path.get())
        
        # 检查主视频文件是否为零字节
        if base_size == 0:
            messagebox.showwarning("警告", "主视频文件为零字节，生成的文件也将为零字节")
        
        # 计算总文件数
        total_movies = len(self.movies_data) if self.movies_data else 0  # 没有数据时为0
        total_tv_episodes = 0
        for tv in self.tv_data:
            total_tv_episodes += tv[3]  # 集数
        
        # 只有当没有电影和电视剧数据时才使用默认值
        if not self.movies_data and not self.tv_data:
            total_movies = 200  # 默认200部电影
            total_tv_episodes = 1500  # 默认1500集电视剧
        
        self.total_files = total_movies + total_tv_episodes
        total_size = base_size * self.total_files
        
        # 格式化文件大小
        if total_size > 1024 * 1024 * 1024:
            size_str = f"{total_size / (1024 * 1024 * 1024):.2f} GB"
        elif total_size > 1024 * 1024:
            size_str = f"{total_size / (1024 * 1024):.2f} MB"
        else:
            size_str = f"{total_size / 1024:.2f} KB"
        
        # 显示估算结果
        msg = f"预计生成文件数量: {self.total_files}\n预计总文件大小: {size_str}\n\n是否继续？"
        return messagebox.askyesno("文件大小估算", msg)
    
    def start_generation(self):
        """
        开始生成视频文件
        """
        # 检查主视频文件
        if not self.base_video_path.get():
            messagebox.showerror("错误", "请先选择主视频文件")
            return
        
        if not os.path.exists(self.base_video_path.get()):
            messagebox.showerror("错误", "主视频文件不存在")
            return
        
        # 估算文件大小
        if not self.estimate_file_size():
            return
        
        # 开始生成
        self.is_generating = True
        self.generated_files = 0
        self.status_var.set("开始生成视频文件...")
        self.generate_button.config(state=tk.DISABLED)
        
        # 启动后台线程
        threading.Thread(target=self.generate_files, daemon=True).start()
    
    def generate_files(self):
        """
        生成视频文件
        """
        try:
            base_video = self.base_video_path.get()
            output_dir = self.output_dir.get()
            
            # 检查主视频文件
            if not os.path.exists(base_video):
                error_msg = f"主视频文件不存在: {base_video}"
                self.log(error_msg)
                messagebox.showerror("错误", error_msg)
                self.status_var.set("生成失败")
                return
            
            # 检查输出目录
            if not os.path.exists(output_dir):
                try:
                    os.makedirs(output_dir, exist_ok=True)
                    self.log(f"创建输出目录: {output_dir}")
                except Exception as e:
                    error_msg = f"创建输出目录失败: {e}"
                    self.log(error_msg)
                    messagebox.showerror("错误", error_msg)
                    self.status_var.set("生成失败")
                    return
            
            # 检查主视频文件大小
            base_size = os.path.getsize(base_video)
            if base_size == 0:
                self.log("主视频文件为零字节，生成的文件也将为零字节")
                messagebox.showwarning("警告", "主视频文件为零字节，生成的文件也将为零字节")
            
            # 初始化统计变量
            expected_movies = len(self.movies_data) if self.movies_data else 0
            expected_tv_episodes = 0
            for tv in self.tv_data:
                expected_tv_episodes += tv[3]  # 集数
            
            # 只有当没有电影和电视剧数据时才使用默认值
            if not self.movies_data and not self.tv_data:
                expected_movies = 200  # 默认200部电影
                expected_tv_episodes = 1500  # 默认1500集电视剧
            
            expected_total = expected_movies + expected_tv_episodes
            self.log(f"预期生成文件数量: {expected_total}")
            
            # 初始化报告数据
            success_files = []
            error_files = []
            
            # 生成电影
            if self.movies_data:
                self.log("开始生成电影文件...")
                movies_dir = os.path.join(output_dir, "Movies")
                for name, year in self.movies_data:
                    try:
                        # 清理文件名中的无效字符
                        clean_name = self._clean_filename(name)
                        movie_folder = f"{clean_name}({year})"
                        movie_filename = f"{clean_name}({year}).mp4"
                        movie_path = os.path.join(movies_dir, movie_folder, movie_filename)
                        
                        # 检查文件是否已存在
                        if os.path.exists(movie_path):
                            error_msg = f"文件已存在: {movie_path}"
                            self.log(error_msg)
                            error_files.append((f"{name} ({year})", error_msg))
                            continue
                        
                        # 创建目录
                        os.makedirs(os.path.dirname(movie_path), exist_ok=True)
                        
                        # 复制文件，处理零字节文件
                        try:
                            shutil.copy2(base_video, movie_path)
                            # 验证文件是否创建成功
                            if not os.path.exists(movie_path):
                                error_msg = f"文件创建失败: {movie_path}"
                                self.log(error_msg)
                                error_files.append((f"{name} ({year})", error_msg))
                                continue
                        except Exception as e:
                            # 如果复制失败，尝试创建零字节文件
                            if os.path.getsize(base_video) == 0:
                                try:
                                    open(movie_path, 'w').close()
                                    self.log(f"创建零字节文件成功: {movie_path}")
                                except Exception as e2:
                                    error_msg = f"创建零字节文件失败: {e2}"
                                    self.log(error_msg)
                                    error_files.append((f"{name} ({year})", error_msg))
                                    continue
                            else:
                                error_msg = f"复制文件失败: {e}"
                                self.log(error_msg)
                                error_files.append((f"{name} ({year})", error_msg))
                                continue
                        
                        self.generated_files += 1
                        self.update_progress()
                        self.log(f"生成电影成功: {name} ({year})")
                        success_files.append(f"{name} ({year})")
                    except Exception as e:
                        error_msg = f"生成电影失败: {name} ({year}) - {e}"
                        self.log(error_msg)
                        error_files.append((f"{name} ({year})", str(e)))
            elif not self.tv_data:
                # 只有当没有电视剧数据时才使用默认电影数据
                self.log("使用默认电影数据生成...")
                movies_dir = os.path.join(output_dir, "Movies")
                for i in range(200):  # 默认200部电影
                    try:
                        movie_name = f"默认电影{i+1}"
                        movie_year = 2023
                        # 清理文件名中的无效字符
                        clean_name = self._clean_filename(movie_name)
                        movie_folder = f"{clean_name}({movie_year})"
                        movie_filename = f"{clean_name}({movie_year}).mp4"
                        movie_path = os.path.join(movies_dir, movie_folder, movie_filename)
                        
                        # 检查文件是否已存在
                        if os.path.exists(movie_path):
                            error_msg = f"文件已存在: {movie_path}"
                            self.log(error_msg)
                            error_files.append((f"{movie_name} ({movie_year})", error_msg))
                            continue
                        
                        # 创建目录
                        os.makedirs(os.path.dirname(movie_path), exist_ok=True)
                        
                        # 复制文件，处理零字节文件
                        try:
                            shutil.copy2(base_video, movie_path)
                            # 验证文件是否创建成功
                            if not os.path.exists(movie_path):
                                error_msg = f"文件创建失败: {movie_path}"
                                self.log(error_msg)
                                error_files.append((f"{movie_name} ({movie_year})", error_msg))
                                continue
                        except Exception as e:
                            # 如果复制失败，尝试创建零字节文件
                            if os.path.getsize(base_video) == 0:
                                try:
                                    open(movie_path, 'w').close()
                                    self.log(f"创建零字节文件成功: {movie_path}")
                                except Exception as e2:
                                    error_msg = f"创建零字节文件失败: {e2}"
                                    self.log(error_msg)
                                    error_files.append((f"{movie_name} ({movie_year})", error_msg))
                                    continue
                            else:
                                error_msg = f"复制文件失败: {e}"
                                self.log(error_msg)
                                error_files.append((f"{movie_name} ({movie_year})", error_msg))
                                continue
                        
                        self.generated_files += 1
                        self.update_progress()
                        success_files.append(f"{movie_name} ({movie_year})")
                        if i % 20 == 0:
                            self.log(f"生成电影中... {i+1}/200")
                    except Exception as e:
                        error_msg = f"生成默认电影失败: {e}"
                        self.log(error_msg)
                        error_files.append((f"默认电影{i+1}", str(e)))
            
            # 生成电视剧
            if self.tv_data:
                self.log("开始生成电视剧文件...")
                tvs_dir = os.path.join(output_dir, "TVs")
                
                for name, year, season, episodes in self.tv_data:
                    try:
                        # 清理文件名中的无效字符
                        clean_name = self._clean_filename(name)
                        show_folder = f"{clean_name}({year})"
                        season_folder = f"Season {season:02d}"
                        season_path = os.path.join(tvs_dir, show_folder, season_folder)
                        
                        for episode_num in range(1, episodes + 1):
                            # 使用严格的文件命名格式：电视剧名.S%季序号E%集序号
                            episode_filename = f"{clean_name}.S{season:02d}E{episode_num:02d}.mp4"
                            episode_path = os.path.join(season_path, episode_filename)
                            
                            # 检查文件是否已存在
                            if os.path.exists(episode_path):
                                error_msg = f"文件已存在: {episode_path}"
                                self.log(error_msg)
                                error_files.append((f"{name} S{season:02d}E{episode_num:02d}", error_msg))
                                continue
                            
                            # 创建目录
                            os.makedirs(os.path.dirname(episode_path), exist_ok=True)
                            
                            # 复制文件，处理零字节文件
                            try:
                                shutil.copy2(base_video, episode_path)
                                # 验证文件是否创建成功
                                if not os.path.exists(episode_path):
                                    error_msg = f"文件创建失败: {episode_path}"
                                    self.log(error_msg)
                                    error_files.append((f"{name} S{season:02d}E{episode_num:02d}", error_msg))
                                    continue
                            except Exception as e:
                                # 如果复制失败，尝试创建零字节文件
                                if os.path.getsize(base_video) == 0:
                                    try:
                                        open(episode_path, 'w').close()
                                        self.log(f"创建零字节文件成功: {episode_path}")
                                    except Exception as e2:
                                        error_msg = f"创建零字节文件失败: {e2}"
                                        self.log(error_msg)
                                        error_files.append((f"{name} S{season:02d}E{episode_num:02d}", error_msg))
                                        continue
                                else:
                                    error_msg = f"复制文件失败: {e}"
                                    self.log(error_msg)
                                    error_files.append((f"{name} S{season:02d}E{episode_num:02d}", error_msg))
                                    continue
                            
                            self.generated_files += 1
                            self.update_progress()
                            success_files.append(f"{name} S{season:02d}E{episode_num:02d}")
                        
                        self.log(f"生成电视剧成功: {name} ({year}) - 第{season}季, 共{episodes}集")
                    except Exception as e:
                        error_msg = f"生成电视剧失败: {name} ({year}) - {e}"
                        self.log(error_msg)
                        error_files.append((f"{name} ({year})", str(e)))
            elif not self.movies_data:
                # 只有当没有电影数据时才使用默认电视剧数据
                self.log("使用默认电视剧数据生成...")
                tvs_dir = os.path.join(output_dir, "TVs")
                
                # 生成10个电视剧，每个150集，总共1500集
                for i in range(10):
                    try:
                        tv_name = f"默认电视剧{i+1}"
                        tv_year = 2023
                        season = 1
                        episodes = 150
                        
                        # 清理文件名中的无效字符
                        clean_name = self._clean_filename(tv_name)
                        show_folder = f"{clean_name}({tv_year})"
                        season_folder = f"Season {season:02d}"
                        season_path = os.path.join(tvs_dir, show_folder, season_folder)
                        
                        for episode_num in range(1, episodes + 1):
                            # 使用严格的文件命名格式：电视剧名.S%季序号E%集序号
                            episode_filename = f"{clean_name}.S{season:02d}E{episode_num:02d}.mp4"
                            episode_path = os.path.join(season_path, episode_filename)
                            
                            # 检查文件是否已存在
                            if os.path.exists(episode_path):
                                error_msg = f"文件已存在: {episode_path}"
                                self.log(error_msg)
                                error_files.append((f"{tv_name} S{season:02d}E{episode_num:02d}", error_msg))
                                continue
                            
                            # 创建目录
                            os.makedirs(os.path.dirname(episode_path), exist_ok=True)
                            
                            # 复制文件，处理零字节文件
                            try:
                                shutil.copy2(base_video, episode_path)
                                # 验证文件是否创建成功
                                if not os.path.exists(episode_path):
                                    error_msg = f"文件创建失败: {episode_path}"
                                    self.log(error_msg)
                                    error_files.append((f"{tv_name} S{season:02d}E{episode_num:02d}", error_msg))
                                    continue
                            except Exception as e:
                                # 如果复制失败，尝试创建零字节文件
                                if os.path.getsize(base_video) == 0:
                                    try:
                                        open(episode_path, 'w').close()
                                        self.log(f"创建零字节文件成功: {episode_path}")
                                    except Exception as e2:
                                        error_msg = f"创建零字节文件失败: {e2}"
                                        self.log(error_msg)
                                        error_files.append((f"{tv_name} S{season:02d}E{episode_num:02d}", error_msg))
                                        continue
                                else:
                                    error_msg = f"复制文件失败: {e}"
                                    self.log(error_msg)
                                    error_files.append((f"{tv_name} S{season:02d}E{episode_num:02d}", error_msg))
                                    continue
                            
                            self.generated_files += 1
                            self.update_progress()
                            success_files.append(f"{tv_name} S{season:02d}E{episode_num:02d}")
                        
                        if i % 2 == 0:
                            self.log(f"生成电视剧中... {i+1}/10")
                    except Exception as e:
                        error_msg = f"生成默认电视剧失败: {e}"
                        self.log(error_msg)
                        error_files.append((f"默认电视剧{i+1}", str(e)))
            
            # 验证生成的文件数量
            actual_total = self.generated_files
            self.log(f"实际生成文件数量: {actual_total}")
            
            if actual_total != expected_total:
                warning_msg = f"生成的文件数量与预期不符: 实际 {actual_total}, 预期 {expected_total}"
                self.log(warning_msg)
            
            # 生成详细报告
            report = f"生成结果报告:\n"
            report += f"预期生成文件数量: {expected_total}\n"
            report += f"实际生成文件数量: {actual_total}\n"
            report += f"成功生成: {len(success_files)} 个文件\n"
            report += f"失败文件: {len(error_files)} 个文件\n\n"
            
            if success_files:
                report += "成功生成的文件:\n"
                for file in success_files[:10]:  # 只显示前10个
                    report += f"- {file}\n"
                if len(success_files) > 10:
                    report += f"... 等 {len(success_files) - 10} 个文件\n"
            
            if error_files:
                report += "\n生成失败的文件:\n"
                for file, error in error_files[:10]:  # 只显示前10个
                    report += f"- {file}: {error}\n"
                if len(error_files) > 10:
                    report += f"... 等 {len(error_files) - 10} 个文件\n"
            
            # 保存报告到文件
            report_file = os.path.join(output_dir, "generation_report.txt")
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(report)
            
            self.log(f"生成报告已保存到: {report_file}")
            
            # 生成完成
            self.status_var.set("生成完成")
            self.log(f"生成完成! 共生成 {self.generated_files} 个文件")
            
            # 显示报告
            messagebox.showinfo("生成完成", f"生成完成! 共生成 {self.generated_files} 个文件\n\n详细报告已保存到:\n{report_file}")
        except Exception as e:
            error_msg = f"生成过程中发生错误: {e}"
            self.log(error_msg)
            messagebox.showerror("错误", error_msg)
            self.status_var.set("生成失败")
        finally:
            self.is_generating = False
            self.generate_button.config(state=tk.NORMAL)
    
    def update_progress(self):
        """
        更新进度条
        """
        if self.total_files > 0:
            progress = (self.generated_files / self.total_files) * 100
            self.progress_var.set(progress)
            self.status_var.set(f"生成中... {self.generated_files}/{self.total_files} ({progress:.1f}%)")
            self.root.update_idletasks()
    
    def cleanup_files(self):
        """
        清理生成的文件
        """
        output_dir = self.output_dir.get()
        if not output_dir:
            messagebox.showerror("错误", "请先设置输出目录")
            return
        
        if not os.path.exists(output_dir):
            messagebox.showerror("错误", "输出目录不存在")
            return
        
        # 确认清理
        if not messagebox.askyesno("确认清理", "确定要删除生成的所有文件吗？此操作不可恢复。"):
            return
        
        try:
            # 删除Movies目录
            movies_dir = os.path.join(output_dir, "Movies")
            if os.path.exists(movies_dir):
                shutil.rmtree(movies_dir)
                self.log(f"删除Movies目录: {movies_dir}")
            
            # 删除TVs目录
            tvs_dir = os.path.join(output_dir, "TVs")
            if os.path.exists(tvs_dir):
                shutil.rmtree(tvs_dir)
                self.log(f"删除TVs目录: {tvs_dir}")
            
            self.log("清理完成")
            messagebox.showinfo("成功", "清理完成")
        except Exception as e:
            error_msg = f"清理失败: {e}"
            self.log(error_msg)
            messagebox.showerror("错误", error_msg)
    
    def log(self, message):
        """
        记录日志
        """
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] {message}"
        logger.info(message)
        
        # 更新日志文本框
        self.log_text.insert(tk.END, log_message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def edit_existing_files(self):
        """
        编辑现有文件
        """
        # 打开文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择要编辑的视频文件",
            filetypes=[("视频文件", "*.mp4 *.avi *.mov *.mkv"), ("所有文件", "*.*")],
            initialdir=self.output_dir.get()
        )
        
        if not file_path:
            return
        
        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                messagebox.showerror("错误", "所选文件不存在")
                return
            
            # 获取文件信息
            file_size = os.path.getsize(file_path)
            file_name = os.path.basename(file_path)
            file_dir = os.path.dirname(file_path)
            
            # 创建编辑对话框
            dialog = tk.Toplevel(self.root)
            dialog.title("编辑文件信息")
            dialog.geometry("500x300")
            dialog.transient(self.root)
            dialog.grab_set()
            
            # 文件名称
            ttk.Label(dialog, text="文件名称:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
            file_name_var = tk.StringVar(value=file_name)
            ttk.Entry(dialog, textvariable=file_name_var, width=40).grid(row=0, column=1, padx=10, pady=10)
            
            # 文件大小
            ttk.Label(dialog, text="文件大小:").grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
            size_str = f"{file_size} 字节" if file_size < 1024 else f"{file_size/1024:.2f} KB" if file_size < 1024*1024 else f"{file_size/(1024*1024):.2f} MB"
            ttk.Label(dialog, text=size_str).grid(row=1, column=1, padx=10, pady=10, sticky=tk.W)
            
            # 文件路径
            ttk.Label(dialog, text="文件路径:").grid(row=2, column=0, padx=10, pady=10, sticky=tk.W)
            ttk.Label(dialog, text=file_dir, wraplength=300).grid(row=2, column=1, padx=10, pady=10, sticky=tk.W)
            
            # 新文件名称
            ttk.Label(dialog, text="新文件名称:").grid(row=3, column=0, padx=10, pady=10, sticky=tk.W)
            new_file_name_var = tk.StringVar(value=file_name)
            ttk.Entry(dialog, textvariable=new_file_name_var, width=40).grid(row=3, column=1, padx=10, pady=10)
            
            def save_changes():
                """
                保存更改
                """
                new_file_name = new_file_name_var.get().strip()
                
                if not new_file_name:
                    messagebox.showerror("错误", "文件名称不能为空")
                    return
                
                # 检查文件扩展名
                if not os.path.splitext(new_file_name)[1]:
                    new_file_name += os.path.splitext(file_name)[1]
                
                # 构建新文件路径
                new_file_path = os.path.join(file_dir, new_file_name)
                
                # 检查新文件名称是否与原名称相同
                if new_file_path == file_path:
                    messagebox.showinfo("提示", "文件名称未更改")
                    dialog.destroy()
                    return
                
                # 检查新文件是否已存在
                if os.path.exists(new_file_path):
                    messagebox.showerror("错误", "新文件名称已存在")
                    return
                
                try:
                    # 重命名文件
                    os.rename(file_path, new_file_path)
                    
                    # 记录日志
                    self.log(f"文件重命名成功: {file_name} -> {new_file_name}")
                    messagebox.showinfo("成功", f"文件重命名成功: {file_name} -> {new_file_name}")
                    dialog.destroy()
                except Exception as e:
                    error_msg = f"文件重命名失败: {e}"
                    self.log(error_msg)
                    messagebox.showerror("错误", error_msg)
            
            # 按钮
            button_frame = ttk.Frame(dialog)
            button_frame.grid(row=4, column=0, columnspan=2, padx=10, pady=20)
            
            ttk.Button(button_frame, text="保存", command=save_changes).pack(side=tk.LEFT, padx=10)
            ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=10)
            
        except Exception as e:
            error_msg = f"编辑文件失败: {e}"
            self.log(error_msg)
            messagebox.showerror("错误", error_msg)
    
    def load_log_file(self):
        """
        加载日志文件
        """
        log_file = "video_generator.log"
        if os.path.exists(log_file):
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    self.log_text.insert(tk.END, content)
                    self.log_text.see(tk.END)
            except Exception as e:
                self.log(f"加载日志文件失败: {e}")
    
    def fetch_movies_list(self):
        """
        自动获取电影清单
        """
        # 创建获取选项对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("获取电影清单")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 年份范围
        current_year = datetime.datetime.now().year
        start_year = current_year - 4
        
        ttk.Label(dialog, text=f"年份范围: {start_year} - {current_year}").grid(row=0, column=0, columnspan=2, padx=10, pady=10)
        
        # 数量选择
        ttk.Label(dialog, text="电影数量:").grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
        count_var = tk.IntVar(value=200)
        ttk.Combobox(dialog, textvariable=count_var, values=[100, 200, 300, 400, 500]).grid(row=1, column=1, padx=10, pady=10, sticky=tk.W)
        
        # 加载状态
        status_var = tk.StringVar(value="就绪")
        ttk.Label(dialog, textvariable=status_var).grid(row=2, column=0, columnspan=2, padx=10, pady=10)
        
        def start_fetching():
            """
            开始获取电影清单
            """
            count = count_var.get()
            status_var.set("获取中...")
            dialog.update()
            
            # 启动后台线程
            threading.Thread(target=lambda: self._fetch_movies_data(count, dialog, status_var), daemon=True).start()
        
        # 按钮
        ttk.Button(dialog, text="开始获取", command=start_fetching).grid(row=3, column=0, padx=10, pady=20, sticky=tk.E)
        ttk.Button(dialog, text="取消", command=dialog.destroy).grid(row=3, column=1, padx=10, pady=20, sticky=tk.W)
    
    def _fetch_movies_data(self, count, dialog, status_var):
        """
        后台获取电影数据
        """
        try:
            self.log(f"开始获取电影清单，数量: {count}")
            status_var.set("获取电影数据...")
            
            # 使用TMDB API获取真实电影数据
            movies_data = []
            current_year = datetime.datetime.now().year
            start_year = current_year - 4
            
            # 计算需要的页数
            pages_needed = (count + 20 - 1) // 20  # 每页20条数据
            
            # 获取热门电影
            for page in range(1, pages_needed + 1):
                try:
                    movies = self.get_popular_movies(page)
                    
                    for movie in movies:
                        # 检查电影年份是否在范围内
                        release_date = movie.get('release_date', '')
                        if release_date:
                            year = int(release_date.split('-')[0])
                            if year >= start_year and year <= current_year:
                                movie_name = movie.get('title', '未知电影')
                                # 添加到电影数据列表
                                movies_data.append((movie_name, year))
                                
                                # 检查是否达到目标数量
                                if len(movies_data) >= count:
                                    break
                    
                    # 更新状态
                    status_var.set(f"获取中... 第{page}页，共{len(movies_data)}/{count}")
                    self.root.update_idletasks()
                    
                    # 检查是否达到目标数量
                    if len(movies_data) >= count:
                        break
                    
                except Exception as e:
                    self.log(f"获取第{page}页电影数据失败: {e}")
                    continue
            
            # 如果获取的电影数量不足，使用搜索补充
            if len(movies_data) < count:
                search_keywords = ["动作", "喜剧", "科幻", "恐怖", "悬疑"]
                for keyword in search_keywords:
                    try:
                        search_results = self.search_movies(keyword)
                        for movie in search_results:
                            release_date = movie.get('release_date', '')
                            if release_date:
                                year = int(release_date.split('-')[0])
                                if year >= start_year and year <= current_year:
                                    movie_name = movie.get('title', '未知电影')
                                    # 检查是否已存在
                                    if (movie_name, year) not in movies_data:
                                        movies_data.append((movie_name, year))
                                        
                                        # 检查是否达到目标数量
                                        if len(movies_data) >= count:
                                            break
                        
                        # 更新状态
                        status_var.set(f"补充搜索中... 共{len(movies_data)}/{count}")
                        self.root.update_idletasks()
                        
                        # 检查是否达到目标数量
                        if len(movies_data) >= count:
                            break
                            
                    except Exception as e:
                        self.log(f"搜索电影失败: {e}")
                        continue
            
            # 不使用模拟数据补充，直接使用实际获取的数据
            # 按照要求，当获取的数据不足时，不自动补充
            
            # 更新电影数据
            self.movies_data = movies_data
            
            # 更新列表框
            self.root.after(0, lambda: self._update_movies_listbox(movies_data))
            
            # 关闭对话框
            status_var.set("获取完成")
            self.root.after(1000, dialog.destroy)
            
            self.log(f"成功获取电影清单，共 {len(movies_data)} 部电影")
            self.root.after(0, lambda: messagebox.showinfo("成功", f"成功获取 {len(movies_data)} 部电影"))
            
        except Exception as e:
            error_msg = f"获取电影清单失败: {e}"
            self.log(error_msg)
            status_var.set("获取失败")
            self.root.after(0, lambda: messagebox.showerror("错误", error_msg))
            self.root.after(1000, dialog.destroy)
    
    def add_movie(self):
        """
        添加电影
        """
        # 创建添加电影对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("添加电影")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 电影名称
        ttk.Label(dialog, text="电影名称:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        movie_name_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=movie_name_var, width=30).grid(row=0, column=1, padx=10, pady=10)
        
        # 电影年份
        ttk.Label(dialog, text="电影年份:").grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
        movie_year_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=movie_year_var, width=30).grid(row=1, column=1, padx=10, pady=10)
        
        def save_movie():
            """
            保存电影
            """
            movie_name = movie_name_var.get().strip()
            movie_year = movie_year_var.get().strip()
            
            # 验证输入
            if not movie_name:
                messagebox.showerror("错误", "电影名称不能为空")
                return
            
            if not movie_year:
                messagebox.showerror("错误", "电影年份不能为空")
                return
            
            try:
                year = int(movie_year)
                current_year = datetime.datetime.now().year
                if year < 1900 or year > current_year:
                    messagebox.showerror("错误", f"电影年份必须在1900到{current_year}之间")
                    return
            except ValueError:
                messagebox.showerror("错误", "电影年份必须是数字")
                return
            
            # 添加到电影数据列表
            self.movies_data.append((movie_name, year))
            
            # 更新列表框
            self._update_movies_listbox(self.movies_data)
            
            # 关闭对话框
            dialog.destroy()
            
            # 显示成功消息
            self.log(f"添加电影成功: {movie_name} ({year})")
            messagebox.showinfo("成功", f"添加电影成功: {movie_name} ({year})")
        
        # 按钮
        ttk.Button(dialog, text="保存", command=save_movie).grid(row=2, column=0, padx=10, pady=20, sticky=tk.E)
        ttk.Button(dialog, text="取消", command=dialog.destroy).grid(row=2, column=1, padx=10, pady=20, sticky=tk.W)
    
    def edit_selected_movie(self):
        """
        编辑选中的电影
        """
        # 获取选中的项目
        selected_items = self.movies_tree.selection()
        if not selected_items:
            messagebox.showinfo("提示", "请先选择要编辑的电影")
            return
        
        index = int(selected_items[0])
        movie_name, year = self.movies_data[index]
        
        # 创建编辑电影对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("编辑电影")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 电影名称
        ttk.Label(dialog, text="电影名称:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        movie_name_var = tk.StringVar(value=movie_name)
        ttk.Entry(dialog, textvariable=movie_name_var, width=30).grid(row=0, column=1, padx=10, pady=10)
        
        # 电影年份
        ttk.Label(dialog, text="电影年份:").grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
        movie_year_var = tk.StringVar(value=str(year))
        ttk.Entry(dialog, textvariable=movie_year_var, width=30).grid(row=1, column=1, padx=10, pady=10)
        
        def save_edit():
            """
            保存编辑
            """
            new_movie_name = movie_name_var.get().strip()
            new_movie_year = movie_year_var.get().strip()
            
            # 验证输入
            if not new_movie_name:
                messagebox.showerror("错误", "电影名称不能为空")
                return
            
            if not new_movie_year:
                messagebox.showerror("错误", "电影年份不能为空")
                return
            
            try:
                new_year = int(new_movie_year)
                current_year = datetime.datetime.now().year
                if new_year < 1900 or new_year > current_year:
                    messagebox.showerror("错误", f"电影年份必须在1900到{current_year}之间")
                    return
            except ValueError:
                messagebox.showerror("错误", "电影年份必须是数字")
                return
            
            # 更新电影数据
            self.movies_data[index] = (new_movie_name, new_year)
            
            # 更新列表
            self._update_movies_listbox(self.movies_data)
            
            # 重新选中编辑的项目
            self.movies_tree.selection_set(str(index))
            self.movies_tree.focus(str(index))
            
            # 关闭对话框
            dialog.destroy()
            
            # 显示成功消息
            self.log(f"编辑电影成功: {new_movie_name} ({new_year})")
            messagebox.showinfo("成功", f"编辑电影成功: {new_movie_name} ({new_year})")
        
        # 按钮
        ttk.Button(dialog, text="保存", command=save_edit).grid(row=2, column=0, padx=10, pady=20, sticky=tk.E)
        ttk.Button(dialog, text="取消", command=dialog.destroy).grid(row=2, column=1, padx=10, pady=20, sticky=tk.W)
    
    def delete_selected_movie(self):
        """
        删除选中的电影
        """
        # 获取选中的项目
        selected_items = self.movies_tree.selection()
        if not selected_items:
            messagebox.showinfo("提示", "请先选择要删除的电影")
            return
        
        index = int(selected_items[0])
        movie_name, year = self.movies_data[index]
        
        # 确认删除
        if not messagebox.askyesno("确认删除", f"确定要删除电影 '{movie_name} ({year})' 吗？"):
            return
        
        # 删除电影数据
        del self.movies_data[index]
        
        # 更新列表框
        self._update_movies_listbox(self.movies_data)
        
        # 显示成功消息
        self.log(f"删除电影成功: {movie_name} ({year})")
        messagebox.showinfo("成功", f"删除电影成功: {movie_name} ({year})")
    
    def batch_delete_movies(self):
        """
        批量删除电影
        """
        # 获取所有选中的项目
        selected_indices = []
        for item in self.movies_tree.get_children():
            if self.movies_tree.item(item, "values")[0] == "☑":
                selected_indices.append(int(item))
        
        if not selected_indices:
            messagebox.showinfo("提示", "请先选择要删除的电影")
            return
        
        # 确认删除
        if not messagebox.askyesno("确认批量删除", f"确定要删除选中的 {len(selected_indices)} 部电影吗？"):
            return
        
        # 按索引降序排序，避免删除时索引变化
        selected_indices.sort(reverse=True)
        
        # 删除选中的电影
        deleted_count = 0
        for index in selected_indices:
            if 0 <= index < len(self.movies_data):
                movie_name, year = self.movies_data[index]
                del self.movies_data[index]
                deleted_count += 1
                self.log(f"删除电影成功: {movie_name} ({year})")
        
        # 更新列表
        self._update_movies_listbox(self.movies_data)
        
        # 显示成功消息
        self.log(f"批量删除电影成功，共删除 {deleted_count} 部电影")
        messagebox.showinfo("成功", f"批量删除电影成功，共删除 {deleted_count} 部电影")
    
    def clear_movies_list(self):
        """
        清空电影列表
        """
        # 确认清空
        if not messagebox.askyesno("确认清空", "确定要清空所有电影吗？"):
            return
        
        # 清空电影数据
        self.movies_data = []
        
        # 更新列表框
        self._update_movies_listbox(self.movies_data)
        
        # 显示成功消息
        self.log("清空电影列表成功")
        messagebox.showinfo("成功", "清空电影列表成功")
    
    def _update_movies_listbox(self, movies_data):
        """
        更新电影列表
        """
        # 清空现有数据
        for item in self.movies_tree.get_children():
            self.movies_tree.delete(item)
        
        # 添加新数据
        for i, (name, year) in enumerate(movies_data):
            # 添加行，使用索引作为item ID
            self.movies_tree.insert("", tk.END, iid=str(i), values=["□", name, year])
    
    def on_movie_tree_click(self, event):
        """
        处理电影列表点击事件
        """
        # 获取点击的行和列
        region = self.movies_tree.identify_region(event.x, event.y)
        if region == "cell":
            column = self.movies_tree.identify_column(event.x)
            item = self.movies_tree.identify_row(event.y)
            
            # 如果点击的是选择列
            if column == "#1":  # 第一列是选择列
                current_value = self.movies_tree.item(item, "values")[0]
                new_value = "☑" if current_value == "□" else "□"
                values = list(self.movies_tree.item(item, "values"))
                values[0] = new_value
                self.movies_tree.item(item, values=values)
    
    def fetch_tv_list(self):
        """
        自动获取电视剧清单
        """
        # 创建获取选项对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("获取电视剧清单")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 年份范围
        current_year = datetime.datetime.now().year
        start_year = current_year - 4
        
        ttk.Label(dialog, text=f"年份范围: {start_year} - {current_year}").grid(row=0, column=0, columnspan=2, padx=10, pady=10)
        
        # 数量选择
        ttk.Label(dialog, text="电视剧数量:").grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
        count_var = tk.IntVar(value=100)
        ttk.Combobox(dialog, textvariable=count_var, values=[50, 100, 150, 200, 250]).grid(row=1, column=1, padx=10, pady=10, sticky=tk.W)
        
        # 加载状态
        status_var = tk.StringVar(value="就绪")
        ttk.Label(dialog, textvariable=status_var).grid(row=2, column=0, columnspan=2, padx=10, pady=10)
        
        def start_fetching():
            """
            开始获取电视剧清单
            """
            count = count_var.get()
            status_var.set("获取中...")
            dialog.update()
            
            # 启动后台线程
            threading.Thread(target=lambda: self._fetch_tv_data(count, dialog, status_var), daemon=True).start()
        
        # 按钮
        ttk.Button(dialog, text="开始获取", command=start_fetching).grid(row=3, column=0, padx=10, pady=20, sticky=tk.E)
        ttk.Button(dialog, text="取消", command=dialog.destroy).grid(row=3, column=1, padx=10, pady=20, sticky=tk.W)
    
    def _fetch_tv_data(self, count, dialog, status_var):
        """
        后台获取电视剧数据
        """
        try:
            self.log(f"开始获取电视剧清单，数量: {count}")
            status_var.set("获取电视剧数据...")
            
            # 使用TMDB API获取真实电视剧数据
            tv_data = []
            current_year = datetime.datetime.now().year
            start_year = current_year - 4
            
            # 计算需要的页数
            pages_needed = (count + 20 - 1) // 20  # 每页20条数据
            
            # 获取顶级电视剧
            for page in range(1, pages_needed + 1):
                try:
                    tv_shows = self.get_top_rated_tv_shows(page)
                    
                    for tv_show in tv_shows:
                        # 检查电视剧年份是否在范围内
                        first_air_date = tv_show.get('first_air_date', '')
                        if first_air_date:
                            year = int(first_air_date.split('-')[0])
                            if year >= start_year and year <= current_year:
                                tv_name = tv_show.get('name', '未知电视剧')
                                seasons = tv_show.get('number_of_seasons', 1)
                                episodes = tv_show.get('number_of_episodes', 8)
                                
                                # 确保数据合理
                                seasons = max(1, min(5, seasons))
                                episodes = max(1, min(24, episodes))
                                
                                # 添加到电视剧数据列表
                                tv_data.append((tv_name, year, seasons, episodes))
                                
                                # 检查是否达到目标数量
                                if len(tv_data) >= count:
                                    break
                    
                    # 更新状态
                    status_var.set(f"获取中... 第{page}页，共{len(tv_data)}/{count}")
                    self.root.update_idletasks()
                    
                    # 检查是否达到目标数量
                    if len(tv_data) >= count:
                        break
                    
                except Exception as e:
                    self.log(f"获取第{page}页电视剧数据失败: {e}")
                    continue
            
            # 如果获取的电视剧数量不足，使用搜索补充
            if len(tv_data) < count:
                search_keywords = ["剧情", "喜剧", "科幻", "悬疑", "动作"]
                for keyword in search_keywords:
                    try:
                        search_results = self.search_tv_shows(keyword)
                        for tv_show in search_results:
                            first_air_date = tv_show.get('first_air_date', '')
                            if first_air_date:
                                year = int(first_air_date.split('-')[0])
                                if year >= start_year and year <= current_year:
                                    tv_name = tv_show.get('name', '未知电视剧')
                                    seasons = tv_show.get('number_of_seasons', 1)
                                    episodes = tv_show.get('number_of_episodes', 8)
                                    
                                    # 确保数据合理
                                    seasons = max(1, min(5, seasons))
                                    episodes = max(1, min(24, episodes))
                                    
                                    # 检查是否已存在
                                    if (tv_name, year, seasons, episodes) not in tv_data:
                                        tv_data.append((tv_name, year, seasons, episodes))
                                        
                                        # 检查是否达到目标数量
                                        if len(tv_data) >= count:
                                            break
                        
                        # 更新状态
                        status_var.set(f"补充搜索中... 共{len(tv_data)}/{count}")
                        self.root.update_idletasks()
                        
                        # 检查是否达到目标数量
                        if len(tv_data) >= count:
                            break
                            
                    except Exception as e:
                        self.log(f"搜索电视剧失败: {e}")
                        continue
            
            # 不使用模拟数据补充，直接使用实际获取的数据
            # 按照要求，当获取的数据不足时，不自动补充
            
            # 更新电视剧数据
            self.tv_data = tv_data
            
            # 更新列表框
            self.root.after(0, lambda: self._update_tv_listbox(tv_data))
            
            # 关闭对话框
            status_var.set("获取完成")
            self.root.after(1000, dialog.destroy)
            
            self.log(f"成功获取电视剧清单，共 {len(tv_data)} 部电视剧")
            self.root.after(0, lambda: messagebox.showinfo("成功", f"成功获取 {len(tv_data)} 部电视剧"))
            
        except Exception as e:
            error_msg = f"获取电视剧清单失败: {e}"
            self.log(error_msg)
            status_var.set("获取失败")
            self.root.after(0, lambda: messagebox.showerror("错误", error_msg))
            self.root.after(1000, dialog.destroy)
    
    def add_tv_show(self):
        """
        添加电视剧
        """
        # 创建添加电视剧对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("添加电视剧")
        dialog.geometry("400x250")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 电视剧名称
        ttk.Label(dialog, text="电视剧名称:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        tv_name_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=tv_name_var, width=30).grid(row=0, column=1, padx=10, pady=10)
        
        # 电视剧年份
        ttk.Label(dialog, text="电视剧年份:").grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
        tv_year_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=tv_year_var, width=30).grid(row=1, column=1, padx=10, pady=10)
        
        # 季数
        ttk.Label(dialog, text="季数:").grid(row=2, column=0, padx=10, pady=10, sticky=tk.W)
        tv_season_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=tv_season_var, width=30).grid(row=2, column=1, padx=10, pady=10)
        
        # 集数
        ttk.Label(dialog, text="集数:").grid(row=3, column=0, padx=10, pady=10, sticky=tk.W)
        tv_episodes_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=tv_episodes_var, width=30).grid(row=3, column=1, padx=10, pady=10)
        
        def save_tv_show():
            """
            保存电视剧
            """
            tv_name = tv_name_var.get().strip()
            tv_year = tv_year_var.get().strip()
            tv_season = tv_season_var.get().strip()
            tv_episodes = tv_episodes_var.get().strip()
            
            # 验证输入
            if not tv_name:
                messagebox.showerror("错误", "电视剧名称不能为空")
                return
            
            if not tv_year:
                messagebox.showerror("错误", "电视剧年份不能为空")
                return
            
            if not tv_season:
                messagebox.showerror("错误", "季数不能为空")
                return
            
            if not tv_episodes:
                messagebox.showerror("错误", "集数不能为空")
                return
            
            try:
                year = int(tv_year)
                current_year = datetime.datetime.now().year
                if year < 1900 or year > current_year:
                    messagebox.showerror("错误", f"电视剧年份必须在1900到{current_year}之间")
                    return
            except ValueError:
                messagebox.showerror("错误", "电视剧年份必须是数字")
                return
            
            try:
                season = int(tv_season)
                if season < 1 or season > 10:
                    messagebox.showerror("错误", "季数必须在1到10之间")
                    return
            except ValueError:
                messagebox.showerror("错误", "季数必须是数字")
                return
            
            try:
                episodes = int(tv_episodes)
                if episodes < 1 or episodes > 50:
                    messagebox.showerror("错误", "集数必须在1到50之间")
                    return
            except ValueError:
                messagebox.showerror("错误", "集数必须是数字")
                return
            
            # 添加到电视剧数据列表
            self.tv_data.append((tv_name, year, season, episodes))
            
            # 更新列表框
            self._update_tv_listbox(self.tv_data)
            
            # 关闭对话框
            dialog.destroy()
            
            # 显示成功消息
            self.log(f"添加电视剧成功: {tv_name} ({year}) - 第{season}季, {episodes}集")
            messagebox.showinfo("成功", f"添加电视剧成功: {tv_name} ({year}) - 第{season}季, {episodes}集")
        
        # 按钮
        ttk.Button(dialog, text="保存", command=save_tv_show).grid(row=4, column=0, padx=10, pady=20, sticky=tk.E)
        ttk.Button(dialog, text="取消", command=dialog.destroy).grid(row=4, column=1, padx=10, pady=20, sticky=tk.W)
    
    def edit_selected_tv_show(self):
        """
        编辑选中的电视剧
        """
        # 获取选中的项目
        selected_items = self.tv_tree.selection()
        if not selected_items:
            messagebox.showinfo("提示", "请先选择要编辑的电视剧")
            return
        
        index = int(selected_items[0])
        tv_name, year, season, episodes = self.tv_data[index]
        
        # 创建编辑电视剧对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("编辑电视剧")
        dialog.geometry("400x250")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 电视剧名称
        ttk.Label(dialog, text="电视剧名称:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        tv_name_var = tk.StringVar(value=tv_name)
        ttk.Entry(dialog, textvariable=tv_name_var, width=30).grid(row=0, column=1, padx=10, pady=10)
        
        # 电视剧年份
        ttk.Label(dialog, text="电视剧年份:").grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
        tv_year_var = tk.StringVar(value=str(year))
        ttk.Entry(dialog, textvariable=tv_year_var, width=30).grid(row=1, column=1, padx=10, pady=10)
        
        # 季数
        ttk.Label(dialog, text="季数:").grid(row=2, column=0, padx=10, pady=10, sticky=tk.W)
        tv_season_var = tk.StringVar(value=str(season))
        ttk.Entry(dialog, textvariable=tv_season_var, width=30).grid(row=2, column=1, padx=10, pady=10)
        
        # 集数
        ttk.Label(dialog, text="集数:").grid(row=3, column=0, padx=10, pady=10, sticky=tk.W)
        tv_episodes_var = tk.StringVar(value=str(episodes))
        ttk.Entry(dialog, textvariable=tv_episodes_var, width=30).grid(row=3, column=1, padx=10, pady=10)
        
        def save_edit():
            """
            保存编辑
            """
            new_tv_name = tv_name_var.get().strip()
            new_tv_year = tv_year_var.get().strip()
            new_tv_season = tv_season_var.get().strip()
            new_tv_episodes = tv_episodes_var.get().strip()
            
            # 验证输入
            if not new_tv_name:
                messagebox.showerror("错误", "电视剧名称不能为空")
                return
            
            if not new_tv_year:
                messagebox.showerror("错误", "电视剧年份不能为空")
                return
            
            if not new_tv_season:
                messagebox.showerror("错误", "季数不能为空")
                return
            
            if not new_tv_episodes:
                messagebox.showerror("错误", "集数不能为空")
                return
            
            try:
                new_year = int(new_tv_year)
                current_year = datetime.datetime.now().year
                if new_year < 1900 or new_year > current_year:
                    messagebox.showerror("错误", f"电视剧年份必须在1900到{current_year}之间")
                    return
            except ValueError:
                messagebox.showerror("错误", "电视剧年份必须是数字")
                return
            
            try:
                new_season = int(new_tv_season)
                if new_season < 1 or new_season > 10:
                    messagebox.showerror("错误", "季数必须在1到10之间")
                    return
            except ValueError:
                messagebox.showerror("错误", "季数必须是数字")
                return
            
            try:
                new_episodes = int(new_tv_episodes)
                if new_episodes < 1 or new_episodes > 50:
                    messagebox.showerror("错误", "集数必须在1到50之间")
                    return
            except ValueError:
                messagebox.showerror("错误", "集数必须是数字")
                return
            
            # 更新电视剧数据
            self.tv_data[index] = (new_tv_name, new_year, new_season, new_episodes)
            
            # 更新列表
            self._update_tv_listbox(self.tv_data)
            
            # 重新选中编辑的项目
            self.tv_tree.selection_set(str(index))
            self.tv_tree.focus(str(index))
            
            # 关闭对话框
            dialog.destroy()
            
            # 显示成功消息
            self.log(f"编辑电视剧成功: {new_tv_name} ({new_year}) - 第{new_season}季, {new_episodes}集")
            messagebox.showinfo("成功", f"编辑电视剧成功: {new_tv_name} ({new_year}) - 第{new_season}季, {new_episodes}集")
        
        # 按钮
        ttk.Button(dialog, text="保存", command=save_edit).grid(row=4, column=0, padx=10, pady=20, sticky=tk.E)
        ttk.Button(dialog, text="取消", command=dialog.destroy).grid(row=4, column=1, padx=10, pady=20, sticky=tk.W)
    
    def delete_selected_tv_show(self):
        """
        删除选中的电视剧
        """
        # 获取选中的项目
        selected_items = self.tv_tree.selection()
        if not selected_items:
            messagebox.showinfo("提示", "请先选择要删除的电视剧")
            return
        
        index = int(selected_items[0])
        tv_name, year, season, episodes = self.tv_data[index]
        
        # 确认删除
        if not messagebox.askyesno("确认删除", f"确定要删除电视剧 '{tv_name} ({year}) - 第{season}季, {episodes}集' 吗？"):
            return
        
        # 删除电视剧数据
        del self.tv_data[index]
        
        # 更新列表框
        self._update_tv_listbox(self.tv_data)
        
        # 显示成功消息
        self.log(f"删除电视剧成功: {tv_name} ({year}) - 第{season}季, {episodes}集")
        messagebox.showinfo("成功", f"删除电视剧成功: {tv_name} ({year}) - 第{season}季, {episodes}集")
    
    def batch_delete_tv_shows(self):
        """
        批量删除电视剧
        """
        # 获取所有选中的项目
        selected_indices = []
        for item in self.tv_tree.get_children():
            if self.tv_tree.item(item, "values")[0] == "☑":
                selected_indices.append(int(item))
        
        if not selected_indices:
            messagebox.showinfo("提示", "请先选择要删除的电视剧")
            return
        
        # 确认删除
        if not messagebox.askyesno("确认批量删除", f"确定要删除选中的 {len(selected_indices)} 部电视剧吗？"):
            return
        
        # 按索引降序排序，避免删除时索引变化
        selected_indices.sort(reverse=True)
        
        # 删除选中的电视剧
        deleted_count = 0
        for index in selected_indices:
            if 0 <= index < len(self.tv_data):
                tv_name, year, season, episodes = self.tv_data[index]
                del self.tv_data[index]
                deleted_count += 1
                self.log(f"删除电视剧成功: {tv_name} ({year}) - 第{season}季, {episodes}集")
        
        # 更新列表
        self._update_tv_listbox(self.tv_data)
        
        # 显示成功消息
        self.log(f"批量删除电视剧成功，共删除 {deleted_count} 部电视剧")
        messagebox.showinfo("成功", f"批量删除电视剧成功，共删除 {deleted_count} 部电视剧")
    
    def clear_tv_list(self):
        """
        清空电视剧列表
        """
        # 确认清空
        if not messagebox.askyesno("确认清空", "确定要清空所有电视剧吗？"):
            return
        
        # 清空电视剧数据
        self.tv_data = []
        
        # 更新列表框
        self._update_tv_listbox(self.tv_data)
        
        # 显示成功消息
        self.log("清空电视剧列表成功")
        messagebox.showinfo("成功", "清空电视剧列表成功")
    
    def _update_tv_listbox(self, tv_data):
        """
        更新电视剧列表
        """
        # 清空现有数据
        for item in self.tv_tree.get_children():
            self.tv_tree.delete(item)
        
        # 添加新数据
        for i, (name, year, season, episodes) in enumerate(tv_data):
            # 添加行，使用索引作为item ID
            self.tv_tree.insert("", tk.END, iid=str(i), values=["□", name, year, season, episodes])
    
    def _clean_filename(self, filename):
        """
        清理文件名中的无效字符
        """
        # Windows不允许的字符
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        # 移除多余的空格
        filename = ' '.join(filename.split())
        # 限制文件名长度
        max_length = 100
        if len(filename) > max_length:
            filename = filename[:max_length]
        return filename
    
    def on_tv_tree_click(self, event):
        """
        处理电视剧列表点击事件
        """
        # 获取点击的行和列
        region = self.tv_tree.identify_region(event.x, event.y)
        if region == "cell":
            column = self.tv_tree.identify_column(event.x)
            item = self.tv_tree.identify_row(event.y)
            
            # 如果点击的是选择列
            if column == "#1":  # 第一列是选择列
                current_value = self.tv_tree.item(item, "values")[0]
                new_value = "☑" if current_value == "□" else "□"
                values = list(self.tv_tree.item(item, "values"))
                values[0] = new_value
                self.tv_tree.item(item, values=values)
    
    def _get_tmdb_api_key(self):
        """
        获取TMDB API密钥
        优先顺序：环境变量 > 配置文件 > 默认值
        """
        try:
            # 从环境变量获取API密钥
            api_key = os.environ.get('TMDB_API_KEY')
            if api_key:
                return api_key
            
            # 从配置文件获取API密钥
            config_path = os.path.join(os.getcwd(), "config.json")
            if os.path.exists(config_path):
                try:
                    with open(config_path, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                        api_key = config.get('tmdb_api_key')
                        if api_key:
                            return api_key
                except Exception as e:
                    self.log(f"读取配置文件失败: {e}")
            
            # 使用默认API密钥
            return "c5a0e8979a49bede6ad6942c1a508a0a"
        except Exception as e:
            self.log(f"获取TMDB API密钥失败: {e}")
            return "c5a0e8979a49bede6ad6942c1a508a0a"
    
    def _tmdb_api_request(self, endpoint, params=None, cache_key=None, cache_duration=3600):
        """
        发送TMDB API请求
        
        Args:
            endpoint: API端点
            params: 请求参数
            cache_key: 缓存键
            cache_duration: 缓存持续时间（秒）
        
        Returns:
            API响应数据
        """
        # 检查API密钥是否为空
        if not self.tmdb_api_key:
            error_msg = "TMDB API密钥为空，请在设置中配置API密钥"
            self.log(error_msg)
            raise Exception(error_msg)
        
        # 检查缓存
        if cache_key:
            cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
            if os.path.exists(cache_file):
                # 检查缓存是否过期
                cache_time = os.path.getmtime(cache_file)
                current_time = time.time()
                if current_time - cache_time < cache_duration:
                    try:
                        with open(cache_file, 'r', encoding='utf-8') as f:
                            self.log(f"从缓存加载数据: {cache_key}")
                            return json.load(f)
                    except Exception as e:
                        self.log(f"读取缓存失败: {e}")
        
        # 构建请求URL和参数
        url = f"{self.tmdb_base_url}{endpoint}"
        if params is None:
            params = {}
        params['api_key'] = self.tmdb_api_key
        params['language'] = 'zh-CN'
        
        try:
            self.log(f"发送API请求: {url}")
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # 保存到缓存
            if cache_key:
                try:
                    with open(cache_file, 'w', encoding='utf-8') as f:
                        json.dump(data, f, ensure_ascii=False, indent=2)
                except Exception as e:
                    self.log(f"保存缓存失败: {e}")
            
            return data
        except requests.exceptions.RequestException as e:
            error_msg = f"API请求失败: {e}"
            self.log(error_msg)
            # 提供更友好的错误信息
            if "401" in str(e):
                error_msg = "API密钥无效，请检查并更新API密钥"
            elif "403" in str(e):
                error_msg = "API请求被拒绝，可能是API密钥限制或权限问题"
            elif "timeout" in str(e):
                error_msg = "API请求超时，请检查网络连接"
            raise Exception(error_msg)
        except Exception as e:
            error_msg = f"处理API响应失败: {e}"
            self.log(error_msg)
            raise Exception(error_msg)
    
    def get_popular_movies(self, page=1, cache_key=None):
        """
        获取热门电影
        
        Args:
            page: 页码
            cache_key: 缓存键
        
        Returns:
            电影列表
        """
        if not cache_key:
            cache_key = f"popular_movies_page{page}"
        
        endpoint = "/movie/popular"
        params = {'page': page}
        
        data = self._tmdb_api_request(endpoint, params, cache_key)
        return data.get('results', [])
    
    def get_top_rated_tv_shows(self, page=1, cache_key=None):
        """
        获取顶级电视剧
        
        Args:
            page: 页码
            cache_key: 缓存键
        
        Returns:
            电视剧列表
        """
        if not cache_key:
            cache_key = f"top_rated_tv_page{page}"
        
        endpoint = "/tv/top_rated"
        params = {'page': page}
        
        data = self._tmdb_api_request(endpoint, params, cache_key)
        return data.get('results', [])
    
    def search_movies(self, query, page=1, cache_key=None):
        """
        搜索电影
        
        Args:
            query: 搜索关键词
            page: 页码
            cache_key: 缓存键
        
        Returns:
            电影列表
        """
        if not cache_key:
            cache_key = f"search_movies_{query}_page{page}"
        
        endpoint = "/search/movie"
        params = {'query': query, 'page': page}
        
        data = self._tmdb_api_request(endpoint, params, cache_key)
        return data.get('results', [])
    
    def search_tv_shows(self, query, page=1, cache_key=None):
        """
        搜索电视剧
        
        Args:
            query: 搜索关键词
            page: 页码
            cache_key: 缓存键
        
        Returns:
            电视剧列表
        """
        if not cache_key:
            cache_key = f"search_tv_{query}_page{page}"
        
        endpoint = "/search/tv"
        params = {'query': query, 'page': page}
        
        data = self._tmdb_api_request(endpoint, params, cache_key)
        return data.get('results', [])
    
    def get_movie_details(self, movie_id, cache_key=None):
        """
        获取电影详情
        
        Args:
            movie_id: 电影ID
            cache_key: 缓存键
        
        Returns:
            电影详情
        """
        if not cache_key:
            cache_key = f"movie_details_{movie_id}"
        
        endpoint = f"/movie/{movie_id}"
        
        data = self._tmdb_api_request(endpoint, cache_key=cache_key)
        return data
    
    def get_tv_show_details(self, tv_id, cache_key=None):
        """
        获取电视剧详情
        
        Args:
            tv_id: 电视剧ID
            cache_key: 缓存键
        
        Returns:
            电视剧详情
        """
        if not cache_key:
            cache_key = f"tv_details_{tv_id}"
        
        endpoint = f"/tv/{tv_id}"
        
        data = self._tmdb_api_request(endpoint, cache_key=cache_key)
        return data
    
    def create_settings_tab(self):
        """
        创建设置标签页
        """
        # 创建设置框架
        settings_frame = ttk.LabelFrame(self.settings_frame, text="TMDB API设置")
        settings_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # API密钥输入
        ttk.Label(settings_frame, text="TMDB API密钥:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        
        # 获取当前API密钥
        current_api_key = self._get_tmdb_api_key()
        self.api_key_var = tk.StringVar(value=current_api_key)
        
        api_key_entry = ttk.Entry(settings_frame, textvariable=self.api_key_var, width=50, show="*")
        api_key_entry.grid(row=0, column=1, padx=10, pady=10, sticky=tk.W)
        
        # 显示密钥按钮
        def toggle_api_key_visibility():
            """
            切换API密钥可见性
            """
            if api_key_entry.cget("show") == "*":
                api_key_entry.config(show="")
                show_button.config(text="隐藏")
            else:
                api_key_entry.config(show="*")
                show_button.config(text="显示")
        
        show_button = ttk.Button(settings_frame, text="显示", command=toggle_api_key_visibility)
        show_button.grid(row=0, column=2, padx=10, pady=10, sticky=tk.W)
        
        # 保存按钮
        def save_api_key():
            """
            保存API密钥到配置文件
            """
            api_key = self.api_key_var.get().strip()
            
            if not api_key:
                messagebox.showerror("错误", "API密钥不能为空")
                return
            
            # 保存到配置文件
            config_path = os.path.join(os.getcwd(), "config.json")
            
            try:
                # 读取现有配置
                config = {}
                if os.path.exists(config_path):
                    with open(config_path, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                
                # 更新API密钥
                config['tmdb_api_key'] = api_key
                
                # 写入配置文件
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump(config, f, ensure_ascii=False, indent=2)
                
                # 重新加载API密钥
                self.tmdb_api_key = self._get_tmdb_api_key()
                
                self.log(f"API密钥保存成功")
                messagebox.showinfo("成功", "API密钥保存成功")
            except Exception as e:
                error_msg = f"保存API密钥失败: {e}"
                self.log(error_msg)
                messagebox.showerror("错误", error_msg)
        
        ttk.Button(settings_frame, text="保存API密钥", command=save_api_key).grid(row=1, column=1, padx=10, pady=10, sticky=tk.W)
        
        # 重置为默认按钮
        def reset_to_default():
            """
            重置为默认API密钥
            """
            default_api_key = "c5a0e8979a49bede6ad6942c1a508a0a"
            self.api_key_var.set(default_api_key)
            self.log("API密钥已重置为默认值")
            messagebox.showinfo("提示", "API密钥已重置为默认值")
        
        ttk.Button(settings_frame, text="重置为默认", command=reset_to_default).grid(row=1, column=2, padx=10, pady=10, sticky=tk.W)
        
        # 说明文本
        info_text = """
        API密钥配置说明：
        1. 优先从环境变量 TMDB_API_KEY 获取
        2. 其次从 config.json 配置文件获取
        3. 最后使用默认API密钥
        
        如何获取TMDB API密钥：
        1. 访问 https://www.themoviedb.org/ 注册账号
        2. 登录后进入个人设置 -> API
        3. 申请API密钥（免费）
        4. 将获取的API密钥粘贴到上方输入框
        """
        
        info_frame = ttk.LabelFrame(self.settings_frame, text="配置说明")
        info_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        info_label = ttk.Label(info_frame, text=info_text, justify=tk.LEFT, wraplength=800)
        info_label.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoGeneratorApp(root)
    root.mainloop()