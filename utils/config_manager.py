#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理工具
提供配置的查看、修改和验证功能
"""

import os
import sys
import json
from pathlib import Path
from .config import config

def show_config():
    """显示当前配置"""
    print("=" * 60)
    print("知识图谱Neo4j可视化系统 - 当前配置")
    print("=" * 60)
    
    # Neo4j配置
    print("\n📊 Neo4j数据库配置:")
    print(f"  URI: {config.NEO4J_URI}")
    print(f"  用户: {config.NEO4J_USER}")
    print(f"  数据库: {config.NEO4J_DATABASE}")
    print(f"  密码: {'*' * len(config.NEO4J_PASSWORD)}")
    
    # 数据配置
    print("\n📁 数据文件配置:")
    print(f"  数据路径: {config.DATA_PATH}")
    print(f"  实体文件: {config.ENTITIES_FILE}")
    print(f"  关系文件: {config.RELATIONSHIPS_FILE}")
    print(f"  社区文件: {config.COMMUNITIES_FILE}")
    
    # 可视化配置
    print("\n🎨 可视化配置:")
    print(f"  最大实体数: {config.MAX_ENTITIES}")
    print(f"  最大关系数: {config.MAX_RELATIONSHIPS}")
    print(f"  默认实体类型过滤: {config.DEFAULT_ENTITY_TYPE_FILTER}")
    print(f"  颜色方案: {config.COLOR_SCHEME}")
    print(f"  节点大小倍数: {config.NODE_SIZE_MULTIPLIER}")
    
    # Streamlit配置
    print("\n🌐 Web应用配置:")
    print(f"  端口: {config.STREAMLIT_PORT}")
    print(f"  主机: {config.STREAMLIT_HOST}")
    print(f"  主题: {config.STREAMLIT_THEME}")
    
    # 其他配置
    print("\n⚙️ 其他配置:")
    print(f"  日志级别: {config.LOG_LEVEL}")
    print(f"  导入时清空数据库: {config.CLEAR_DATABASE_ON_IMPORT}")
    print(f"  创建索引: {config.CREATE_INDEXES}")
    print(f"  启用缓存: {config.ENABLE_CACHE}")
    
    print("=" * 60)

def validate_config():
    """验证配置"""
    print("🔍 验证配置...")
    
    # 验证数据路径
    if not os.path.exists(config.DATA_PATH):
        print(f"❌ 数据路径不存在: {config.DATA_PATH}")
        return False
    
    # 验证数据文件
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
    
    if missing_files:
        print(f"❌ 缺少必需的数据文件: {', '.join(missing_files)}")
        return False
    
    # 验证端口
    if not (1 <= config.STREAMLIT_PORT <= 65535):
        print(f"❌ 无效的端口号: {config.STREAMLIT_PORT}")
        return False
    
    print("✅ 配置验证通过")
    return True

def create_env_file():
    """创建环境变量配置文件"""
    env_content = f"""# 知识图谱Neo4j可视化系统环境变量配置
# 修改以下配置后重新启动应用

# Neo4j数据库配置
NEO4J_URI={config.NEO4J_URI}
NEO4J_USER={config.NEO4J_USER}
NEO4J_PASSWORD={config.NEO4J_PASSWORD}
NEO4J_DATABASE={config.NEO4J_DATABASE}

# 数据文件路径配置
DATA_PATH={config.DATA_PATH}

# 数据文件名称配置
ENTITIES_FILE={config.ENTITIES_FILE}
RELATIONSHIPS_FILE={config.RELATIONSHIPS_FILE}
COMMUNITIES_FILE={config.COMMUNITIES_FILE}
DOCUMENTS_FILE={config.DOCUMENTS_FILE}
TEXT_UNITS_FILE={config.TEXT_UNITS_FILE}
STATS_FILE={config.STATS_FILE}
CONTEXT_FILE={config.CONTEXT_FILE}

# 数据导入配置
CLEAR_DATABASE_ON_IMPORT={str(config.CLEAR_DATABASE_ON_IMPORT).lower()}
BATCH_SIZE={config.BATCH_SIZE}
CREATE_INDEXES={str(config.CREATE_INDEXES).lower()}

# 可视化配置
MAX_ENTITIES={config.MAX_ENTITIES}
MAX_RELATIONSHIPS={config.MAX_RELATIONSHIPS}
DEFAULT_ENTITY_TYPE_FILTER={config.DEFAULT_ENTITY_TYPE_FILTER}

# Streamlit配置
STREAMLIT_PORT={config.STREAMLIT_PORT}
STREAMLIT_HOST={config.STREAMLIT_HOST}
STREAMLIT_THEME={config.STREAMLIT_THEME}

# 日志配置
LOG_LEVEL={config.LOG_LEVEL}
LOG_FORMAT={config.LOG_FORMAT}

# 可视化样式配置
COLOR_SCHEME={config.COLOR_SCHEME}
NODE_SIZE_MULTIPLIER={config.NODE_SIZE_MULTIPLIER}
EDGE_WIDTH_MULTIPLIER={config.EDGE_WIDTH_MULTIPLIER}

# 查询配置
DEFAULT_QUERY_LIMIT={config.DEFAULT_QUERY_LIMIT}
QUERY_TIMEOUT={config.QUERY_TIMEOUT}

# 缓存配置
ENABLE_CACHE={str(config.ENABLE_CACHE).lower()}
CACHE_TTL={config.CACHE_TTL}
"""
    
    with open('.env', 'w', encoding='utf-8') as f:
        f.write(env_content)
    
    print("✅ 已创建 .env 配置文件")
    print("💡 修改 .env 文件中的配置后重新启动应用")

def show_help():
    """显示帮助信息"""
    print("=" * 60)
    print("配置管理工具使用说明")
    print("=" * 60)
    print()
    print("命令:")
    print("  python config_manager.py show      - 显示当前配置")
    print("  python config_manager.py validate  - 验证配置")
    print("  python config_manager.py create    - 创建 .env 配置文件")
    print("  python config_manager.py help      - 显示此帮助信息")
    print()
    print("配置修改方法:")
    print("1. 直接修改 config.py 文件")
    print("2. 创建 .env 文件并设置环境变量")
    print("3. 在命令行中设置环境变量")
    print()
    print("示例:")
    print("  export NEO4J_URI=bolt://localhost:7687")
    print("  export DATA_PATH=/path/to/your/data")
    print("=" * 60)

def main():
    """主函数"""
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == 'show':
        show_config()
    elif command == 'validate':
        validate_config()
    elif command == 'create':
        create_env_file()
    elif command == 'help':
        show_help()
    else:
        print(f"未知命令: {command}")
        show_help()

if __name__ == "__main__":
    main()

