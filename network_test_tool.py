#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网络测试工具 - Network Test Tool
功能：网络波动、延迟、速度、稳定性测试
支持：域名/IP、端口测试、域名信息、联通状态、定时、统计
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import socket
import threading
import time
import datetime
import json
import os
import statistics
import re
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import subprocess
import platform

class NetworkTester:
    """网络测试核心类"""
    
    def __init__(self):
        self.results = deque(maxlen=1000)
        self.stats = {
            'total_tests': 0,
            'successful': 0,
            'failed': 0,
            'latencies': [],
            'start_time': None,
            'end_time': None
        }
        self.is_testing = False
        self.stop_flag = False
        
    def resolve_domain(self, domain):
        """获取域名信息"""
        try:
            ip = socket.gethostbyname(domain)
            return {'domain': domain, 'ip': ip, 'status': 'resolved'}
        except socket.gaierror as e:
            return {'domain': domain, 'error': str(e), 'status': 'failed'}
    
    def test_port(self, host, port, timeout=5):
        """测试端口连通性"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except Exception:
            return False
    
    def ping_test(self, host, count=4, timeout=5):
        """执行 Ping 测试"""
        results = []
        system = platform.system()
        
        try:
            if system == 'Windows':
                cmd = ['ping', '-n', str(count), '-w', str(timeout * 1000), host]
            else:
                cmd = ['ping', '-c', str(count), '-W', str(timeout), host]
            
            process = subprocess.Popen(
                cmd, 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if system == 'Windows' else 0
            )
            output, _ = process.communicate()
            output_str = output.decode('utf-8', errors='ignore')
            
            # 解析 ping 结果
            latencies = re.findall(r'(?:time[=<])(\d+(?:\.\d+)?)', output_str, re.IGNORECASE)
            for lat in latencies:
                results.append(float(lat))
            
            return {
                'success': len(results) > 0,
                'latencies': results,
                'avg': statistics.mean(results) if results else None,
                'min': min(results) if results else None,
                'max': max(results) if results else None,
                'loss': ((count - len(results)) / count * 100) if count > 0 else 100
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def single_test(self, target, port=None):
        """单次网络测试"""
        start_time = time.time()
        
        try:
            # 如果是域名，先解析
            if not self._is_ip(target):
                domain_info = self.resolve_domain(target)
                if domain_info['status'] == 'failed':
                    return {
                        'timestamp': datetime.datetime.now().isoformat(),
                        'target': target,
                        'port': port,
                        'success': False,
                        'error': domain_info.get('error', 'Resolution failed'),
                        'latency': None
                    }
                target = domain_info['ip']
            
            # 如果指定了端口，测试端口
            if port:
                success = self.test_port(target, port)
                latency = (time.time() - start_time) * 1000  # ms
                return {
                    'timestamp': datetime.datetime.now().isoformat(),
                    'target': target,
                    'port': port,
                    'success': success,
                    'latency': latency if success else None,
                    'error': None if success else 'Port unreachable'
                }
            else:
                # 执行 ping 测试
                ping_result = self.ping_test(target, count=1)
                return {
                    'timestamp': datetime.datetime.now().isoformat(),
                    'target': target,
                    'port': port,
                    'success': ping_result['success'],
                    'latency': ping_result['avg'],
                    'error': ping_result.get('error')
                }
                
        except Exception as e:
            return {
                'timestamp': datetime.datetime.now().isoformat(),
                'target': target,
                'port': port,
                'success': False,
                'error': str(e),
                'latency': None
            }
    
    def _is_ip(self, address):
        """判断是否为 IP 地址"""
        pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        return bool(re.match(pattern, address))
    
    def continuous_test(self, target, port=None, interval=1, callback=None):
        """持续测试"""
        self.is_testing = True
        self.stop_flag = False
        self.stats['start_time'] = datetime.datetime.now()
        self.stats['latencies'] = []
        
        while not self.stop_flag:
            result = self.single_test(target, port)
            self.results.append(result)
            
            if result['success']:
                self.stats['successful'] += 1
                if result['latency']:
                    self.stats['latencies'].append(result['latency'])
            else:
                self.stats['failed'] += 1
            
            self.stats['total_tests'] += 1
            
            if callback:
                callback(result, self.stats)
            
            time.sleep(interval)
        
        self.stats['end_time'] = datetime.datetime.now()
        self.is_testing = False
    
    def stop_test(self):
        """停止测试"""
        self.stop_flag = True
    
    def get_statistics(self):
        """获取统计数据"""
        if not self.stats['latencies']:
            return {
                'total': self.stats['total_tests'],
                'successful': self.stats['successful'],
                'failed': self.stats['failed'],
                'success_rate': 0,
                'avg_latency': None,
                'min_latency': None,
                'max_latency': None,
                'std_dev': None,
                'jitter': None,
                'duration': None
            }
        
        latencies = self.stats['latencies']
        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds() if self.stats['end_time'] else \
                   (datetime.datetime.now() - self.stats['start_time']).total_seconds()
        
        return {
            'total': self.stats['total_tests'],
            'successful': self.stats['successful'],
            'failed': self.stats['failed'],
            'success_rate': (self.stats['successful'] / self.stats['total_tests'] * 100) if self.stats['total_tests'] > 0 else 0,
            'avg_latency': statistics.mean(latencies),
            'min_latency': min(latencies),
            'max_latency': max(latencies),
            'std_dev': statistics.stdev(latencies) if len(latencies) > 1 else 0,
            'jitter': max(latencies) - min(latencies) if latencies else 0,
            'duration': duration
        }
    
    def export_results(self, filename):
        """导出结果到文件"""
        data = {
            'statistics': self.get_statistics(),
            'results': list(self.results),
            'export_time': datetime.datetime.now().isoformat()
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return True
    
    def reset_stats(self):
        """重置统计"""
        self.results.clear()
        self.stats = {
            'total_tests': 0,
            'successful': 0,
            'failed': 0,
            'latencies': [],
            'start_time': None,
            'end_time': None
        }


class NetworkTestGUI:
    """图形界面类"""
    
    def __init__(self):
        self.tester = NetworkTester()
        self.test_thread = None
        self.timer_thread = None
        
        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("网络测试工具 - Network Test Tool")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # 设置样式
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        self.setup_ui()
        
    def setup_ui(self):
        """设置用户界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # === 输入区域 ===
        input_frame = ttk.LabelFrame(main_frame, text="目标设置", padding="10")
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 目标输入
        ttk.Label(input_frame, text="域名/IP:").grid(row=0, column=0, padx=(0, 5), sticky=tk.W)
        self.target_entry = ttk.Entry(input_frame, width=30)
        self.target_entry.insert(0, "www.google.com")
        self.target_entry.grid(row=0, column=1, padx=(0, 10), sticky=tk.W)
        
        # 端口输入
        ttk.Label(input_frame, text="端口 (可选):").grid(row=0, column=2, padx=(0, 5), sticky=tk.W)
        self.port_entry = ttk.Entry(input_frame, width=10)
        self.port_entry.grid(row=0, column=3, padx=(0, 10), sticky=tk.W)
        ttk.Label(input_frame, text="(留空则使用 Ping)").grid(row=0, column=4, sticky=tk.W)
        
        # 测试间隔
        ttk.Label(input_frame, text="间隔 (秒):").grid(row=1, column=0, padx=(0, 5), sticky=tk.W, pady=(10, 0))
        self.interval_spin = ttk.Spinbox(input_frame, from_=0.5, to=60, width=10)
        self.interval_spin.set(1)
        self.interval_spin.grid(row=1, column=1, padx=(0, 10), sticky=tk.W, pady=(10, 0))
        
        # 定时设置
        ttk.Label(input_frame, text="定时 (分钟):").grid(row=1, column=2, padx=(0, 5), sticky=tk.W, pady=(10, 0))
        self.duration_spin = ttk.Spinbox(input_frame, from_=1, to=1440, width=10)
        self.duration_spin.set(0)
        self.duration_spin.grid(row=1, column=3, padx=(0, 10), sticky=tk.W, pady=(10, 0))
        ttk.Label(input_frame, text="(0=持续)").grid(row=1, column=4, sticky=tk.W, pady=(10, 0))
        
        # === 按钮区域 ===
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.start_btn = ttk.Button(button_frame, text="开始测试", command=self.start_test)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.stop_btn = ttk.Button(button_frame, text="停止测试", command=self.stop_test, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(button_frame, text="获取域名信息", command=self.get_domain_info).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(button_frame, text="导出结果", command=self.export_results).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(button_frame, text="清空统计", command=self.clear_stats).pack(side=tk.LEFT, padx=(0, 5))
        
        # === 实时状态区域 ===
        status_frame = ttk.LabelFrame(main_frame, text="实时状态", padding="10")
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.status_label = ttk.Label(status_frame, text="状态：就绪", foreground="green")
        self.status_label.pack(side=tk.LEFT, padx=(0, 20))
        
        self.current_latency_label = ttk.Label(status_frame, text="当前延迟：-- ms")
        self.current_latency_label.pack(side=tk.LEFT, padx=(0, 20))
        
        self.packet_loss_label = ttk.Label(status_frame, text="丢包率：--%")
        self.packet_loss_label.pack(side=tk.LEFT)
        
        # === 统计区域 ===
        stats_frame = ttk.LabelFrame(main_frame, text="统计数据", padding="10")
        stats_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 统计网格
        stats_grid = ttk.Frame(stats_frame)
        stats_grid.pack(fill=tk.X)
        
        self.stat_labels = {}
        stat_items = [
            ("总测试数", "total"),
            ("成功", "successful"),
            ("失败", "failed"),
            ("成功率", "success_rate"),
            ("平均延迟", "avg_latency"),
            ("最小延迟", "min_latency"),
            ("最大延迟", "max_latency"),
            ("抖动", "jitter"),
            ("标准差", "std_dev"),
            ("运行时长", "duration")
        ]
        
        for i, (label_text, key) in enumerate(stat_items):
            row = i // 5
            col = (i % 5) * 2
            
            ttk.Label(stats_grid, text=f"{label_text}:").grid(row=row, column=col, sticky=tk.W, padx=(0, 5), pady=2)
            value_label = ttk.Label(stats_grid, text="--", foreground="blue")
            value_label.grid(row=row, column=col+1, sticky=tk.W, padx=(0, 20), pady=2)
            self.stat_labels[key] = value_label
        
        # === 日志区域 ===
        log_frame = ttk.LabelFrame(main_frame, text="测试日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 配置标签颜色
        self.log_text.tag_config("success", foreground="green")
        self.log_text.tag_config("error", foreground="red")
        self.log_text.tag_config("info", foreground="blue")
        self.log_text.tag_config("warning", foreground="orange")
        
        # === 进度条 ===
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(10, 0))
        
    def log(self, message, tag=None):
        """添加日志"""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n", tag)
        self.log_text.see(tk.END)
    
    def update_stats_display(self):
        """更新统计显示"""
        stats = self.tester.get_statistics()
        
        updates = {
            'total': str(stats['total']),
            'successful': str(stats['successful']),
            'failed': str(stats['failed']),
            'success_rate': f"{stats['success_rate']:.2f}%",
            'avg_latency': f"{stats['avg_latency']:.2f} ms" if stats['avg_latency'] else "--",
            'min_latency': f"{stats['min_latency']:.2f} ms" if stats['min_latency'] else "--",
            'max_latency': f"{stats['max_latency']:.2f} ms" if stats['max_latency'] else "--",
            'jitter': f"{stats['jitter']:.2f} ms" if stats['jitter'] else "--",
            'std_dev': f"{stats['std_dev']:.2f}" if stats['std_dev'] else "--",
            'duration': f"{stats['duration']:.1f} s" if stats['duration'] else "--"
        }
        
        for key, value in updates.items():
            if key in self.stat_labels:
                self.stat_labels[key].config(text=value)
    
    def test_callback(self, result, stats):
        """测试回调函数"""
        def update():
            if result['success']:
                self.log(f"✓ {result['target']}:{result.get('port', 'N/A')} - 延迟：{result['latency']:.2f} ms", "success")
                self.current_latency_label.config(text=f"当前延迟：{result['latency']:.2f} ms", foreground="green")
            else:
                self.log(f"✗ {result['target']}:{result.get('port', 'N/A')} - 失败：{result.get('error', 'Unknown')}", "error")
                self.current_latency_label.config(text="当前延迟：超时", foreground="red")
            
            # 计算丢包率
            if stats['total_tests'] > 0:
                loss_rate = (stats['failed'] / stats['total_tests']) * 100
                self.packet_loss_label.config(text=f"丢包率：{loss_rate:.1f}%")
            
            self.update_stats_display()
            
            # 更新进度条（如果有时长限制）
            if self.test_duration > 0 and self.test_start_time:
                elapsed = (datetime.datetime.now() - self.test_start_time).total_seconds()
                progress = min(100, (elapsed / (self.test_duration * 60)) * 100)
                self.progress_var.set(progress)
        
        self.root.after(0, update)
    
    def start_test(self):
        """开始测试"""
        target = self.target_entry.get().strip()
        if not target:
            messagebox.showerror("错误", "请输入域名或 IP 地址")
            return
        
        port_str = self.port_entry.get().strip()
        port = int(port_str) if port_str else None
        
        try:
            interval = float(self.interval_spin.get())
            self.test_duration = int(self.duration_spin.get())
        except ValueError:
            messagebox.showerror("错误", "间隔和时长必须是数字")
            return
        
        self.tester.reset_stats()
        self.log_text.delete(1.0, tk.END)
        self.log(f"开始测试目标：{target}:{port if port else 'ICMP'}", "info")
        self.log(f"测试间隔：{interval}秒", "info")
        
        if self.test_duration > 0:
            self.log(f"定时时长：{self.test_duration}分钟", "info")
        else:
            self.log("模式：持续测试", "info")
        
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_label.config(text="状态：测试中...", foreground="orange")
        
        self.test_start_time = datetime.datetime.now()
        self.progress_var.set(0)
        
        # 启动测试线程
        self.test_thread = threading.Thread(
            target=self.tester.continuous_test,
            args=(target, port, interval, self.test_callback),
            daemon=True
        )
        self.test_thread.start()
        
        # 如果设置了定时，启动定时器
        if self.test_duration > 0:
            self.timer_thread = threading.Thread(target=self.auto_stop_timer, daemon=True)
            self.timer_thread.start()
    
    def auto_stop_timer(self):
        """自动停止定时器"""
        time.sleep(self.test_duration * 60)
        if self.tester.is_testing:
            self.root.after(0, self.stop_test)
    
    def stop_test(self):
        """停止测试"""
        self.log("正在停止测试...", "warning")
        self.tester.stop_test()
        
        # 等待线程结束
        if self.test_thread and self.test_thread.is_alive():
            self.test_thread.join(timeout=2)
        
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_label.config(text="状态：已停止", foreground="red")
        self.log("测试已停止", "warning")
        
        # 显示最终统计
        stats = self.tester.get_statistics()
        self.log("=" * 50, "info")
        self.log("最终统计:", "info")
        self.log(f"  总测试数：{stats['total']}", "info")
        self.log(f"  成功率：{stats['success_rate']:.2f}%", "info")
        if stats['avg_latency']:
            self.log(f"  平均延迟：{stats['avg_latency']:.2f} ms", "info")
            self.log(f"  最小延迟：{stats['min_latency']:.2f} ms", "info")
            self.log(f"  最大延迟：{stats['max_latency']:.2f} ms", "info")
            self.log(f"  抖动：{stats['jitter']:.2f} ms", "info")
    
    def get_domain_info(self):
        """获取域名信息"""
        target = self.target_entry.get().strip()
        if not target:
            messagebox.showerror("错误", "请输入域名")
            return
        
        self.log(f"查询域名信息：{target}", "info")
        
        def query():
            try:
                # 解析 IP
                ip = socket.gethostbyname(target)
                self.root.after(0, lambda: self.log(f"  IP 地址：{ip}", "success"))
                
                # 反向查询
                try:
                    hostname = socket.gethostbyaddr(ip)[0]
                    self.root.after(0, lambda: self.log(f"  主机名：{hostname}", "success"))
                except:
                    self.root.after(0, lambda: self.log(f"  主机名：无法解析", "warning"))
                
                # 测试常见端口
                common_ports = [80, 443, 22, 21, 25, 53]
                for port in common_ports:
                    is_open = self.tester.test_port(ip, port, timeout=2)
                    status = "开放" if is_open else "关闭"
                    color = "success" if is_open else "error"
                    self.root.after(0, lambda p=port, s=status, c=color: self.log(f"  端口 {p}: {s}", c))
                
                self.root.after(0, lambda: messagebox.showinfo("完成", "域名信息查询完成"))
                
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("错误", f"查询失败：{str(e)}"))
        
        threading.Thread(target=query, daemon=True).start()
    
    def export_results(self):
        """导出结果"""
        if self.tester.stats['total_tests'] == 0:
            messagebox.showwarning("警告", "暂无测试数据可导出")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile=f"network_test_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        if filename:
            try:
                self.tester.export_results(filename)
                messagebox.showinfo("成功", f"结果已导出到:\n{filename}")
                self.log(f"结果已导出：{filename}", "info")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败：{str(e)}")
    
    def clear_stats(self):
        """清空统计"""
        if messagebox.askyesno("确认", "确定要清空所有统计数据吗？"):
            self.tester.reset_stats()
            self.log_text.delete(1.0, tk.END)
            self.update_stats_display()
            self.current_latency_label.config(text="当前延迟：-- ms")
            self.packet_loss_label.config(text="丢包率：--%")
            self.progress_var.set(0)
            self.status_label.config(text="状态：就绪", foreground="green")
            self.log("统计已清空", "info")
    
    def run(self):
        """运行应用"""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()
    
    def on_closing(self):
        """关闭窗口处理"""
        if self.tester.is_testing:
            if messagebox.askokcancel("退出", "测试正在进行中，确定要退出吗？"):
                self.tester.stop_test()
                time.sleep(0.5)
                self.root.destroy()
        else:
            self.root.destroy()


def main():
    """主函数"""
    app = NetworkTestGUI()
    app.run()


if __name__ == "__main__":
    main()
