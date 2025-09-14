#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Neo4j知识图谱可视化工具
提供多种可视化方式和交互功能
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from neo4j import GraphDatabase
import networkx as nx
import matplotlib.pyplot as plt
import numpy as np
from typing import Dict, List, Any, Tuple
import json
from utils.config import config
from .models import Entity, Relationship, Community

# 设置页面配置
st.set_page_config(
    page_title="知识图谱可视化",
    page_icon="🕸️",
    layout="wide",
    initial_sidebar_state="expanded"
)

class KnowledgeGraphVisualizer:
    """知识图谱可视化器"""
    
    def __init__(self, uri: str = None, user: str = None, password: str = None):
        """初始化Neo4j连接"""
        # 使用配置文件中的默认值
        self.uri = uri or config.NEO4J_URI
        self.user = user or config.NEO4J_USER
        self.password = password or config.NEO4J_PASSWORD
        
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        self.database = config.NEO4J_DATABASE
    
    def close(self):
        """关闭数据库连接"""
        if self.driver:
            self.driver.close()
    
    def get_entities(self, entity_type: str = None, limit: int = None) -> pd.DataFrame:
        """获取实体数据"""
        # 使用配置文件中的默认值
        if limit is None:
            limit = config.MAX_ENTITIES
            
        with self.driver.session(database=self.database) as session:
            if entity_type:
                query = "MATCH (e:Entity) WHERE e.type = $type RETURN e LIMIT $limit"
                result = session.run(query, type=entity_type, limit=limit)
            else:
                query = "MATCH (e:Entity) RETURN e LIMIT $limit"
                result = session.run(query, limit=limit)
            
            entities = []
            for record in result:
                entity = record["e"]
                entities.append({
                    "id": entity["id"],
                    "title": entity["title"],
                    "type": entity["type"],
                    "description": entity["description"],
                    "frequency": entity["frequency"],
                    "degree": entity["degree"],
                    "x": entity["x"],
                    "y": entity["y"]
                })
            
            return pd.DataFrame(entities)
    
    def get_relationships(self, limit: int = None) -> pd.DataFrame:
        """获取关系数据"""
        # 使用配置文件中的默认值
        if limit is None:
            limit = config.MAX_RELATIONSHIPS
            
        with self.driver.session(database=self.database) as session:
            query = """
            MATCH (a:Entity)-[r:RELATES_TO]->(b:Entity)
            RETURN a.title as source, b.title as target, r.description as description, 
                   r.weight as weight, r.combined_degree as combined_degree
            LIMIT $limit
            """
            result = session.run(query, limit=limit)
            
            relationships = []
            for record in result:
                relationships.append({
                    "source": record["source"],
                    "target": record["target"],
                    "description": record["description"],
                    "weight": record["weight"],
                    "combined_degree": record["combined_degree"]
                })
            
            return pd.DataFrame(relationships)
    
    def get_communities(self) -> pd.DataFrame:
        """获取社区数据"""
        with self.driver.session(database=self.database) as session:
            query = "MATCH (c:Community) RETURN c"
            result = session.run(query)
            
            communities = []
            for record in result:
                community = record["c"]
                communities.append({
                    "id": community["id"],
                    "title": community["title"],
                    "size": community["size"],
                    "level": community["level"],
                    "entity_ids": community["entity_ids"]
                })
            
            return pd.DataFrame(communities)
    
    def create_network_graph(self, entities_df: pd.DataFrame, relationships_df: pd.DataFrame) -> go.Figure:
        """创建网络图"""
        # 创建节点
        node_trace = go.Scatter(
            x=entities_df['x'].fillna(0),
            y=entities_df['y'].fillna(0),
            mode='markers+text',
            text=entities_df['title'],
            textposition="middle center",
            textfont=dict(size=10),
            marker=dict(
                size=entities_df['degree'] * config.NODE_SIZE_MULTIPLIER + 10,
                color=entities_df['type'].astype('category').cat.codes,
                colorscale=config.COLOR_SCHEME,
                showscale=True,
                colorbar=dict(title="实体类型"),
                line=dict(width=2, color='white')
            ),
            customdata=entities_df[['type', 'description', 'frequency']],
            hovertemplate='<b>%{text}</b><br>' +
                         '类型: %{customdata[0]}<br>' +
                         '描述: %{customdata[1]}<br>' +
                         '频率: %{customdata[2]}<br>' +
                         '<extra></extra>',
            name='实体'
        )
        
        # 创建边
        edge_x = []
        edge_y = []
        for _, rel in relationships_df.iterrows():
            source_entity = entities_df[entities_df['title'] == rel['source']]
            target_entity = entities_df[entities_df['title'] == rel['target']]
            
            if not source_entity.empty and not target_entity.empty:
                x0, y0 = source_entity.iloc[0]['x'], source_entity.iloc[0]['y']
                x1, y1 = target_entity.iloc[0]['x'], target_entity.iloc[0]['y']
                
                edge_x.extend([x0, x1, None])
                edge_y.extend([y0, y1, None])
        
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=config.EDGE_WIDTH_MULTIPLIER, color='gray'),
            hoverinfo='none',
            mode='lines',
            name='关系'
        )
        
        # 创建图形
        fig = go.Figure(data=[edge_trace, node_trace])
        fig.update_layout(
            title='知识图谱网络可视化',
            titlefont_size=16,
            showlegend=True,
            hovermode='closest',
            margin=dict(b=20,l=5,r=5,t=40),
            annotations=[ dict(
                text="拖拽节点可以重新布局",
                showarrow=False,
                xref="paper", yref="paper",
                x=0.005, y=-0.002,
                xanchor="left", yanchor="bottom",
                font=dict(color="gray", size=12)
            )],
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor='white'
        )
        
        return fig
    
    def create_entity_type_chart(self, entities_df: pd.DataFrame) -> go.Figure:
        """创建实体类型分布图"""
        type_counts = entities_df['type'].value_counts()
        
        fig = px.pie(
            values=type_counts.values,
            names=type_counts.index,
            title="实体类型分布",
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        
        fig.update_traces(textposition='inside', textinfo='percent+label')
        return fig
    
    def create_degree_distribution(self, entities_df: pd.DataFrame) -> go.Figure:
        """创建度分布图"""
        fig = px.histogram(
            entities_df,
            x='degree',
            title="实体度分布",
            nbins=20,
            labels={'degree': '度数', 'count': '数量'}
        )
        
        fig.update_layout(
            xaxis_title="度数",
            yaxis_title="实体数量",
            showlegend=False
        )
        
        return fig
    
    def create_community_analysis(self, communities_df: pd.DataFrame) -> go.Figure:
        """创建社区分析图"""
        fig = px.bar(
            communities_df,
            x='title',
            y='size',
            title="社区大小分布",
            labels={'title': '社区', 'size': '实体数量'}
        )
        
        fig.update_layout(
            xaxis_title="社区",
            yaxis_title="实体数量",
            showlegend=False
        )
        
        return fig

def main():
    """主函数"""
    st.title("🕸️ 知识图谱可视化系统")
    st.markdown("---")
    
    # 侧边栏配置
    st.sidebar.header("配置选项")
    
    # Neo4j连接配置
    st.sidebar.subheader("Neo4j连接配置")
    neo4j_uri = st.sidebar.text_input("Neo4j URI", value=config.NEO4J_URI)
    neo4j_user = st.sidebar.text_input("用户名", value=config.NEO4J_USER)
    neo4j_password = st.sidebar.text_input("密码", value=config.NEO4J_PASSWORD, type="password")
    
    # 可视化选项
    st.sidebar.subheader("可视化选项")
    entity_type_filter = st.sidebar.selectbox(
        "实体类型过滤",
        options=["全部", "PERSON", "GEO", "ORG", "EVENT"],
        index=0 if config.DEFAULT_ENTITY_TYPE_FILTER == "全部" else 1
    )
    
    max_entities = st.sidebar.slider("最大实体数量", 10, 200, config.MAX_ENTITIES)
    
    # 创建可视化器
    try:
        visualizer = KnowledgeGraphVisualizer(neo4j_uri, neo4j_user, neo4j_password)
        
        # 获取数据
        with st.spinner("正在加载数据..."):
            entity_type = None if entity_type_filter == "全部" else entity_type_filter
            entities_df = visualizer.get_entities(entity_type, max_entities)
            relationships_df = visualizer.get_relationships(max_entities * 2)
            communities_df = visualizer.get_communities()
        
        if entities_df.empty:
            st.error("未找到实体数据，请检查Neo4j连接和数据导入")
            return
        
        # 显示统计信息
        st.subheader("📊 数据统计")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("实体总数", len(entities_df))
        with col2:
            st.metric("关系总数", len(relationships_df))
        with col3:
            st.metric("社区总数", len(communities_df))
        with col4:
            st.metric("实体类型", entities_df['type'].nunique())
        
        # 可视化选项
        st.subheader("🎨 可视化选项")
        viz_option = st.selectbox(
            "选择可视化类型",
            ["网络图", "实体类型分布", "度分布", "社区分析", "关系分析"]
        )
        
        if viz_option == "网络图":
            st.subheader("🕸️ 知识图谱网络")
            fig = visualizer.create_network_graph(entities_df, relationships_df)
            st.plotly_chart(fig, use_container_width=True)
            
            # 显示实体列表
            st.subheader("📋 实体列表")
            st.dataframe(entities_df[['title', 'type', 'description', 'degree']], use_container_width=True)
        
        elif viz_option == "实体类型分布":
            st.subheader("📊 实体类型分布")
            fig = visualizer.create_entity_type_chart(entities_df)
            st.plotly_chart(fig, use_container_width=True)
        
        elif viz_option == "度分布":
            st.subheader("📈 实体度分布")
            fig = visualizer.create_degree_distribution(entities_df)
            st.plotly_chart(fig, use_container_width=True)
        
        elif viz_option == "社区分析":
            st.subheader("🏘️ 社区分析")
            fig = visualizer.create_community_analysis(communities_df)
            st.plotly_chart(fig, use_container_width=True)
            
            # 显示社区详情
            st.subheader("社区详情")
            st.dataframe(communities_df, use_container_width=True)
        
        elif viz_option == "关系分析":
            st.subheader("🔗 关系分析")
            
            # 关系权重分布
            if not relationships_df.empty:
                fig = px.histogram(
                    relationships_df,
                    x='weight',
                    title="关系权重分布",
                    nbins=20
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # 关系列表
            st.subheader("关系列表")
            st.dataframe(relationships_df, use_container_width=True)
        
        # 查询功能
        st.subheader("🔍 自定义查询")
        cypher_query = st.text_area(
            "输入Cypher查询语句",
            value="MATCH (n) RETURN n LIMIT 10",
            height=100
        )
        
        if st.button("执行查询"):
            try:
                with visualizer.driver.session() as session:
                    result = session.run(cypher_query)
                    data = [record.data() for record in result]
                    
                    if data:
                        st.subheader("查询结果")
                        st.json(data)
                    else:
                        st.info("查询无结果")
            except Exception as e:
                st.error(f"查询执行失败: {e}")
        
        visualizer.close()
        
    except Exception as e:
        st.error(f"连接Neo4j失败: {e}")
        st.info("请确保Neo4j服务正在运行，并且连接信息正确")

if __name__ == "__main__":
    main()
