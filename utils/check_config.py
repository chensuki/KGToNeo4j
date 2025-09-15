#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置检查脚本
检查Neo4j连接、数据文件等配置是否正确
"""

import os
import sys
import pandas as pd
import json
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
    print(f"📁 数据目录: {config.DATA_PATH}")
    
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

def check_json_file(json_file_path: str):
    """检查JSON文件格式是否正确"""
    print(f"🔍 检查JSON文件: {json_file_path}")
    
    # 如果文件不存在，尝试在配置的数据路径中搜索
    if not os.path.exists(json_file_path):
        # 如果已经是绝对路径，直接返回失败
        if os.path.isabs(json_file_path):
            print(f"❌ JSON文件不存在: {json_file_path}")
            return False
        
        # 在配置的数据路径中搜索
        search_paths = [
            os.path.join(config.DATA_PATH, json_file_path),
            os.path.join(config.DATA_PATH, "graphs", json_file_path),
            os.path.join(config.DATA_PATH, "json", json_file_path),
            os.path.join(config.DATA_PATH, "data", json_file_path),
        ]
        
        found_file = None
        for search_path in search_paths:
            if os.path.exists(search_path):
                found_file = search_path
                print(f"💡 在数据目录中找到文件: {found_file}")
                break
        
        if not found_file:
            print(f"❌ JSON文件不存在: {json_file_path}")
            print(f"💡 搜索路径:")
            print(f"   - {config.DATA_PATH}")
            print(f"   - {os.path.join(config.DATA_PATH, 'graphs')}")
            print(f"   - {os.path.join(config.DATA_PATH, 'json')}")
            print(f"   - {os.path.join(config.DATA_PATH, 'data')}")
            return False
        
        json_file_path = found_file
    
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if not isinstance(data, list):
            print("❌ JSON文件格式错误: 根元素应该是数组")
            return False
        
        if len(data) == 0:
            print("❌ JSON文件为空")
            return False
        
        # 检查第一个元素的格式
        first_item = data[0]
        required_fields = ['start_node', 'relation', 'end_node']
        
        for field in required_fields:
            if field not in first_item:
                print(f"❌ JSON文件格式错误: 缺少必需字段 '{field}'")
                return False
        
        # 检查节点格式
        start_node = first_item['start_node']
        end_node = first_item['end_node']
        
        if 'label' not in start_node or 'properties' not in start_node:
            print("❌ JSON文件格式错误: start_node缺少'label'或'properties'字段")
            return False
        
        if 'label' not in end_node or 'properties' not in end_node:
            print("❌ JSON文件格式错误: end_node缺少'label'或'properties'字段")
            return False
        
        # 统计信息
        entity_count = 0
        relationship_count = len(data)
        entity_types = set()
        relation_types = set()
        
        for item in data:
            # 统计实体类型
            start_label = item['start_node']['label']
            end_label = item['end_node']['label']
            entity_types.add(start_label)
            entity_types.add(end_label)
            
            # 统计关系类型
            relation_types.add(item['relation'])
        
        print(f"✅ JSON文件格式正确")
        print(f"   关系数量: {relationship_count}")
        print(f"   实体类型: {', '.join(sorted(entity_types))}")
        print(f"   关系类型: {', '.join(sorted(relation_types))}")
        
        return True
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON文件格式错误: {e}")
        return False
    except Exception as e:
        print(f"❌ 检查JSON文件失败: {e}")
        return False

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
    import argparse
    
    parser = argparse.ArgumentParser(description='配置检查工具')
    parser.add_argument('--json-file', help='检查指定的JSON文件')
    parser.add_argument('--skip-parquet', action='store_true', help='跳过Parquet文件检查')
    
    args = parser.parse_args()
    
    print("=" * 50)
    print("知识图谱Neo4j可视化系统 - 配置检查")
    print("=" * 50)
    
    all_checks_passed = True
    
    # 检查JSON文件（如果指定）
    if args.json_file:
        if not check_json_file(args.json_file):
            all_checks_passed = False
    elif not args.skip_parquet:
        # 检查Parquet数据文件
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
        if args.json_file:
            print(f"1. 运行JSON数据导入: python main.py import-json {args.json_file}")
        else:
            print("1. 运行数据导入: python main.py import")
        print("2. 启动可视化: python main.py web")
    else:
        print("❌ 部分检查失败，请解决上述问题后重试")
    print("=" * 50)

if __name__ == "__main__":
    main()
