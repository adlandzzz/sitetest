import hashlib
from database import get_db_connection


def hash_password(password):
    """Хеширование пароля"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password, hashed):
    """Проверка пароля"""
    return hash_password(password) == hashed


def authenticate_user(email, password):
    """Аутентификация пользователя"""
    conn = get_db_connection()
    user = conn.execute(
        'SELECT * FROM users WHERE email = ? AND is_active = 1',
        (email,)
    ).fetchone()
    conn.close()

    if user and verify_password(password, user['password']):
        return dict(user)
    return None


def get_user_by_id(user_id):
    """Получение пользователя по ID"""
    conn = get_db_connection()
    user = conn.execute(
        'SELECT id, username, email, role, is_active, kpi_score FROM users WHERE id = ?',
        (user_id,)
    ).fetchone()
    conn.close()

    return dict(user) if user else None


def get_user_settings(user_id):
    """Получение настроек пользователя"""
    conn = get_db_connection()
    settings = conn.execute(
        'SELECT * FROM user_settings WHERE user_id = ?',
        (user_id,)
    ).fetchone()
    conn.close()

    return dict(settings) if settings else None