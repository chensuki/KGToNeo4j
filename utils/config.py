#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱Neo4j可视化系统配置文件
集中管理所有配置参数，支持环境变量覆盖
"""

import os
from pathlib import Path
from typing import Dict, Any

# 尝试加载.env文件
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

class Config:
    """配置管理类"""
    
    def __init__(self):
        """初始化配置"""
        self.load_config()
    
    def load_config(self):
        """加载配置参数"""
        
        # Neo4j数据库配置
        self.NEO4J_URI = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
        self.NEO4J_USER = os.getenv('NEO4J_USER', 'neo4j')
        self.NEO4J_PASSWORD = os.getenv('NEO4J_PASSWORD', 'password')
        self.NEO4J_DATABASE = os.getenv('NEO4J_DATABASE', 'neo4j')
        
        # 数据文件路径配置
        self.DATA_PATH = os.getenv('DATA_PATH', r'D:\Documents\AProject113\Context_engineering\KnowledgeGraph\GraphRAG\ragtest\output')
        
        # 确保数据路径存在
        if not os.path.exists(self.DATA_PATH):
            # 尝试相对路径
            relative_path = os.path.join(os.getcwd(), 'data')
            if os.path.exists(relative_path):
                self.DATA_PATH = relative_path
            else:
                print(f"警告: 数据路径不存在: {self.DATA_PATH}")
        
        # 数据文件名称配置
        self.ENTITIES_FILE = os.getenv('ENTITIES_FILE', 'entities.parquet')
        self.RELATIONSHIPS_FILE = os.getenv('RELATIONSHIPS_FILE', 'relationships.parquet')
        self.COMMUNITIES_FILE = os.getenv('COMMUNITIES_FILE', 'communities.parquet')
        self.DOCUMENTS_FILE = os.getenv('DOCUMENTS_FILE', 'documents.parquet')
        self.TEXT_UNITS_FILE = os.getenv('TEXT_UNITS_FILE', 'text_units.parquet')
        self.STATS_FILE = os.getenv('STATS_FILE', 'stats.json')
        self.CONTEXT_FILE = os.getenv('CONTEXT_FILE', 'context.json')
        
        # 数据导入配置
        self.CLEAR_DATABASE_ON_IMPORT = os.getenv('CLEAR_DATABASE_ON_IMPORT', 'true').lower() == 'true'
        self.BATCH_SIZE = int(os.getenv('BATCH_SIZE', '1000'))
        self.CREATE_INDEXES = os.getenv('CREATE_INDEXES', 'true').lower() == 'true'
        # 增量更新：有则更新、无则新增
        self.INCREMENTAL_UPDATE = os.getenv('INCREMENTAL_UPDATE', 'true').lower() == 'true'
        # 删除当前批次中不存在的数据（硬删除）
        self.REMOVE_MISSING = os.getenv('REMOVE_MISSING', 'false').lower() == 'true'
        
        # 可视化配置
        self.MAX_ENTITIES = int(os.getenv('MAX_ENTITIES', '100'))
        self.MAX_RELATIONSHIPS = int(os.getenv('MAX_RELATIONSHIPS', '200'))
        self.DEFAULT_ENTITY_TYPE_FILTER = os.getenv('DEFAULT_ENTITY_TYPE_FILTER', '全部')
        
        # Streamlit配置
        self.STREAMLIT_PORT = int(os.getenv('STREAMLIT_PORT', '8501'))
        self.STREAMLIT_HOST = os.getenv('STREAMLIT_HOST', 'localhost')
        self.STREAMLIT_THEME = os.getenv('STREAMLIT_THEME', 'light')
        
        # 日志配置
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
        self.LOG_FORMAT = os.getenv('LOG_FORMAT', '%(asctime)s - %(levelname)s - %(message)s')
        
        # 可视化样式配置
        self.COLOR_SCHEME = os.getenv('COLOR_SCHEME', 'Viridis')
        self.NODE_SIZE_MULTIPLIER = float(os.getenv('NODE_SIZE_MULTIPLIER', '3.0'))
        self.EDGE_WIDTH_MULTIPLIER = float(os.getenv('EDGE_WIDTH_MULTIPLIER', '1.0'))
        
        # 查询配置
        self.DEFAULT_QUERY_LIMIT = int(os.getenv('DEFAULT_QUERY_LIMIT', '100'))
        self.QUERY_TIMEOUT = int(os.getenv('QUERY_TIMEOUT', '30'))
        
        # 缓存配置
        self.ENABLE_CACHE = os.getenv('ENABLE_CACHE', 'true').lower() == 'true'
        self.CACHE_TTL = int(os.getenv('CACHE_TTL', '300'))  # 5分钟
    
    def get_data_file_path(self, filename: str) -> str:
        """获取数据文件的完整路径"""
        return os.path.join(self.DATA_PATH, filename)
    
    def get_neo4j_config(self) -> Dict[str, str]:
        """获取Neo4j连接配置"""
        return {
            'uri': self.NEO4J_URI,
            'user': self.NEO4J_USER,
            'password': self.NEO4J_PASSWORD,
            'database': self.NEO4J_DATABASE
        }
    
    def get_streamlit_config(self) -> Dict[str, Any]:
        """获取Streamlit配置"""
        return {
            'port': self.STREAMLIT_PORT,
            'host': self.STREAMLIT_HOST,
            'theme': self.STREAMLIT_THEME
        }
    
    def get_visualization_config(self) -> Dict[str, Any]:
        """获取可视化配置"""
        return {
            'max_entities': self.MAX_ENTITIES,
            'max_relationships': self.MAX_RELATIONSHIPS,
            'default_entity_type_filter': self.DEFAULT_ENTITY_TYPE_FILTER,
            'color_scheme': self.COLOR_SCHEME,
            'node_size_multiplier': self.NODE_SIZE_MULTIPLIER,
            'edge_width_multiplier': self.EDGE_WIDTH_MULTIPLIER
        }
    
    def validate_config(self, skip_parquet_files: bool = False) -> bool:
        """验证配置是否有效"""
        errors = []
        
        # 检查数据路径
        if not os.path.exists(self.DATA_PATH):
            errors.append(f"数据路径不存在: {self.DATA_PATH}")
        
        # 检查必需的数据文件（除非跳过Parquet文件检查）
        if not skip_parquet_files:
            required_files = [
                self.ENTITIES_FILE,
                self.RELATIONSHIPS_FILE,
                self.COMMUNITIES_FILE
            ]
            
            for file in required_files:
                file_path = self.get_data_file_path(file)
                if not os.path.exists(file_path):
                    errors.append(f"必需的数据文件不存在: {file_path}")
        
        # 检查端口配置
        if not (1 <= self.STREAMLIT_PORT <= 65535):
            errors.append(f"无效的端口号: {self.STREAMLIT_PORT}")
        
        if errors:
            print("配置验证失败:")
            for error in errors:
                print(f"  ❌ {error}")
            return False
        
        return True
    
    def print_config(self):
        """打印当前配置"""
        print("=" * 50)
        print("当前配置信息")
        print("=" * 50)
        print(f"Neo4j URI: {self.NEO4J_URI}")
        print(f"Neo4j 用户: {self.NEO4J_USER}")
        print(f"Neo4j 数据库: {self.NEO4J_DATABASE}")
        print(f"数据路径: {self.DATA_PATH}")
        print(f"最大实体数: {self.MAX_ENTITIES}")
        print(f"最大关系数: {self.MAX_RELATIONSHIPS}")
        print(f"Streamlit 端口: {self.STREAMLIT_PORT}")
        print(f"日志级别: {self.LOG_LEVEL}")
        print("=" * 50)

# 创建全局配置实例
config = Config()

# 导出常用配置
NEO4J_URI = config.NEO4J_URI
NEO4J_USER = config.NEO4J_USER
NEO4J_PASSWORD = config.NEO4J_PASSWORD
NEO4J_DATABASE = config.NEO4J_DATABASE
DATA_PATH = config.DATA_PATH
