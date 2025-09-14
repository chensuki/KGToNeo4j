#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
启动脚本
提供快速启动各种功能的便捷方式
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def start_web_app():
    """启动Web应用"""
    print("🌐 启动知识图谱可视化Web应用...")
    from web.app import main
    main()

def start_importer():
    """启动数据导入"""
    print("📊 启动数据导入...")
    from kg.importer import main
    main()

def check_system():
    """检查系统配置"""
    print("🔍 检查系统配置...")
    from utils.check_config import main
    main()

def show_config():
    """显示配置"""
    print("⚙️ 显示当前配置...")
    from utils.config_manager import show_config
    show_config()

def main():
    """主函数"""
    print("=" * 60)
    print("🕸️ 知识图谱Neo4j可视化系统")
    print("=" * 60)
    print("请选择要执行的操作：")
    print("1. 启动Web可视化界面")
    print("2. 导入数据到Neo4j")
    print("3. 检查系统配置")
    print("4. 显示当前配置")
    print("5. 退出")
    print("=" * 60)
    
    while True:
        try:
            choice = input("\n请输入选项 (1-5): ").strip()
            
            if choice == '1':
                start_web_app()
                break
            elif choice == '2':
                start_importer()
                break
            elif choice == '3':
                check_system()
                break
            elif choice == '4':
                show_config()
                break
            elif choice == '5':
                print("👋 再见！")
                break
            else:
                print("❌ 无效选项，请输入 1-5")
                
        except KeyboardInterrupt:
            print("\n👋 再见！")
            break
        except Exception as e:
            print(f"❌ 执行失败: {e}")

if __name__ == "__main__":
    main()
