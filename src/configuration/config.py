import os
from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent.parent

# 加载 .env 文件（如果 python-dotenv 已安装）
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT_DIR / '.env')
except ImportError:
    pass  # python-dotenv 未安装，依赖系统环境变量或手动设置

# 目录路径
DATA_DIR = ROOT_DIR / 'data'
NER_DIR = 'ner'
RAW_DIR = DATA_DIR / NER_DIR / 'raw'
PROCESSED_DIR = DATA_DIR / NER_DIR / 'processed'

LOGS_DIR = ROOT_DIR / 'logs'
CHECKPOINT_DIR = ROOT_DIR / 'checkpoints'

# web 静态目录
WEB_STATS_DIR = ROOT_DIR / 'src' / 'web' / 'static'

# 数据文件名和模型
RAW_DATA_FILE = str(RAW_DIR / 'data.json')
MODEL_DIR = "google-bert/bert-base-chinese"

# 超参数
BATCH_SIZE = 2
EPOCHS = 5
LEARNING_RATE = 1e-5

SAVE_STEPS = 20

# NER 任务分类标签
LABELS = ['B', 'I', 'O']

# 数据库连接 — 从环境变量读取
MYSQL_CONFIG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'port': int(os.getenv('MYSQL_PORT', '3306')),
    'user': os.getenv('MYSQL_USER', 'root'),
    'password': os.getenv('MYSQL_PASSWORD'),
    'database': os.getenv('MYSQL_DATABASE', 'gmall'),
}

# Neo4j — 从环境变量读取
NEO4J_CONFIG = {
    'uri': os.getenv('NEO4J_URI', 'neo4j://localhost:7687'),
    'auth': (os.getenv('NEO4J_USERNAME', 'neo4j'), os.getenv('NEO4J_PASSWORD')),
}

# DeepSeek API Key — 从环境变量读取
API_KEY = os.getenv('DEEPSEEK_API_KEY')

