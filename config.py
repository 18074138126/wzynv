# config.py
import os
from datetime import timedelta

from dotenv import load_dotenv

# 加载.env文件中的环境变量
load_dotenv()


class Config:
    # 环境配置
    ENV = os.environ.get('FLASK_ENV', 'production')
    DEBUG = ENV == 'development'

    # 数据库配置 - 支持环境变量和本地配置
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '123456')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'nexusvault_db')
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT', 3306))

    # 检查是否有渲染环境的数据库URL（用于PlanetScale）
    DATABASE_URL = os.environ.get('DATABASE_URL')
    if DATABASE_URL and DATABASE_URL.startswith('mysql://'):
        # 解析PlanetScale数据库URL
        import re
        pattern = r'mysql://([^:]+):([^@]+)@([^/]+)/([^?]+)'
        match = re.match(pattern, DATABASE_URL)
        if match:
            MYSQL_USER = match.group(1)
            MYSQL_PASSWORD = match.group(2)
            MYSQL_HOST = match.group(3)
            MYSQL_DB = match.group(4)

    # JWT 配置
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-change-this-in-production')
    JWT_ALGORITHM = 'HS256'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    JWT_SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-change-this-in-production')

    # 邮件配置 - 生产环境使用环境变量
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.qq.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 465))
    MAIL_USE_SSL = os.environ.get('MAIL_USE_SSL', 'True').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '2134409357@qq.com')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', 'vwusdlohnmlqdfhe')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', MAIL_USERNAME)

    # 应用信息
    APP_NAME = 'NexusVault'
    APP_URL = os.environ.get('APP_URL', 'http://localhost:3000')

    # CORS配置
    FRONTEND_URL = os.environ.get('FRONTEND_URL', 'http://localhost:3000')