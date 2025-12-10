# email_service.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
from config import Config
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmailService:
    """邮件服务类 - 使用统一的系统邮箱发送所有邮件"""

    @staticmethod
    def send_reset_password_email(to_email, username, verification_code):
        """
        发送重置密码邮件

        参数:
            to_email: 收件人邮箱
            username: 收件人用户名
            verification_code: 验证码
        """
        try:
            # 创建邮件
            subject = f"{Config.APP_NAME} - 密码重置验证码"
            body_html, body_text = EmailService._create_email_content(username, verification_code)

            # 发送邮件
            success = EmailService._send_email(
                to_email=to_email,
                subject=subject,
                body_html=body_html,
                body_text=body_text
            )

            if success:
                logger.info(f"✅ 重置密码邮件已发送至: {to_email}")
                return True
            else:
                logger.error(f"❌ 发送重置密码邮件失败: {to_email}")
                return False

        except Exception as e:
            logger.error(f"❌ 发送邮件时出错: {e}")
            # 在开发环境下，输出验证码到控制台
            if Config.DEBUG:
                print(f"⚠️ 邮件发送失败，验证码: {verification_code}")
                print(f"收件人: {to_email}, 用户名: {username}")
            return False

    @staticmethod
    def _create_email_content(username, verification_code):
        """创建邮件内容"""
        # HTML版本
        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>密码重置验证码</title>
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    margin: 0;
                    padding: 0;
                    background-color: #f4f4f4;
                }}
                .container {{
                    max-width: 600px;
                    margin: 0 auto;
                    background: white;
                    border-radius: 10px;
                    overflow: hidden;
                    box-shadow: 0 4px 20px rgba(0,0,0,0.1);
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 40px 20px;
                    text-align: center;
                }}
                .header h1 {{
                    margin: 0;
                    font-size: 28px;
                    font-weight: 600;
                }}
                .content {{
                    padding: 40px;
                }}
                .greeting {{
                    font-size: 18px;
                    margin-bottom: 20px;
                    color: #555;
                }}
                .code-container {{
                    background: #f8f9fa;
                    border-radius: 8px;
                    padding: 30px;
                    text-align: center;
                    margin: 30px 0;
                    border: 2px dashed #dee2e6;
                }}
                .verification-code {{
                    font-size: 36px;
                    font-weight: 700;
                    color: #667eea;
                    letter-spacing: 10px;
                    margin: 15px 0;
                }}
                .hint {{
                    color: #666;
                    font-size: 14px;
                    margin-top: 10px;
                }}
                .warning {{
                    background: #fff3cd;
                    border: 1px solid #ffeaa7;
                    border-radius: 6px;
                    padding: 15px;
                    margin: 20px 0;
                    color: #856404;
                }}
                .footer {{
                    margin-top: 40px;
                    padding-top: 20px;
                    border-top: 1px solid #eee;
                    color: #999;
                    font-size: 12px;
                    text-align: center;
                }}
                .steps {{
                    background: #e8f4fd;
                    border-radius: 8px;
                    padding: 20px;
                    margin: 25px 0;
                }}
                .steps ol {{
                    margin: 10px 0;
                    padding-left: 20px;
                }}
                .steps li {{
                    margin: 8px 0;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>{Config.APP_NAME}</h1>
                    <p>安全 · 高效 · 可靠</p>
                </div>

                <div class="content">
                    <div class="greeting">
                        尊敬的 <strong>{username}</strong>，您好！
                    </div>

                    <p>我们收到了您重置密码的请求。请使用下面的验证码完成身份验证：</p>

                    <div class="code-container">
                        <p>您的验证码是：</p>
                        <div class="verification-code">{verification_code}</div>
                        <div class="hint">（请在15分钟内完成验证）</div>
                    </div>

                    <div class="steps">
                        <p><strong>操作步骤：</strong></p>
                        <ol>
                            <li>复制或记住上面的验证码</li>
                            <li>返回 {Config.APP_NAME} 页面</li>
                            <li>输入验证码完成身份验证</li>
                            <li>设置新的登录密码</li>
                        </ol>
                    </div>

                    <div class="warning">
                        <strong>⚠️ 安全提醒：</strong>
                        <ul>
                            <li>请不要将此验证码透露给任何人</li>
                            <li>我们不会通过电话或短信索要验证码</li>
                            <li>如非本人操作，请忽略此邮件</li>
                            <li>验证码有效期为15分钟，过期需重新获取</li>
                        </ul>
                    </div>

                    <p>如果您没有请求重置密码，请立即登录您的账户检查安全状态，或联系我们的客服。</p>

                    <div class="footer">
                        <p>此邮件由 {Config.APP_NAME} 系统自动发送，请勿回复。</p>
                        <p>© {datetime.now().year} {Config.APP_NAME}. 保留所有权利。</p>
                        <p>{Config.APP_URL}</p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """

        # 纯文本版本（备用）
        text_content = f"""
        尊敬的 {username}，您好！

        我们收到了您重置 {Config.APP_NAME} 密码的请求。

        您的验证码是：{verification_code}
        （请在15分钟内完成验证）

        操作步骤：
        1. 复制或记住上面的验证码
        2. 返回 {Config.APP_NAME} 页面
        3. 输入验证码完成身份验证
        4. 设置新的登录密码

        安全提醒：
        - 请不要将此验证码透露给任何人
        - 我们不会通过电话或短信索要验证码
        - 如非本人操作，请忽略此邮件
        - 验证码有效期为15分钟，过期需重新获取

        如果您没有请求重置密码，请立即登录您的账户检查安全状态。

        ---
        此邮件由 {Config.APP_NAME} 系统自动发送，请勿回复。
        © {datetime.now().year} {Config.APP_NAME}. 保留所有权利。
        {Config.APP_URL}
        """

        return html_content, text_content

    @staticmethod
    def _send_email(to_email, subject, body_html, body_text):
        """实际发送邮件"""
        try:
            # 检查配置
            if not Config.MAIL_USERNAME or not Config.MAIL_PASSWORD:
                logger.error("❌ 邮箱配置不完整，请检查MAIL_USERNAME和MAIL_PASSWORD")
                return False

            # 创建邮件
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = formataddr((Config.APP_NAME, Config.MAIL_USERNAME))
            msg['To'] = to_email
            msg['Reply-To'] = Config.MAIL_DEFAULT_SENDER

            # 添加邮件正文
            part1 = MIMEText(body_text, 'plain', 'utf-8')
            part2 = MIMEText(body_html, 'html', 'utf-8')
            msg.attach(part1)
            msg.attach(part2)

            # 连接邮件服务器并发送
            if Config.MAIL_USE_SSL:
                server = smtplib.SMTP_SSL(Config.MAIL_SERVER, Config.MAIL_PORT)
            else:
                server = smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT)
                if Config.MAIL_USE_TLS:
                    server.starttls()

            # 登录
            server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)

            # 发送邮件
            server.send_message(msg)

            # 关闭连接
            server.quit()

            return True

        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"❌ 邮件服务器认证失败: {e}")
            logger.error("请检查邮箱地址和授权码是否正确")
            return False

        except smtplib.SMTPException as e:
            logger.error(f"❌ SMTP错误: {e}")
            return False

        except Exception as e:
            logger.error(f"❌ 发送邮件时发生未知错误: {e}")
            return False

    @staticmethod
    def test_connection():
        """测试邮件服务器连接"""
        try:
            if not Config.MAIL_USERNAME or not Config.MAIL_PASSWORD:
                print("❌ 邮箱配置不完整")
                return False

            print(f"正在测试连接至 {Config.MAIL_SERVER}:{Config.MAIL_PORT}...")

            if Config.MAIL_USE_SSL:
                server = smtplib.SMTP_SSL(Config.MAIL_SERVER, Config.MAIL_PORT)
            else:
                server = smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT)
                if Config.MAIL_USE_TLS:
                    server.starttls()

            server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)

            print(f"✅ 连接成功！登录用户: {Config.MAIL_USERNAME}")

            server.quit()
            return True

        except smtplib.SMTPAuthenticationError:
            print("❌ 认证失败，请检查：")
            print("  1. 邮箱地址是否正确")
            print("  2. 授权码是否正确（不是邮箱密码）")
            print("  3. 是否开启了SMTP服务")
            return False
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False