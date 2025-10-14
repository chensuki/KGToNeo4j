#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱数据导入Neo4j数据库的脚本
支持从parquet文件导入实体、关系和社区数据
"""

import pandas as pd
import numpy as np
from neo4j import GraphDatabase
import json
import os
import sys
import argparse
from typing import Dict, List, Any
import logging
from utils.config import config
from .models import Entity, Relationship, Community, KnowledgeGraph

# 配置日志
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL), format=config.LOG_FORMAT)
logger = logging.getLogger(__name__)

class KnowledgeGraphImporter:
    """知识图谱数据导入器"""
    
    def __init__(self, uri: str = None, user: str = None, password: str = None):
        """
        初始化Neo4j连接
        
        Args:
            uri: Neo4j数据库URI (可选，默认使用配置文件)
            user: 用户名 (可选，默认使用配置文件)
            password: 密码 (可选，默认使用配置文件)
        """
        # 使用配置文件中的默认值
        self.uri = uri or config.NEO4J_URI
        self.user = user or config.NEO4J_USER
        self.password = password or config.NEO4J_PASSWORD
        
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        self.database = config.NEO4J_DATABASE
        self.data_path = config.DATA_PATH
        
    def close(self):
        """关闭数据库连接"""
        if self.driver:
            self.driver.close()
    
    def clear_database(self):
        """清空数据库"""
        with self.driver.session(database=self.database) as session:
            session.run("MATCH (n) DETACH DELETE n")
            logger.info("数据库已清空")
    
    def load_data(self):
        """加载parquet数据文件"""
        logger.info("开始加载数据文件...")
        
        # 加载实体数据
        entities_file = config.get_data_file_path(config.ENTITIES_FILE)
        entities_df = pd.read_parquet(entities_file)
        logger.info(f"加载实体数据: {len(entities_df)} 个实体")
        
        # 加载关系数据
        relationships_file = config.get_data_file_path(config.RELATIONSHIPS_FILE)
        relationships_df = pd.read_parquet(relationships_file)
        logger.info(f"加载关系数据: {len(relationships_df)} 个关系")
        
        # 加载社区数据
        communities_file = config.get_data_file_path(config.COMMUNITIES_FILE)
        communities_df = pd.read_parquet(communities_file)
        logger.info(f"加载社区数据: {len(communities_df)} 个社区")
        
        return entities_df, relationships_df, communities_df
    
    def create_entities(self, entities_df: pd.DataFrame):
        """创建实体节点（动态标签 + 完整字段）"""
        logger.info("开始创建实体节点...")
        
        with self.driver.session(database=self.database) as session:
            # 创建/更新实体节点（增量：MERGE + SET + 动态标签）
            for _, entity in entities_df.iterrows():
                # 处理坐标数据
                x = entity['x'] if not pd.isna(entity['x']) else 0.0
                y = entity['y'] if not pd.isna(entity['y']) else 0.0
                
                # 处理text_unit_ids数组
                text_unit_ids = entity['text_unit_ids'].tolist() if hasattr(entity['text_unit_ids'], 'tolist') else []
                
                # 获取实体类型，用于动态标签（清理特殊字符）
                entity_type = str(entity['type']).strip().replace(' ', '_').replace('-', '_')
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
                    human_readable_id: $human_readable_id,
                    title: $title,
                    type: $type,
                    description: $description,
                    text_unit_ids: $text_unit_ids,
                    frequency: $frequency,
                    degree: $degree,
                    x: $x,
                    y: $y
                }}
                """
                
                session.run(query, {
                    'id': entity['id'],
                    'human_readable_id': int(entity['human_readable_id']),
                    'title': entity['title'],
                    'type': entity['type'],
                    'description': entity['description'],
                    'text_unit_ids': text_unit_ids,
                    'frequency': int(entity['frequency']),
                    'degree': int(entity['degree']),
                    'x': float(x),
                    'y': float(y)
                })
        
        logger.info(f"成功创建 {len(entities_df)} 个实体节点（动态标签）")
    
    def create_relationships(self, relationships_df: pd.DataFrame):
        """创建关系边（完整字段保存）"""
        logger.info("开始创建关系边...")
        
        with self.driver.session(database=self.database) as session:
            for _, rel in relationships_df.iterrows():
                # 处理text_unit_ids数组
                text_unit_ids = rel['text_unit_ids'].tolist() if hasattr(rel['text_unit_ids'], 'tolist') else []
                
                query = """
                MATCH (source:Entity {title: $source_title})
                MATCH (target:Entity {title: $target_title})
                MERGE (source)-[r:RELATES_TO {id: $id}]->(target)
                SET r += {
                    human_readable_id: $human_readable_id,
                    source: $source,
                    target: $target,
                    description: $description,
                    weight: $weight,
                    combined_degree: $combined_degree,
                    text_unit_ids: $text_unit_ids
                }
                """
                
                session.run(query, {
                    'id': rel['id'],
                    'human_readable_id': int(rel['human_readable_id']),
                    'source_title': rel['source'],
                    'target_title': rel['target'],
                    'source': rel['source'],
                    'target': rel['target'],
                    'description': rel['description'],
                    'weight': float(rel['weight']),
                    'combined_degree': int(rel['combined_degree']),
                    'text_unit_ids': text_unit_ids
                })
        
        logger.info(f"成功创建 {len(relationships_df)} 个关系边（完整字段）")
    
    def create_communities(self, communities_df: pd.DataFrame):
        """创建社区节点和关系"""
        logger.info("开始创建社区...")
        
        with self.driver.session(database=self.database) as session:
            for _, community in communities_df.iterrows():
                # 处理数组字段
                entity_ids = community['entity_ids'].tolist() if hasattr(community['entity_ids'], 'tolist') else []
                relationship_ids = community['relationship_ids'].tolist() if hasattr(community['relationship_ids'], 'tolist') else []
                text_unit_ids = community['text_unit_ids'].tolist() if hasattr(community['text_unit_ids'], 'tolist') else []
                children = community['children'].tolist() if hasattr(community['children'], 'tolist') else []
                
                # 创建/更新社区节点
                query = """
                MERGE (c:Community {id: $id})
                SET c += {
                    human_readable_id: $human_readable_id,
                    community: $community,
                    level: $level,
                    parent: $parent,
                    children: $children,
                    title: $title,
                    entity_ids: $entity_ids,
                    relationship_ids: $relationship_ids,
                    text_unit_ids: $text_unit_ids,
                    period: $period,
                    size: $size
                }
                """
                
                session.run(query, {
                    'id': community['id'],
                    'human_readable_id': int(community['human_readable_id']),
                    'community': int(community['community']),
                    'level': int(community['level']),
                    'parent': int(community['parent']),
                    'children': children,
                    'title': community['title'],
                    'entity_ids': entity_ids,
                    'relationship_ids': relationship_ids,
                    'text_unit_ids': text_unit_ids,
                    'period': community['period'],
                    'size': int(community['size'])
                })
                
                # 创建/更新社区与实体的关系
                for entity_id in entity_ids:
                    rel_query = """
                    MATCH (c:Community {id: $community_id})
                    MATCH (e:Entity {id: $entity_id})
                    MERGE (c)-[:CONTAINS]->(e)
                    """
                    session.run(rel_query, {
                        'community_id': community['id'],
                        'entity_id': entity_id
                    })
        
        logger.info(f"成功创建 {len(communities_df)} 个社区")
    
    def create_indexes(self):
        """创建索引以提高查询性能"""
        logger.info("开始创建索引...")
        
        with self.driver.session(database=self.database) as session:
            # 先删除可能存在的旧索引，再创建约束
            try:
                session.run("DROP INDEX entity_id_index IF EXISTS")
                logger.info("已删除旧的entity_id_index索引")
            except Exception as e:
                logger.debug(f"删除entity_id_index索引时出现警告: {e}")
            
            try:
                session.run("DROP INDEX community_id_index IF EXISTS")
                logger.info("已删除旧的community_id_index索引")
            except Exception as e:
                logger.debug(f"删除community_id_index索引时出现警告: {e}")
            
            # 为实体创建索引与唯一约束
            session.run("CREATE INDEX entity_title_index IF NOT EXISTS FOR (e:Entity) ON (e.title)")
            session.run("CREATE INDEX entity_type_index IF NOT EXISTS FOR (e:Entity) ON (e.type)")
            session.run("CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE")
            
            # 为关系创建索引
            session.run("CREATE INDEX relationship_id_index IF NOT EXISTS FOR ()-[r:RELATES_TO]-() ON (r.id)")
            
            # 为社区创建索引与唯一约束
            session.run("CREATE INDEX community_title_index IF NOT EXISTS FOR (c:Community) ON (c.title)")
            session.run("CREATE CONSTRAINT community_id_unique IF NOT EXISTS FOR (c:Community) REQUIRE c.id IS UNIQUE")
        
        logger.info("索引创建完成")
    
    def import_all(self, clear_existing: bool = None):
        """导入所有数据"""
        try:
            # 使用配置文件中的设置
            if clear_existing is None:
                clear_existing = config.CLEAR_DATABASE_ON_IMPORT
                
            if clear_existing:
                self.clear_database()
            
            # 加载数据
            entities_df, relationships_df, communities_df = self.load_data()
            
            # 创建实体
            self.create_entities(entities_df)
            
            # 创建关系
            self.create_relationships(relationships_df)
            
            # 创建社区
            self.create_communities(communities_df)
            
            # 可选：删除当前批次中不存在的数据
            if config.REMOVE_MISSING and not clear_existing:
                self.remove_missing(
                    entity_ids=set(entities_df['id'].astype(str).tolist()),
                    relationship_ids=set(relationships_df['id'].astype(str).tolist()),
                    community_ids=set(communities_df['id'].astype(str).tolist())
                )
            
            # 创建索引
            if config.CREATE_INDEXES:
                self.create_indexes()
            
            logger.info("数据导入完成！")
            
            # 打印统计信息
            self.print_statistics()
            
        except Exception as e:
            logger.error(f"导入过程中出现错误: {e}")
            raise

    def remove_missing(self, entity_ids: set, relationship_ids: set, community_ids: set):
        """删除库中不在本批ID集合内的数据（硬删除，受配置开关控制）"""
        logger.info("开始删除缺失的数据（不在当前批次ID集合内）...")
        with self.driver.session(database=self.database) as session:
            session.run("""
            MATCH (e:Entity)
            WHERE NOT e.id IN $ids
            DETACH DELETE e
            """, ids=list(entity_ids))
            session.run("""
            MATCH ()-[r:RELATES_TO]-()
            WHERE NOT r.id IN $ids
            DELETE r
            """, ids=list(relationship_ids))
            session.run("""
            MATCH (c:Community)
            WHERE NOT c.id IN $ids
            DETACH DELETE c
            """, ids=list(community_ids))
        logger.info("缺失数据删除完成")
    
    def print_statistics(self):
        """打印数据库统计信息（含动态标签统计）"""
        with self.driver.session(database=self.database) as session:
            # 统计实体数量
            entity_count = session.run("MATCH (e:Entity) RETURN count(e) as count").single()["count"]
            
            # 统计关系数量
            rel_count = session.run("MATCH ()-[r:RELATES_TO]->() RETURN count(r) as count").single()["count"]
            
            # 统计社区数量
            community_count = session.run("MATCH (c:Community) RETURN count(c) as count").single()["count"]
            
            # 统计实体类型（基于type属性）
            entity_types = session.run("MATCH (e:Entity) RETURN e.type as type, count(e) as count ORDER BY count DESC").data()
            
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
            logger.info(f"社区总数: {community_count}")
            logger.info("\n实体类型分布（type属性）:")
            for item in entity_types:
                logger.info(f"  {item['type']}: {item['count']}")
            logger.info("\n实体标签分布（Neo4j标签）:")
            for item in entity_labels:
                logger.info(f"  {item['label']}: {item['count']}")

def confirm_full_rebuild():
    """确认全量重建操作"""
    print("\n" + "="*60)
    print("⚠️  全量重建模式警告")
    print("="*60)
    print("当前配置为全量重建模式，将执行以下操作：")
    print("1. 清空数据库中的所有数据")
    print("2. 重新导入所有实体、关系和社区")
    print("3. 重建索引和约束")
    print("\n⚠️  此操作将永久删除现有数据！")
    print("="*60)
    
    while True:
        choice = input("\n是否确认继续？(yes/no): ").strip().lower()
        if choice in ['yes', 'y']:
            return True
        elif choice in ['no', 'n']:
            return False
        else:
            print("请输入 'yes' 或 'no'")

def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='知识图谱数据导入Neo4j数据库')
    parser.add_argument('--force', '-f', action='store_true', 
                       help='强制全量重建，跳过确认提示')
    parser.add_argument('--incremental', '-i', action='store_true',
                       help='强制增量更新模式，覆盖配置文件设置')
    parser.add_argument('--no-clear', action='store_true',
                       help='不清空数据库，强制增量更新')
    
    args = parser.parse_args()
    
    # 验证配置
    if not config.validate_config():
        print("❌ 配置验证失败，请检查配置文件")
        return
    
    # 打印当前配置
    config.print_config()
    
    # 处理命令行参数覆盖
    clear_existing = config.CLEAR_DATABASE_ON_IMPORT
    if args.incremental or args.no_clear:
        clear_existing = False
        print("🔄 命令行参数：强制增量更新模式")
    
    # 检查是否为全量重建模式
    if clear_existing and not args.force:
        if not confirm_full_rebuild():
            print("❌ 用户取消操作")
            return
    
    # 创建导入器实例
    importer = KnowledgeGraphImporter()
    
    try:
        # 执行导入
        importer.import_all(clear_existing=clear_existing)
        print("\n✅ 数据导入成功！")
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
