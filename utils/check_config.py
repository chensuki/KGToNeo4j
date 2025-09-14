#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置检查脚本
检查Neo4j连接、数据文件等配置是否正确
"""

import os
import sys
import pandas as pd
from pathlib import Path
from neo4j import GraphDatabase
import logging
from .config import config

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_data_files():
    """检查数据文件是否存在"""
    print("🔍 检查数据文件...")
    
    if not os.path.exists(config.DATA_PATH):
        print(f"❌ 数据路径不存在: {config.DATA_PATH}")
        return False
    
    required_files = [
        config.ENTITIES_FILE,
        config.RELATIONSHIPS_FILE, 
        config.COMMUNITIES_FILE
    ]
    
    missing_files = []
    for file in required_files:
        file_path = config.get_data_file_path(file)
        if not os.path.exists(file_path):
            missing_files.append(file)
        else:
            print(f"✅ 找到文件: {file}")
    
    if missing_files:
        print(f"❌ 缺少文件: {', '.join(missing_files)}")
        return False
    
    return True

def check_data_format():
    """检查数据格式是否正确"""
    print("\n🔍 检查数据格式...")
    
    try:
        # 检查实体数据
        entities_file = config.get_data_file_path(config.ENTITIES_FILE)
        entities_df = pd.read_parquet(entities_file)
        print(f"✅ 实体数据: {len(entities_df)} 个实体")
        print(f"   列: {list(entities_df.columns)}")
        
        # 检查关系数据
        relationships_file = config.get_data_file_path(config.RELATIONSHIPS_FILE)
        relationships_df = pd.read_parquet(relationships_file)
        print(f"✅ 关系数据: {len(relationships_df)} 个关系")
        print(f"   列: {list(relationships_df.columns)}")
        
        # 检查社区数据
        communities_file = config.get_data_file_path(config.COMMUNITIES_FILE)
        communities_df = pd.read_parquet(communities_file)
        print(f"✅ 社区数据: {len(communities_df)} 个社区")
        print(f"   列: {list(communities_df.columns)}")
        
        return True
        
    except Exception as e:
        print(f"❌ 数据格式检查失败: {e}")
        return False

def check_neo4j_connection():
    """检查Neo4j连接"""
    print(f"\n🔍 检查Neo4j连接...")
    print(f"   URI: {config.NEO4J_URI}")
    print(f"   用户: {config.NEO4J_USER}")
    
    try:
        driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
        with driver.session(database=config.NEO4J_DATABASE) as session:
            result = session.run("RETURN 1 as test")
            test_value = result.single()["test"]
            if test_value == 1:
                print("✅ Neo4j连接成功")
                driver.close()
                return True
            else:
                print("❌ Neo4j连接测试失败")
                driver.close()
                return False
    except Exception as e:
        print(f"❌ Neo4j连接失败: {e}")
        return False

def check_dependencies():
    """检查Python依赖"""
    print("\n🔍 检查Python依赖...")
    
    required_packages = [
        'pandas',
        'neo4j', 
        'pyarrow',
        'streamlit',
        'plotly',
        'numpy'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package}")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n❌ 缺少依赖: {', '.join(missing_packages)}")
        print("请运行: pip install -r requirements.txt")
        return False
    
    return True

def main():
    """主函数"""
    print("=" * 50)
    print("知识图谱Neo4j可视化系统 - 配置检查")
    print("=" * 50)
    
    all_checks_passed = True
    
    # 检查数据文件
    if not check_data_files():
        all_checks_passed = False
    
    # 检查数据格式
    if not check_data_format():
        all_checks_passed = False
    
    # 检查依赖
    if not check_dependencies():
        all_checks_passed = False
    
    # 检查Neo4j连接
    if not check_neo4j_connection():
        all_checks_passed = False
        print("\n💡 Neo4j连接失败的可能原因:")
        print("   1. Neo4j服务未启动")
        print("   2. 连接参数不正确")
        print("   3. 防火墙阻止连接")
        print("   4. 数据库未创建")
        print(f"   5. 当前配置: {config.NEO4J_URI}, 用户: {config.NEO4J_USER}")
    
    print("\n" + "=" * 50)
    if all_checks_passed:
        print("🎉 所有检查通过！系统可以正常运行")
        print("\n下一步:")
        print("1. 运行数据导入: python neo4j_importer.py")
        print("2. 启动可视化: streamlit run app.py")
    else:
        print("❌ 部分检查失败，请解决上述问题后重试")
    print("=" * 50)

if __name__ == "__main__":
    main()
