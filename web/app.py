#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱可视化Web应用
基于Streamlit的交互式可视化界面
"""

import streamlit as st
import subprocess
import sys
import os
from pathlib import Path
from utils.config import config

def check_dependencies():
    """检查依赖是否安装"""
    required_packages = [
        'streamlit',
        'plotly',
        'pandas',
        'neo4j',
        'pyarrow'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    return missing_packages

def install_dependencies(packages):
    """安装缺失的依赖"""
    for package in packages:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

def main():
    """主函数"""
    st.title("🕸️ 知识图谱可视化系统")
    st.markdown("---")
    
    # 检查依赖
    missing_deps = check_dependencies()
    if missing_deps:
        st.warning(f"缺少以下依赖: {', '.join(missing_deps)}")
        if st.button("安装依赖"):
            with st.spinner("正在安装依赖..."):
                install_dependencies(missing_deps)
            st.success("依赖安装完成！请刷新页面")
            return
    
    # 检查Neo4j连接
    st.subheader("🔧 系统检查")
    
    # 检查数据文件
    if not os.path.exists(config.DATA_PATH):
        st.error(f"数据路径不存在: {config.DATA_PATH}")
        return
    
    st.success("✅ 数据文件路径检查通过")
    
    # 提供操作选项
    st.subheader("🚀 操作选项")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 1. 数据导入")
        st.markdown("将parquet数据导入到Neo4j数据库")
        if st.button("开始导入数据", type="primary"):
            st.info("请确保Neo4j服务正在运行")
            st.code("python neo4j_importer.py", language="bash")
    
    with col2:
        st.markdown("### 2. 启动可视化")
        st.markdown("启动交互式可视化界面")
        if st.button("启动可视化界面", type="secondary"):
            st.info("正在启动可视化界面...")
            st.code("streamlit run neo4j_visualizer.py", language="bash")
    
    # 使用说明
    st.subheader("📖 使用说明")
    
    st.markdown("""
    ### 步骤1: 启动Neo4j服务
    1. 下载并安装Neo4j Desktop或Neo4j Community Edition
    2. 创建新数据库
    3. 启动数据库服务
    4. 记录连接信息（URI、用户名、密码）
    
    ### 步骤2: 导入数据
    1. 修改 `neo4j_importer.py` 中的连接信息
    2. 运行导入脚本: `python neo4j_importer.py`
    3. 等待导入完成
    
    ### 步骤3: 可视化
    1. 运行可视化脚本: `streamlit run neo4j_visualizer.py`
    2. 在浏览器中查看可视化结果
    3. 使用交互功能探索图谱
    
    ### 功能特性
    - 🕸️ 交互式网络图可视化
    - 📊 实体类型分布分析
    - 📈 度分布统计
    - 🏘️ 社区结构分析
    - 🔍 自定义Cypher查询
    - 📱 响应式Web界面
    """)
    
    # 系统信息
    st.subheader("ℹ️ 系统信息")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**数据文件位置:**")
        st.code(config.DATA_PATH)
        
        st.markdown("**数据文件:**")
        files = os.listdir(config.DATA_PATH)
        for file in files:
            if file.endswith('.parquet'):
                st.text(f"📄 {file}")
    
    with col2:
        st.markdown("**Python环境:**")
        st.code(f"Python {sys.version}")
        
        st.markdown("**工作目录:**")
        st.code(os.getcwd())

if __name__ == "__main__":
    main()
