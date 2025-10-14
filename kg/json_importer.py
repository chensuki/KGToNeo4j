#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JSON格式知识图谱数据导入Neo4j数据库的脚本
支持从JSON文件导入实体和关系数据
"""

import json
import pandas as pd
import numpy as np
from neo4j import GraphDatabase
import os
import sys
import argparse
from typing import Dict, List, Any, Set, Tuple
import logging
from utils.config import config
from .models import Entity, Relationship, Community, KnowledgeGraph

# 配置日志
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL), format=config.LOG_FORMAT)
logger = logging.getLogger(__name__)


class JSONKnowledgeGraphImporter:
    """JSON格式知识图谱数据导入器"""
    
    def __init__(self, uri: str = None, user: str = None, password: str = None, database: str = None):
        """
        初始化Neo4j连接
        
        Args:
            uri: Neo4j数据库URI (可选，默认使用配置文件)
            user: 用户名 (可选，默认使用配置文件)
            password: 密码 (可选，默认使用配置文件)
            database: 数据库名称 (可选，默认使用配置文件)
        """
        # 使用配置文件中的默认值
        self.uri = uri or config.NEO4J_URI
        self.user = user or config.NEO4J_USER
        self.password = password or config.NEO4J_PASSWORD
        self.database = database or config.NEO4J_DATABASE
        
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        self.entities = {}  # 存储实体信息
        self.relationships = []  # 存储关系信息
        self.entity_counter = 0
        self.relationship_counter = 0
    
    def close(self):
        """关闭数据库连接"""
        if self.driver:
            self.driver.close()
    
    def load_json_data(self, json_file_path: str) -> List[Dict]:
        """加载JSON数据文件"""
        # 如果文件不存在，尝试在配置的数据路径中搜索
        if not os.path.exists(json_file_path):
            if not os.path.isabs(json_file_path):
                # 在配置的数据路径中搜索
                search_paths = [
                    os.path.join(config.DATA_PATH, json_file_path),
                    os.path.join(config.DATA_PATH, "graphs", json_file_path),
                    os.path.join(config.DATA_PATH, "json", json_file_path),
                    os.path.join(config.DATA_PATH, "data", json_file_path),
                ]
                
                for search_path in search_paths:
                    if os.path.exists(search_path):
                        json_file_path = search_path
                        logger.info(f"在数据目录中找到文件: {json_file_path}")
                        break
                else:
                    raise FileNotFoundError(f"JSON文件不存在: {json_file_path}")
            else:
                raise FileNotFoundError(f"JSON文件不存在: {json_file_path}")
        
        try:
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            logger.info(f"成功加载JSON数据: {len(data)} 个关系")
            return data
        except Exception as e:
            logger.error(f"加载JSON文件失败: {e}")
            raise
    
    def extract_entities_from_json(self, json_data: List[Dict]) -> Dict[str, Dict]:
        """从JSON数据中提取实体信息"""
        entities = {}
        
        for item in json_data:
            # 处理起始节点
            start_node = item['start_node']
            start_id = self._create_entity_id(start_node)
            if start_id not in entities:
                entities[start_id] = self._extract_node_info(start_node, start_id)
            
            # 处理结束节点
            end_node = item['end_node']
            end_id = self._create_entity_id(end_node)
            if end_id not in entities:
                entities[end_id] = self._extract_node_info(end_node, end_id)
        
        logger.info(f"提取到 {len(entities)} 个唯一实体")
        return entities
    
    def _create_entity_id(self, node: Dict) -> str:
        """为节点创建唯一ID"""
        name = node['properties'].get('name', '')
        label = node['label']
        chunk_id = node['properties'].get('chunk id', '')
        return f"{label}_{name}_{chunk_id}".replace(' ', '_').replace(':', '_')
    
    def _extract_node_info(self, node: Dict, entity_id: str) -> Dict:
        """提取节点信息"""
        properties = node['properties']
        return {
            'id': entity_id,
            'title': properties.get('name', ''),
            'type': properties.get('schema_type', node['label']),
            'label': node['label'],
            'chunk_id': properties.get('chunk id', ''),
            'properties': properties,
            'x': np.random.uniform(-100, 100),  # 随机坐标
            'y': np.random.uniform(-100, 100),
            'frequency': 1,  # 默认频率
            'degree': 0  # 将在后续计算
        }
    
    def extract_relationships_from_json(self, json_data: List[Dict]) -> List[Dict]:
        """从JSON数据中提取关系信息"""
        relationships = []
        
        for item in json_data:
            start_id = self._create_entity_id(item['start_node'])
            end_id = self._create_entity_id(item['end_node'])
            relation_type = item['relation']
            
            relationship = {
                'id': f"rel_{self.relationship_counter}",
                'source': start_id,
                'target': end_id,
                'relation_type': relation_type,
                'weight': 1.0,  # 默认权重
                'properties': {
                    'relation': relation_type,
                    'chunk_id': item['start_node']['properties'].get('chunk id', '')
                }
            }
            relationships.append(relationship)
            self.relationship_counter += 1
        
        logger.info(f"提取到 {len(relationships)} 个关系")
        return relationships
    
    def calculate_entity_degrees(self):
        """计算实体的度数"""
        for entity_id in self.entities:
            degree = 0
            for rel in self.relationships:
                if rel['source'] == entity_id or rel['target'] == entity_id:
                    degree += 1
            self.entities[entity_id]['degree'] = degree
    
    def create_entities(self):
        """创建实体节点（动态标签 + 完整字段）"""
        logger.info("开始创建实体节点...")
        
        with self.driver.session(database=self.database) as session:
            for entity_id, entity_data in self.entities.items():
                # 获取实体类型，用于动态标签（清理特殊字符）
                entity_type = str(entity_data['type']).strip().replace(' ', '_').replace('-', '_')
                # 确保标签名称合法（只包含字母、数字、下划线）
                entity_type = ''.join(c if c.isalnum() or c == '_' else '_' for c in entity_type)
                if not entity_type or entity_type[0].isdigit():
                    entity_type = 'UnknownType'
                
                # 动态构建带有类型标签的Cypher查询
                # 使用方案A：Entity + 动态类型标签
                query = f"""
                MERGE (e:Entity {{id: $id}})
                SET e:{entity_type}
                SET e += {{
                    title: $title,
                    type: $type,
                    label: $label,
                    chunk_id: $chunk_id,
                    x: $x,
                    y: $y,
                    frequency: $frequency,
                    degree: $degree
                }}
                """
                
                session.run(query, 
                    id=entity_data['id'],
                    title=entity_data['title'],
                    type=entity_data['type'],
                    label=entity_data['label'],
                    chunk_id=entity_data['chunk_id'],
                    x=entity_data['x'],
                    y=entity_data['y'],
                    frequency=entity_data['frequency'],
                    degree=entity_data['degree']
                )
        
        logger.info(f"成功创建 {len(self.entities)} 个实体节点（动态标签）")
    
    def create_relationships(self):
        """创建关系边"""
        logger.info("开始创建关系边...")
        
        with self.driver.session(database=self.database) as session:
            for rel in self.relationships:
                # 使用MERGE创建关系
                query = """
                MATCH (source:Entity {id: $source_id})
                MATCH (target:Entity {id: $target_id})
                MERGE (source)-[r:RELATES_TO {id: $rel_id}]->(target)
                SET r += {
                    relation_type: $relation_type,
                    weight: $weight,
                    chunk_id: $chunk_id
                }
                """
                
                session.run(query,
                    source_id=rel['source'],
                    target_id=rel['target'],
                    rel_id=rel['id'],
                    relation_type=rel['relation_type'],
                    weight=rel['weight'],
                    chunk_id=rel['properties'].get('chunk_id', '')
                )
        
        logger.info(f"成功创建 {len(self.relationships)} 个关系边")
    
    def create_indexes(self):
        """创建索引和约束"""
        logger.info("开始创建索引...")
        
        with self.driver.session(database=self.database) as session:
            # 删除旧索引
            session.run("DROP INDEX entity_id_index IF EXISTS")
            session.run("DROP INDEX entity_title_index IF EXISTS")
            session.run("DROP INDEX entity_type_index IF EXISTS")
            session.run("DROP INDEX relationship_id_index IF EXISTS")
            
            # 创建实体索引
            session.run("CREATE INDEX entity_title_index IF NOT EXISTS FOR (e:Entity) ON (e.title)")
            session.run("CREATE INDEX entity_type_index IF NOT EXISTS FOR (e:Entity) ON (e.type)")
            session.run("CREATE INDEX entity_label_index IF NOT EXISTS FOR (e:Entity) ON (e.label)")
            
            # 创建关系索引
            session.run("CREATE INDEX relationship_id_index IF NOT EXISTS FOR ()-[r:RELATES_TO]-() ON (r.id)")
            session.run("CREATE INDEX relationship_type_index IF NOT EXISTS FOR ()-[r:RELATES_TO]-() ON (r.relation_type)")
            
            # 创建唯一约束
            session.run("CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE")
        
        logger.info("索引创建完成")
    
    def clear_database(self):
        """清空数据库"""
        logger.info("清空数据库...")
        with self.driver.session(database=self.database) as session:
            session.run("MATCH (n) DETACH DELETE n")
        logger.info("数据库已清空")
    
    def get_database_stats(self):
        """获取数据库统计信息（含动态标签统计）"""
        with self.driver.session(database=self.database) as session:
            # 实体统计
            entity_count = session.run("MATCH (e:Entity) RETURN count(e) as count").single()['count']
            
            # 关系统计
            rel_count = session.run("MATCH ()-[r:RELATES_TO]->() RETURN count(r) as count").single()['count']
            
            # 实体类型分布（基于type属性）
            type_dist = session.run("""
                MATCH (e:Entity) 
                RETURN e.type as type, count(e) as count 
                ORDER BY count DESC
            """).data()
            
            # 统计实体标签分布（动态标签）
            entity_labels = session.run("""
                MATCH (e:Entity)
                UNWIND labels(e) AS label
                WITH label
                WHERE label <> 'Entity'
                RETURN label, count(*) as count
                ORDER BY count DESC
            """).data()
            
            logger.info("=== 数据库统计信息 ===")
            logger.info(f"实体总数: {entity_count}")
            logger.info(f"关系总数: {rel_count}")
            logger.info("\n实体类型分布（type属性）:")
            for item in type_dist:
                logger.info(f"  {item['type']}: {item['count']}")
            logger.info("\n实体标签分布（Neo4j标签）:")
            for item in entity_labels:
                logger.info(f"  {item['label']}: {item['count']}")
    
    def import_json_data(self, json_file_path: str, clear_existing: bool = True):
        """导入JSON数据到Neo4j"""
        try:
            # 清空数据库（如果需要）
            if clear_existing:
                self.clear_database()
            
            # 加载JSON数据
            json_data = self.load_json_data(json_file_path)
            
            # 提取实体和关系
            self.entities = self.extract_entities_from_json(json_data)
            self.relationships = self.extract_relationships_from_json(json_data)
            
            # 计算实体度数
            self.calculate_entity_degrees()
            
            # 创建实体节点
            self.create_entities()
            
            # 创建关系边
            self.create_relationships()
            
            # 创建索引
            self.create_indexes()
            
            # 显示统计信息
            self.get_database_stats()
            
            logger.info("JSON数据导入完成！")
            
        except Exception as e:
            logger.error(f"导入失败: {e}")
            raise


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='JSON格式知识图谱数据导入Neo4j')
    parser.add_argument('json_file', help='JSON数据文件路径')
    parser.add_argument('--no-clear', action='store_true', help='不清空数据库')
    parser.add_argument('--force', action='store_true', help='强制全量重建，跳过确认提示')
    parser.add_argument('--uri', help='Neo4j数据库URI')
    parser.add_argument('--user', help='Neo4j用户名')
    parser.add_argument('--password', help='Neo4j密码')
    parser.add_argument('--database', help='Neo4j数据库名称')
    
    args = parser.parse_args()
    
    # 验证配置（跳过Parquet文件检查，因为JSON导入不需要这些文件）
    if not config.validate_config(skip_parquet_files=True):
        print("❌ 配置验证失败，请检查配置文件")
        return
    
    # 打印当前配置
    print("=" * 50)
    print("当前配置信息")
    print("=" * 50)
    print(f"Neo4j URI: {config.NEO4J_URI}")
    print(f"Neo4j 用户: {config.NEO4J_USER}")
    print(f"Neo4j 数据库: {config.NEO4J_DATABASE}")
    print(f"数据路径: {config.DATA_PATH}")
    print(f"最大实体数: {config.MAX_ENTITIES}")
    print(f"最大关系数: {config.MAX_RELATIONSHIPS}")
    print(f"Streamlit 端口: {config.STREAMLIT_PORT}")
    print(f"日志级别: {config.LOG_LEVEL}")
    print("=" * 50)
    
    # 确认操作
    if not args.force and not args.no_clear:
        print("⚠️  这将清空数据库并重新导入数据！")
        confirm = input("是否确认继续？(yes/no): ").strip().lower()
        if confirm not in ('yes', 'y'):
            print("❌ 操作已取消")
            sys.exit(0)
    
    # 创建导入器并执行导入
    importer = JSONKnowledgeGraphImporter(
        uri=args.uri,
        user=args.user,
        password=args.password,
        database=args.database
    )
    
    try:
        importer.import_json_data(args.json_file, clear_existing=not args.no_clear)
        print("\n✅ JSON数据导入成功！")
        print("您可以通过以下方式查看数据：")
        print(f"1. 打开Neo4j Browser: http://localhost:7474")
        print("2. 运行查询: MATCH (n) RETURN n LIMIT 25")
        print("3. 查看实体: MATCH (e:Entity) RETURN e LIMIT 10")
        print("4. 查看关系: MATCH (a)-[r:RELATES_TO]->(b) RETURN a, r, b LIMIT 10")
        print("5. 查看所有关系: MATCH (n)-[r]->(m) RETURN n, r, m")
        
    except Exception as e:
        print(f"❌ 导入失败: {e}")
    finally:
        importer.close()


if __name__ == "__main__":
    main()
