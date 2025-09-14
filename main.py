#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱Neo4j可视化系统主入口
提供统一的命令行接口
"""

import sys
import argparse
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from kg.importer import main as import_main
from web.app import main as web_main
from utils.check_config import main as check_main
from utils.config_manager import main as config_main


def main():
    """主入口函数"""
    import sys  # 确保sys在函数内部可用
    
    parser = argparse.ArgumentParser(
        description='知识图谱Neo4j可视化系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python main.py import                    # 导入数据
  python main.py import --force           # 强制全量重建
  python main.py import --incremental     # 增量更新
  python main.py web                      # 启动Web界面
  python main.py check                    # 检查配置
  python main.py config show              # 显示配置
  python main.py config validate          # 验证配置
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 导入命令
    import_parser = subparsers.add_parser('import', help='导入数据到Neo4j')
    import_parser.add_argument('--force', '-f', action='store_true', 
                             help='强制全量重建，跳过确认提示')
    import_parser.add_argument('--incremental', '-i', action='store_true',
                             help='强制增量更新模式，覆盖配置文件设置')
    import_parser.add_argument('--no-clear', action='store_true',
                             help='不清空数据库，强制增量更新')
    
    # Web命令
    web_parser = subparsers.add_parser('web', help='启动Web可视化界面')
    
    # 检查命令
    check_parser = subparsers.add_parser('check', help='检查系统配置')
    
    # 配置命令
    config_parser = subparsers.add_parser('config', help='配置管理')
    config_subparsers = config_parser.add_subparsers(dest='config_command', help='配置子命令')
    config_subparsers.add_parser('show', help='显示当前配置')
    config_subparsers.add_parser('validate', help='验证配置')
    config_subparsers.add_parser('create', help='创建环境变量文件')
    config_subparsers.add_parser('help', help='显示配置帮助')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'import':
            # 设置导入参数
            sys.argv = ['neo4j_importer.py']
            if args.force:
                sys.argv.append('--force')
            if args.incremental:
                sys.argv.append('--incremental')
            if args.no_clear:
                sys.argv.append('--no-clear')
            import_main()
            
        elif args.command == 'web':
            # 启动Streamlit Web应用
            import subprocess
            import sys
            print("🌐 启动知识图谱可视化Web应用...")
            print("请在浏览器中访问: http://localhost:8501")
            subprocess.run([sys.executable, "-m", "streamlit", "run", "web/app.py"])
            
        elif args.command == 'check':
            check_main()
            
        elif args.command == 'config':
            if not args.config_command:
                config_parser.print_help()
                return
            sys.argv = ['config_manager.py', args.config_command]
            config_main()
            
    except KeyboardInterrupt:
        print("\n❌ 操作被用户中断")
    except Exception as e:
        print(f"❌ 执行失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
