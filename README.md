# 知识图谱Neo4j可视化系统

一个基于Neo4j和Streamlit的知识图谱可视化系统，支持从parquet和json文件导入数据并提供交互式可视化界面。

## 🚀 功能特性

- **数据导入**: 支持从parquet与json文件导入到Neo4j
- **动态标签**: 根据实体类型自动创建Neo4j标签（如`:技术`、`:Person`等），提升查询性能
- **完整字段保存**: 无损读取并保存parquet文件的所有字段信息
- **交互式可视化**: 基于Plotly的网络图、统计图表等
- **多维度分析**: 实体类型分布、度分布、社区分析等
- **自定义查询**: 支持Cypher查询语言
- **Web界面**: 基于Streamlit的响应式Web应用
- **Docker支持**: 提供完整的容器化部署方案

## 📊 数据结构

系统支持以下数据格式：

### 实体数据 (entities.parquet)
- `id`: 实体唯一标识
- `human_readable_id`: 人类可读ID
- `title`: 实体名称
- `type`: 实体类型 (技术, PERSON, GEO, ORG, EVENT等)
- `description`: 实体描述
- `text_unit_ids`: 文本单元ID列表
- `frequency`: 出现频率
- `degree`: 度数
- `x`, `y`: 坐标信息

**导入后的Neo4j节点结构**：
- 节点标签：`:Entity` + `:${type}` (动态标签，如 `:Entity:技术`)
- 所有字段作为节点属性完整保存

### 关系数据 (relationships.parquet)
- `id`: 关系唯一标识
- `human_readable_id`: 人类可读ID
- `source`: 源实体标题
- `target`: 目标实体标题
- `description`: 关系描述
- `weight`: 关系权重
- `combined_degree`: 组合度数
- `text_unit_ids`: 文本单元ID列表

**导入后的Neo4j关系结构**：
- 关系类型：`:RELATES_TO`
- 所有字段作为关系属性完整保存

### 社区数据 (communities.parquet)
- `id`: 社区唯一标识
- `human_readable_id`: 人类可读ID
- `community`: 社区编号
- `level`: 社区层级
- `parent`: 父社区编号
- `children`: 子社区编号列表
- `title`: 社区名称
- `entity_ids`: 包含的实体ID列表
- `relationship_ids`: 包含的关系ID列表
- `text_unit_ids`: 文本单元ID列表
- `period`: 时间段
- `size`: 社区大小

**导入后的Neo4j节点结构**：
- 节点标签：`:Community`
- 关系：`(Community)-[:CONTAINS]->(Entity)`

### JSON图谱数据 (graph.json)
- 结构: 数组，每个元素表示一条关系，包含以下字段：
  - `start_node`: 起始节点对象 `{ label: string, properties: { name: string, "chunk id"?: string, schema_type?: string, ... } }`
  - `relation`: 关系类型字符串，如 `has_attribute`, `participates_in` 等
  - `end_node`: 结束节点对象，结构同 `start_node`
- 示例：
```json
[
  {
    "start_node": {"label": "entity", "properties": {"name": "FC Barcelona", "chunk id": "0Tt5Y7Tm", "schema_type": "organization"}},
    "relation": "has_attribute",
    "end_node":   {"label": "attribute", "properties": {"name": "status: active", "chunk id": "0Tt5Y7Tm"}}
  }
]
```

## 🛠️ 安装和配置

### 方法1: 本地安装

1. **克隆项目**
```bash
git clone <repository-url>
cd KGToNeo4j
```

2. **创建虚拟环境**
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **安装Neo4j**
   - 下载Neo4j Desktop或Community Edition
   - 创建新数据库
   - 启动服务 (默认端口: 7474, 7687)

5. **配置系统**
   ```bash
   # 查看当前配置
   python config_manager.py show
   
   # 验证配置
   python config_manager.py validate
   
   # 创建环境变量配置文件
   python config_manager.py create
   ```
   
   然后修改 `.env` 文件中的配置参数：
   ```bash
   # Neo4j数据库配置
   NEO4J_URI=bolt://localhost:7687
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=your_password
   
   # 数据文件路径
   DATA_PATH=D:\Documents\AProject113\Context_engineering\KnowledgeGraph\GraphRAG\ragtest\output
   ```

### 方法2: Docker部署

1. **使用Docker Compose**
```bash
# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

2. **单独构建可视化应用**
```bash
# 构建镜像
docker build -t kg-visualizer .

# 运行容器
docker run -p 8501:8501 kg-visualizer
```

## 📖 使用说明

### 1. 数据导入（Parquet 与 JSON）

```bash
# 使用主入口（推荐，Parquet）
python main.py import

# 检查配置
python main.py check

# 强制全量重建，跳过确认提示
python main.py import --force

# 强制增量更新模式
python main.py import --incremental

# 不清空数据库，强制增量更新
python main.py import --no-clear

# 或者直接使用模块（Parquet）
python -m kg.importer

# 使用主入口（JSON）
python main.py import-json your_graph.json

# JSON 强制全量重建（跳过确认）
python main.py import-json your_graph.json --force

# JSON 指定数据库（覆盖配置中的 NEO4J_DATABASE）
python main.py import-json your_graph.json --database first-test-db
```

**导入模式说明**：
- **全量重建模式**（默认）：清空数据库后重新导入所有数据
- **增量更新模式**：有则更新，无则新增，保留现有数据
- **确认机制**：全量重建时会要求用户确认，避免意外删除数据。确认输入支持 `yes` 或 `y`（大小写均可）。也可使用 `--force` 跳过确认。

**命令行参数（Parquet导入）**：
- `--force, -f`：强制全量重建，跳过确认提示
- `--incremental, -i`：强制增量更新模式
- `--no-clear`：不清空数据库，强制增量更新

**命令行参数（JSON导入）**：
- `--force, -f`：强制全量重建，跳过确认提示
- `--no-clear`：不清空数据库
- `--uri`：覆盖 Neo4j 连接 URI
- `--user`：覆盖 Neo4j 用户名
- `--password`：覆盖 Neo4j 密码
- `--database`：覆盖 Neo4j 数据库名

导入过程包括：
- 验证配置参数
- 用户确认（全量重建模式）
- 清空现有数据（全量重建模式）
- 创建/更新实体节点（**自动添加动态标签**）
- 创建/更新关系边（**完整字段保存**）
- 创建/更新社区节点
- 建立索引和约束

### 2. 启动可视化界面

```bash
# 使用主入口（推荐）
python main.py web

# 或使用专门的Web启动脚本
python scripts/start_web.py

# 或直接使用Streamlit
streamlit run web/app.py
```

访问 http://localhost:8501 查看可视化界面。

### 3. 使用可视化功能

#### 网络图可视化
- 拖拽节点重新布局
- 悬停查看实体详情
- 缩放和平移操作

#### 统计分析
- 实体类型分布饼图
- 度分布直方图
- 社区大小分析

#### 自定义查询
- 支持Cypher查询语言
- 实时查询结果展示
- 查询历史记录

**常用查询示例**：

基础查询：
```cypher
# 查看所有节点
MATCH (n) RETURN n LIMIT 25

# 查看实体节点
MATCH (e:Entity) RETURN e LIMIT 10

# 查看关系
MATCH (a)-[r:RELATES_TO]->(b) RETURN a, r, b LIMIT 10
```

**利用动态标签的高效查询**：
```cypher
# 查询特定类型的实体（使用动态标签，性能更优）
MATCH (e:技术) RETURN e LIMIT 10

# 查询两个特定类型实体之间的关系
MATCH (p:Person)-[r:RELATES_TO]->(o:Organization) 
RETURN p, r, o LIMIT 20

# 查看所有标签分布
CALL db.labels()

# 统计各类型实体数量（基于动态标签）
MATCH (e:Entity)
UNWIND labels(e) AS label
WITH label
WHERE label <> 'Entity'
RETURN label, count(*) as count
ORDER BY count DESC
```

## 🔧 配置选项

### 配置文件管理
系统使用 `config.py` 集中管理所有配置参数，支持以下配置方式：

1. **环境变量** (推荐)
   ```bash
   export NEO4J_URI=bolt://localhost:7687
   export NEO4J_USER=neo4j
   export NEO4J_PASSWORD=your_password
   export DATA_PATH=/path/to/your/data
   ```

说明：
- JSON 导入会基于 `DATA_PATH` 进行智能路径搜索。当传入相对路径时，系统会依次在以下位置查找：
  - `${DATA_PATH}/<文件>`
  - `${DATA_PATH}/graphs/<文件>`
  - `${DATA_PATH}/json/<文件>`
  - `${DATA_PATH}/data/<文件>`
  若需跳过 Parquet 文件的存在性校验（仅 JSON 导入相关），系统已自动处理。

2. **.env文件**
   ```bash
   # 创建配置文件
   python config_manager.py create
   
   # 编辑 .env 文件
   nano .env
   ```

3. **直接修改config.py**
   ```python
   # 修改默认值
   NEO4J_URI = "bolt://localhost:7687"
   NEO4J_USER = "neo4j"
   NEO4J_PASSWORD = "password"
   DATA_PATH = "/path/to/your/data"
   ```

### 配置管理命令
```bash
# 查看当前配置
python config_manager.py show

# 验证配置
python config_manager.py validate

# 创建环境变量文件
python config_manager.py create

# 查看帮助
python config_manager.py help
```

## 📁 项目结构

```
KGToNeo4j/
├── kg/                          # 核心知识图谱包
│   ├── __init__.py
│   ├── importer.py              # 数据导入模块
│   ├── json_importer.py         # JSON 数据导入模块
│   ├── visualizer.py            # 可视化模块
│   └── models.py                # 数据模型定义
├── utils/                       # 工具包
│   ├── __init__.py
│   ├── config.py                # 配置管理
│   ├── config_manager.py        # 配置管理工具
│   └── check_config.py          # 配置检查
├── web/                         # Web应用包
│   ├── __init__.py
│   └── app.py                   # Streamlit应用
├── scripts/                     # 脚本目录
│   ├── __init__.py
│   └── start.py                 # 启动脚本
├── data/                        # 数据目录
│   └── .gitkeep
├── tests/                       # 测试目录
│   └── __init__.py
├── docs/                        # 文档目录
│   └── README.md
├── docker/                      # Docker相关文件
│   ├── Dockerfile
│   └── docker-compose.yml
├── main.py                      # 主入口文件
├── requirements.txt             # Python依赖
├── env.example                 # 环境变量配置示例
├── start.bat                   # Windows快速启动脚本
└── README.md                   # 使用说明
```

## 🐛 故障排除

### 常见问题

1. **Neo4j连接失败**
   - 检查Neo4j服务是否运行
   - 验证连接参数是否正确
   - 确认防火墙设置

2. **数据导入失败**
   - 检查parquet文件路径
   - 验证数据格式是否正确
   - 查看错误日志

3. **可视化显示异常**
   - 确认数据已成功导入
   - 检查浏览器兼容性
   - 查看控制台错误信息

### 日志查看

```bash
# 查看Neo4j日志
docker-compose logs neo4j

# 查看应用日志
docker-compose logs visualization
```

## 🤝 贡献指南

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 📄 许可证

MIT License

## 📞 支持

如有问题，请提交Issue或联系维护者。

---

**注意**: 请确保在运行前已正确配置Neo4j数据库连接信息，并确保数据文件路径正确。
