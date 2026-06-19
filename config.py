"""
配置管理模块
"""
import os
from pathlib import Path

# 项目根目录
ROOT_DIR = Path(__file__).parent

# DeepSeek API 配置
# 方式一：直接在这里填你的 API Key（自己用最简单）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

# 方式二：从 .env 文件读取（更安全，后续部署时用）
if not DEEPSEEK_API_KEY:
    env_file = ROOT_DIR / ".env"
    if env_file.exists():
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("DEEPSEEK_API_KEY=") and not line.startswith("#"):
                    DEEPSEEK_API_KEY = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break

DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
DEEPSEEK_MODEL = "deepseek-chat"

# API 调用配置
API_TIMEOUT = 60          # 最长等待秒数
API_MAX_RETRIES = 2       # 失败重试次数

# 文件上传限制
MAX_FILE_SIZE_MB = 10     # 上传文件最大 MB
MAX_JD_LENGTH = 5000      # JD 输入框字符上限
MAX_RESUME_LENGTH = 8000  # 简历输入框字符上限

# 历史记录目录
DATA_DIR = ROOT_DIR / "data"
HISTORY_DIR = DATA_DIR / "history"
RESUME_LIBRARY_DIR = DATA_DIR / "resume_library"

for d in [DATA_DIR, HISTORY_DIR, RESUME_LIBRARY_DIR]:
    d.mkdir(parents=True, exist_ok=True)
