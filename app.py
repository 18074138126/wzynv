from flask import Flask, request, jsonify
from models import init_db, create_user, get_user_by_username, check_password, update_last_login
from auth import generate_token, token_required

from models import generate_reset_token, verify_reset_token, get_user_by_email, update_user_password, mark_token_as_used
from flask_cors import CORS
app = Flask(__name__)


# 修改为更完整的 CORS 配置


CORS(app,
     supports_credentials=True,
     origins='http://localhost:3000',
     methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
     allow_headers=['Content-Type', 'Authorization'],
     expose_headers=['Content-Type', 'Authorization']
)


# 初始化数据库
@app.before_request
def before_request():
    if not hasattr(app, 'initialized'):
        init_db()
        app.initialized = True


# app.py 中的 forgot-password 路由
@app.route('/api/forgot-password', methods=['POST'])
def forgot_password():
    try:
        data = request.get_json()
        email = data.get('email')

        if not email:
            return jsonify({'message': '请输入邮箱地址'}), 400

        # 检查邮箱是否存在
        user = get_user_by_email(email)

        # 安全考虑：即使邮箱不存在，也返回相同的成功消息，防止邮箱枚举攻击
        if not user:
            # 记录日志但不告诉用户邮箱不存在
            print(f"[安全] 密码重置请求，但邮箱不存在: {email}")
            # 模拟发送时间，防止时序攻击
            import time
            time.sleep(0.5)

            # 返回通用的成功消息
            return jsonify({
                'message': '如果该邮箱已注册，验证码将发送到您的邮箱'
            }), 200

        # 生成重置token和验证码
        result = generate_reset_token(email)
        verification_code = result['code']

        # 发送邮件
        from email_service import EmailService
        success = EmailService.send_reset_password_email(
            to_email=email,
            username=user.get('username', '用户'),
            verification_code=verification_code
        )

        if success:
            # 记录日志
            print(f"✅ 验证码已发送至: {email}, 用户: {user['username']}")

            return jsonify({
                'message': '验证码已发送到您的邮箱，请查收',
                'email': email
            }), 200
        else:
            return jsonify({
                'message': '邮件发送失败，请稍后重试或联系客服'
            }), 500

    except Exception as e:
        print(f"❌ 忘记密码处理失败: {e}")
        # 记录详细错误到日志
        import traceback
        traceback.print_exc()

        return jsonify({'message': '服务器错误，请稍后重试'}), 500

@app.route('/api/verify-reset-code', methods=['POST'])
def verify_reset_code():
    try:
        data = request.get_json()
        email = data.get('email')
        verification_code = data.get('verification_code')

        if not all([email, verification_code]):
            return jsonify({'message': '请输入邮箱和验证码'}), 400

        # 验证验证码
        if verify_reset_token(email, verification_code):
            # 标记验证码为已验证（但不标记为已使用，等密码重置完成再标记）
            return jsonify({
                'message': '验证码验证成功',
                'verified': True
            }), 200
        else:
            return jsonify({
                'message': '验证码无效或已过期',
                'verified': False
            }), 400

    except Exception as e:
        print(f"验证验证码失败: {e}")
        return jsonify({'message': '服务器错误'}), 500


@app.route('/api/reset-password', methods=['POST'])
def reset_password():
    try:
        data = request.get_json()
        email = data.get('email')
        verification_code = data.get('verification_code')
        new_password = data.get('new_password')
        confirm_password = data.get('confirm_password')

        if not all([email, verification_code, new_password, confirm_password]):
            return jsonify({'message': '请填写所有字段'}), 400

        # 验证两次密码是否一致
        if new_password != confirm_password:
            return jsonify({'message': '两次输入的密码不一致'}), 400

        # 验证密码长度
        if len(new_password) < 6:
            return jsonify({'message': '密码长度至少6位'}), 400

        # 验证验证码
        if not verify_reset_token(email, verification_code):
            return jsonify({'message': '验证码无效或已过期'}), 400

        # 更新密码
        if update_user_password(email, new_password):
            # 标记验证码为已使用
            mark_token_as_used(email, verification_code)

            return jsonify({
                'message': '密码重置成功'
            }), 200
        else:
            return jsonify({'message': '密码重置失败'}), 500

    except Exception as e:
        print(f"重置密码失败: {e}")
        return jsonify({'message': '服务器错误'}), 500

@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')

        if not all([username, email, password]):
            return jsonify({'message': '请填写所有必填字段'}), 400

        user_id = create_user(username, email, password)

        return jsonify({
            'message': '注册成功',
            'user_id': user_id,
            'username': username
        }), 201

    except ValueError as e:
        return jsonify({'message': str(e)}), 400
    except Exception as e:
        return jsonify({'message': '服务器错误'}), 500


@app.route('/api/login', methods=['POST'])
def login():
    try:
        print("=== 登录请求开始 ===")
        data = request.get_json()
        print(f"收到的数据: {data}")

        if not data:
            return jsonify({'message': '请求体不能为空'}), 400

        username = data.get('username')
        password = data.get('password')

        if not username or not password:
            return jsonify({'message': '用户名和密码不能为空'}), 400

        print(f"查找用户: {username}")
        user = get_user_by_username(username)

        if not user:
            print(f"用户未找到: {username}")
            return jsonify({'message': '用户名或密码错误'}), 401

        print(f"验证密码: {username}")
        if not check_password(password, user['password_hash']):
            print(f"密码不匹配: {username}")
            return jsonify({'message': '用户名或密码错误'}), 401

        # 更新最后登录时间
        update_last_login(user['id'])

        # 生成 token
        token = generate_token(user['id'], username)

        return jsonify({
            'message': '登录成功',
            'token': token,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'full_name': user['full_name'],
                'avatar_url': user['avatar_url']
            }
        }), 200

    except Exception as e:
        print(f"❌ 登录失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'message': '服务器错误'}), 500



@app.route('/api/profile', methods=['GET'])
@token_required
def get_profile():
    try:
        user = get_user_by_username(request.username)

        if not user:
            return jsonify({'message': '用户不存在'}), 404

        return jsonify({
            'user': {
                'id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'full_name': user['full_name'],
                'bio': user['bio'],
                'avatar_url': user['avatar_url'],
                'created_at': user['created_at'].isoformat() if user['created_at'] else None,
                'last_login': user['last_login'].isoformat() if user['last_login'] else None
            }
        }), 200

    except Exception as e:
        return jsonify({'message': '服务器错误'}), 500


@app.route('/api/home', methods=['GET'])
@token_required
def home():
    try:
        user = get_user_by_username(request.username)

        return jsonify({
            'message': f'欢迎回来，{user["username"]}！',
            'dashboard': {
                'welcome': '欢迎使用 NexusVault',
                'features': [
                    '安全的个人数据存储',
                    '端到端加密',
                    '多设备同步',
                    '个性化空间'
                ],
                'stats': {
                    'storage_used': '0 GB',
                    'items_count': 0,
                    'last_activity': '刚刚'
                }
            }
        }), 200

    except Exception as e:
        return jsonify({'message': '服务器错误'}), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'service': 'NexusVault API'}), 200

@app.route('/')
def index():
    return jsonify({
        'message': '欢迎访问 NexusVault API',
        'status': 'running',
        'version': '1.0.0'
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)