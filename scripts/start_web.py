#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web应用启动脚本
专门用于启动Streamlit Web应用
"""

import sys
import subprocess
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def main():
    """启动Web应用"""
    print("🌐 启动知识图谱可视化Web应用...")
    print("=" * 50)
    print("请在浏览器中访问: http://localhost:8501")
    print("按 Ctrl+C 停止应用")
    print("=" * 50)
    
    try:
        # 启动Streamlit应用
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", 
            str(project_root / "web" / "app.py"),
            "--server.port", "8501",
            "--server.address", "localhost"
        ])
    except KeyboardInterrupt:
        print("\n👋 Web应用已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")

if __name__ == "__main__":
    main()
