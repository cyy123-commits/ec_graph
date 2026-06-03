[README.md](https://github.com/user-attachments/files/28538726/README.md)
# EC Graph — 电商知识图谱智能问答系统

基于 Neo4j 图数据库与大语言模型的电商知识图谱系统，支持从 MySQL 数据库自动构建商品知识图谱，并通过 NER 实体识别 + Cypher 查询生成 + 混合检索实现自然语言智能问答。

## 项目架构

```
ec_graph/
├── main.py                     # 项目入口
├── src/
│   ├── configuration/
│   │   └── config.py           # 全局配置（路径、超参、数据库连接）
│   ├── ner/                    # NER 命名实体识别模块
│   │   ├── precessed.py        # 数据预处理（BIO 标注 + 分词编码）
│   │   ├── train.py            # 模型训练（BERT + HuggingFace Trainer）
│   │   ├── eval.py             # 模型评估
│   │   └── predict.py          # 实体抽取推理
│   ├── datasync/               # 数据同步模块（MySQL → Neo4j）
│   │   ├── utils.py            # MySQL 读取器 + Neo4j 写入器
│   │   ├── table_sync.py       # 结构化数据同步（分类/品牌/SPU/SKU/属性）
│   │   └── text_sync.py        # 文本数据同步（NER 提取标签写入图库）
│   └── web/                    # Web 问答服务
│       ├── app.py              # FastAPI 应用入口
│       ├── service.py          # 核心问答服务（Cypher 生成 + 实体对齐 + 答案生成）
│       ├── schemas.py          # API 数据模型
│       ├── utils.py            # Neo4j 索引管理工具
│       └── static/
│           └── index.html      # 前端聊天界面
├── checkpoints/ner/best.pt/    # 训练好的 NER 模型
├── data/
│   ├── ner/raw/data.json       # NER 训练原始数据
│   └── ner/processed/          # 预处理后的数据集
└── .env.example                # 环境变量模板
```

## 核心功能

### 1. NER 命名实体识别

- 基于 **BERT-base-Chinese** 的 Token Classification 模型
- 采用 **BIO 标注** 方案，从商品标题/描述中抽取实体标签
- 使用 HuggingFace Trainer 进行训练，支持混合精度（FP16）、早停、自动保存最佳模型
- 评估指标：Seqeval（F1 / Precision / Recall）

### 2. 知识图谱构建（MySQL → Neo4j）

自动将电商业务数据库中的表结构同步为图数据库节点与关系：

| MySQL 表 | Neo4j 节点/关系 | 说明 |
|----------|----------------|------|
| base_category1/2/3 | Category1/2/3 | 三级分类 |
| base_trademark | Trademark | 品牌 |
| spu_info | SPU | 标准产品单元 |
| sku_info | SKU | 库存量单位 |
| base_attr_info/value | BaseAttrName/Value | 平台属性 |
| spu_sale_attr/value | SaleName/Value | 销售属性 |
| spu_info.description | Tag（NER 提取） | 商品标签 |

节点之间通过 `Belong`、`Have` 等关系连接，形成完整的商品知识图谱。

### 3. 智能问答（LangChain + DeepSeek + Neo4j）

问答流程采用四步流水线：

1. **Cypher 生成**：LLM 根据用户问题 + 图 Schema 生成参数化 Cypher 查询
2. **实体对齐**：通过 BGE 向量模型 + 混合检索（Hybrid Search）将模糊实体名对齐到图库中的精确节点
3. **图查询执行**：将对齐后的参数填入 Cypher 并在 Neo4j 中执行
4. **答案生成**：LLM 根据查询结果生成自然语言回答

### 4. 向量索引 & 混合检索

- 嵌入模型：**BAAI/bge-large-zh-v1.5**
- 为关键节点（Trademark / SPU / SKU / Category / Tag）创建全文索引 + 向量索引
- 支持 Hybrid Search 提升实体对齐准确率

## 快速开始

### 环境要求

- Python 3.10+
- MySQL（电商业务数据库）
- Neo4j 5.x+（需安装 APOC 和向量插件）
- CUDA（可选，用于 NER 训练加速）

### 安装依赖

```bash
pip install -r requirements.txt
```

（主要依赖：`transformers` `datasets` `torch` `pymysql` `neo4j` `fastapi` `uvicorn` `langchain` `langchain-deepseek` `langchain-huggingface` `langchain-neo4j` `neo4j-graphrag` `evaluate` `seqeval`）

### 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的配置：

```env
DEEPSEEK_API_KEY=your-deepseek-api-key-here
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your-mysql-password
MYSQL_DATABASE=gmall
NEO4J_URI=neo4j://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-neo4j-password
```

### 使用步骤

#### 1. 数据预处理 & NER 训练

```bash
# 数据预处理（BIO 标注 + 数据集划分）
python -m src.ner.precessed

# 训练 NER 模型
python -m src.ner.train

# 模型评估
python -m src.ner.eval
```

#### 2. 构建知识图谱

```bash
# 同步结构化数据（分类/品牌/SPU/SKU/属性/关系）
python -m src.datasync.table_sync

# 同步文本标签（NER 提取 + 写入 Tag 节点）
python -m src.datasync.text_sync

# 创建向量索引 & 全文索引
python -m src.web.utils
```

#### 3. 启动问答服务

```bash
python -m src.web.app
```

访问 `http://localhost:8003`，在聊天界面中输入电商相关问题即可。

## API 接口

### POST /api/chat

**请求：**
```json
{
  "message": "Apple 都有哪些产品？"
}
```

**响应：**
```json
{
  "message": "Apple（苹果）品牌在平台上有 iPhone 15 Pro Max、MacBook Pro 14寸、iPad Air 等多款产品..."
}
```

## 技术选型

| 技术 | 用途 |
|------|------|
| BERT-base-Chinese | NER 实体识别基础模型 |
| HuggingFace Transformers | 模型训练 / 推理 |
| Neo4j | 图数据库存储与查询 |
| MySQL | 源业务数据库 |
| LangChain | LLM 编排框架 |
| DeepSeek | 大语言模型（Cypher 生成 + 答案生成） |
| BGE-large-zh-v1.5 | 中文文本嵌入模型 |
| FastAPI | Web 服务框架 |
| Seqeval | NER 序列标注评估 |

## License

MIT
