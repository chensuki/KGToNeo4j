#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱数据模型定义
定义实体、关系和社区的数据结构
"""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any
import pandas as pd


@dataclass
class Entity:
    """实体数据模型"""
    id: str
    human_readable_id: int
    title: str
    type: str
    description: str
    text_unit_ids: List[str]
    frequency: int
    degree: int
    x: float
    y: float
    
    @classmethod
    def from_dataframe_row(cls, row: pd.Series) -> 'Entity':
        """从DataFrame行创建Entity对象"""
        # 处理坐标数据
        x = row['x'] if not pd.isna(row['x']) else 0.0
        y = row['y'] if not pd.isna(row['y']) else 0.0
        
        # 处理text_unit_ids数组
        text_unit_ids = row['text_unit_ids'].tolist() if hasattr(row['text_unit_ids'], 'tolist') else []
        
        return cls(
            id=row['id'],
            human_readable_id=int(row['human_readable_id']),
            title=row['title'],
            type=row['type'],
            description=row['description'],
            text_unit_ids=text_unit_ids,
            frequency=int(row['frequency']),
            degree=int(row['degree']),
            x=float(x),
            y=float(y)
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'human_readable_id': self.human_readable_id,
            'title': self.title,
            'type': self.type,
            'description': self.description,
            'text_unit_ids': self.text_unit_ids,
            'frequency': self.frequency,
            'degree': self.degree,
            'x': self.x,
            'y': self.y
        }


@dataclass
class Relationship:
    """关系数据模型"""
    id: str
    human_readable_id: int
    source: str
    target: str
    description: str
    weight: float
    combined_degree: int
    text_unit_ids: List[str]
    
    @classmethod
    def from_dataframe_row(cls, row: pd.Series) -> 'Relationship':
        """从DataFrame行创建Relationship对象"""
        # 处理text_unit_ids数组
        text_unit_ids = row['text_unit_ids'].tolist() if hasattr(row['text_unit_ids'], 'tolist') else []
        
        return cls(
            id=row['id'],
            human_readable_id=int(row['human_readable_id']),
            source=row['source'],
            target=row['target'],
            description=row['description'],
            weight=float(row['weight']),
            combined_degree=int(row['combined_degree']),
            text_unit_ids=text_unit_ids
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'human_readable_id': self.human_readable_id,
            'source': self.source,
            'target': self.target,
            'description': self.description,
            'weight': self.weight,
            'combined_degree': self.combined_degree,
            'text_unit_ids': self.text_unit_ids
        }


@dataclass
class Community:
    """社区数据模型"""
    id: str
    human_readable_id: int
    community: int
    level: int
    parent: int
    children: List[int]
    title: str
    entity_ids: List[str]
    relationship_ids: List[str]
    text_unit_ids: List[str]
    period: str
    size: int
    
    @classmethod
    def from_dataframe_row(cls, row: pd.Series) -> 'Community':
        """从DataFrame行创建Community对象"""
        # 处理数组字段
        entity_ids = row['entity_ids'].tolist() if hasattr(row['entity_ids'], 'tolist') else []
        relationship_ids = row['relationship_ids'].tolist() if hasattr(row['relationship_ids'], 'tolist') else []
        text_unit_ids = row['text_unit_ids'].tolist() if hasattr(row['text_unit_ids'], 'tolist') else []
        children = row['children'].tolist() if hasattr(row['children'], 'tolist') else []
        
        return cls(
            id=row['id'],
            human_readable_id=int(row['human_readable_id']),
            community=int(row['community']),
            level=int(row['level']),
            parent=int(row['parent']),
            children=children,
            title=row['title'],
            entity_ids=entity_ids,
            relationship_ids=relationship_ids,
            text_unit_ids=text_unit_ids,
            period=row['period'],
            size=int(row['size'])
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'human_readable_id': self.human_readable_id,
            'community': self.community,
            'level': self.level,
            'parent': self.parent,
            'children': self.children,
            'title': self.title,
            'entity_ids': self.entity_ids,
            'relationship_ids': self.relationship_ids,
            'text_unit_ids': self.text_unit_ids,
            'period': self.period,
            'size': self.size
        }


@dataclass
class KnowledgeGraph:
    """知识图谱数据容器"""
    entities: List[Entity]
    relationships: List[Relationship]
    communities: List[Community]
    
    @classmethod
    def from_dataframes(cls, entities_df: pd.DataFrame, 
                       relationships_df: pd.DataFrame, 
                       communities_df: pd.DataFrame) -> 'KnowledgeGraph':
        """从DataFrame创建KnowledgeGraph对象"""
        entities = [Entity.from_dataframe_row(row) for _, row in entities_df.iterrows()]
        relationships = [Relationship.from_dataframe_row(row) for _, row in relationships_df.iterrows()]
        communities = [Community.from_dataframe_row(row) for _, row in communities_df.iterrows()]
        
        return cls(
            entities=entities,
            relationships=relationships,
            communities=communities
        )
    
    def get_entity_by_id(self, entity_id: str) -> Optional[Entity]:
        """根据ID获取实体"""
        for entity in self.entities:
            if entity.id == entity_id:
                return entity
        return None
    
    def get_entities_by_type(self, entity_type: str) -> List[Entity]:
        """根据类型获取实体列表"""
        return [entity for entity in self.entities if entity.type == entity_type]
    
    def get_relationships_by_entity(self, entity_title: str) -> List[Relationship]:
        """获取与指定实体相关的所有关系"""
        return [rel for rel in self.relationships 
                if rel.source == entity_title or rel.target == entity_title]
    
    def get_community_by_id(self, community_id: str) -> Optional[Community]:
        """根据ID获取社区"""
        for community in self.communities:
            if community.id == community_id:
                return community
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'entities': [entity.to_dict() for entity in self.entities],
            'relationships': [rel.to_dict() for rel in self.relationships],
            'communities': [comm.to_dict() for comm in self.communities]
        }
