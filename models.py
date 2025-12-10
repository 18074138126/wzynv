# models.py - 移除所有密码加密相关代码
import pymysql
from config import Config
import secrets
import string
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


def get_db_connection():
    return pymysql.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB,
        port=Config.MYSQL_PORT,
        cursorclass=pymysql.cursors.DictCursor,
        charset='utf8mb4'
    )


# 在 models.py 的 init_db() 函数中添加以下表
def init_db():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # 创建用户表（已存在，保持不变）
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(80) UNIQUE NOT NULL,
                    email VARCHAR(120) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP NULL
                )
            ''')

            # 创建用户资料表（已存在，保持不变）
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_profiles (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT UNIQUE NOT NULL,
                    full_name VARCHAR(100),
                    bio TEXT,
                    avatar_url VARCHAR(255),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')

            # 新增：创建密码重置表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS password_resets (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    email VARCHAR(120) NOT NULL,
                    reset_token VARCHAR(255) NOT NULL,
                    verification_code VARCHAR(6),
                    expires_at TIMESTAMP NOT NULL,
                    is_used BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_email (email),
                    INDEX idx_token (reset_token)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            ''')

            conn.commit()
            print("数据库初始化完成")
    finally:
        conn.close()


def generate_reset_token(email):
    """生成重置密码的token"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # 生成随机token
            token = secrets.token_urlsafe(32)

            # 生成6位验证码
            verification_code = ''.join(secrets.choice(string.digits) for i in range(6))

            # 设置过期时间（15分钟）
            expires_at = datetime.now() + timedelta(minutes=15)

            # 删除该邮箱之前的重置请求
            cursor.execute(
                'DELETE FROM password_resets WHERE email = %s',
                (email,)
            )

            # 插入新的重置请求
            cursor.execute(
                '''INSERT INTO password_resets 
                   (email, reset_token, verification_code, expires_at) 
                   VALUES (%s, %s, %s, %s)''',
                (email, token, verification_code, expires_at)
            )

            conn.commit()
            return {
                'token': token,
                'code': verification_code
            }
    finally:
        conn.close()


def verify_reset_token(email, verification_code):
    """验证重置密码的验证码"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute('''
                SELECT * FROM password_resets 
                WHERE email = %s AND verification_code = %s 
                AND is_used = FALSE AND expires_at > NOW()
            ''', (email, verification_code))

            result = cursor.fetchone()
            return result is not None
    finally:
        conn.close()


def get_user_by_email(email):
    """根据邮箱获取用户"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute('''
                SELECT u.*, up.full_name, up.bio, up.avatar_url 
                FROM users u 
                LEFT JOIN user_profiles up ON u.id = up.user_id 
                WHERE u.email = %s
            ''', (email,))
            return cursor.fetchone()
    finally:
        conn.close()


def update_user_password(email, new_password):
    """更新用户密码（明文存储）"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # 直接存储明文密码
            cursor.execute(
                'UPDATE users SET password_hash = %s WHERE email = %s',
                (new_password, email)
            )

            # 标记重置token为已使用
            cursor.execute(
                'UPDATE password_resets SET is_used = TRUE WHERE email = %s',
                (email,)
            )

            conn.commit()
            return True
    except Exception as e:
        print(f"更新密码失败: {e}")
        return False
    finally:
        conn.close()


def mark_token_as_used(email, verification_code):
    """标记验证码为已使用"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'UPDATE password_resets SET is_used = TRUE WHERE email = %s AND verification_code = %s',
                (email, verification_code)
            )
            conn.commit()
    finally:
        conn.close()


def send_reset_email(email, username, verification_code):
    """发送重置密码邮件"""
    try:
        # 创建邮件
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"{Config.APP_NAME} - 密码重置验证码"
        msg['From'] = Config.MAIL_DEFAULT_SENDER
        msg['To'] = email

        # HTML邮件内容
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                .code {{ font-size: 32px; font-weight: bold; color: #667eea; text-align: center; letter-spacing: 10px; padding: 20px; background: white; border-radius: 8px; margin: 20px 0; }}
                .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; color: #999; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>{Config.APP_NAME}</h1>
                    <p>密码重置验证码</p>
                </div>
                <div class="content">
                    <p>尊敬的 {username}，您好！</p>
                    <p>您正在进行密码重置操作，请在15分钟内使用以下验证码完成验证：</p>
                    <div class="code">{verification_code}</div>
                    <p>如果这不是您本人的操作，请忽略此邮件。</p>
                    <div class="footer">
                        <p>此邮件由系统自动发送，请勿回复。</p>
                        <p>© 2024 {Config.APP_NAME}. 保留所有权利。</p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """

        text = f"""
        尊敬的 {username}，您好！

        您正在进行密码重置操作，请在15分钟内使用以下验证码完成验证：

        验证码：{verification_code}

        如果这不是您本人的操作，请忽略此邮件。

        此邮件由系统自动发送，请勿回复。
        © 2024 {Config.APP_NAME}. 保留所有权利。
        """

        # 添加文本和HTML版本
        part1 = MIMEText(text, 'plain', 'utf-8')
        part2 = MIMEText(html, 'html', 'utf-8')
        msg.attach(part1)
        msg.attach(part2)

        # 连接到SMTP服务器并发送
        if Config.MAIL_USE_SSL:
            server = smtplib.SMTP_SSL(Config.MAIL_SERVER, Config.MAIL_PORT)
        else:
            server = smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT)
            server.starttls()

        server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
        server.send_message(msg)
        server.quit()

        print(f"✅ 验证码邮件已发送至: {email}")
        return True

    except Exception as e:
        print(f"❌ 发送邮件失败: {e}")
        # 开发环境下打印验证码
        if Config.DEBUG:
            print(f"开发模式验证码: {verification_code}")
        return False


def create_user(username, email, password):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        print("准备插入数据:", username, email, password)  # 调试输出

        # 直接存储明文密码
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
            (username, email, password)
        )
        user_id = cursor.lastrowid

        # 创建用户资料
        cursor.execute(
            'INSERT INTO user_profiles (user_id, full_name) VALUES (%s, %s)',
            (user_id, username)
        )

        conn.commit()
        return user_id
    except Exception as e:
        print("创建用户失败:", str(e))
        raise ValueError(f"用户创建失败: {str(e)}")
    finally:
        conn.close()


def check_password(plain_password, stored_password):
    """直接比较明文密码（不安全，仅用于测试）"""
    return plain_password == stored_password


def get_user_by_username(username):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute('''
                SELECT u.*, up.full_name, up.bio, up.avatar_url 
                FROM users u 
                LEFT JOIN user_profiles up ON u.id = up.user_id 
                WHERE u.username = %s
            ''', (username,))
            return cursor.fetchone()
    finally:
        conn.close()


def update_last_login(user_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = %s',
                (user_id,)
            )
            conn.commit()
    finally:
        conn.close()