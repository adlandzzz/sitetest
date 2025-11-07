from flask import Flask, jsonify, render_template, send_from_directory, request, session, redirect, url_for
import json
import os
from database import get_db_connection, init_database
from auth import authenticate_user, get_user_by_id, get_user_settings

# Создаем приложение Flask
app = Flask(__name__)
app.secret_key = 'tbg_crm_secret_key_2024'  # В продакшене заменить на случайный ключ

# Инициализируем базу данных при старте
init_database()


# Функция для получения статистики
def get_system_stats():
    conn = get_db_connection()

    # Считаем общее количество чатов
    total_chats = conn.execute('SELECT COUNT(*) as count FROM avito_chats').fetchone()['count']

    # Считаем активные чаты
    active_chats = conn.execute('SELECT COUNT(*) as count FROM avito_chats WHERE status = "active"').fetchone()['count']

    # Считаем срочные чаты
    urgent_chats = conn.execute('SELECT COUNT(*) as count FROM avito_chats WHERE priority = "urgent"').fetchone()[
        'count']

    # Считаем пользователей
    total_users = conn.execute('SELECT COUNT(*) as count FROM users').fetchone()['count']
    total_managers = conn.execute('SELECT COUNT(*) as count FROM users WHERE role = "manager"').fetchone()['count']

    # Считаем магазины
    total_shops = conn.execute('SELECT COUNT(*) as count FROM avito_shops').fetchone()['count']

    conn.close()

    return {
        'total_chats': total_chats,
        'active_chats': active_chats,
        'urgent_chats': urgent_chats,
        'total_users': total_users,
        'total_managers': total_managers,
        'total_shops': total_shops
    }


# Главная страница - редирект на логин
@app.route('/')
def home():
    if 'user_id' in session:
        user = get_user_by_id(session['user_id'])
        if user['role'] == 'admin':
            return redirect('/admin/dashboard')
        else:
            return redirect('/manager/dashboard')
    return redirect('/login')


# Страница входа
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = authenticate_user(email, password)
        if user:
            session['user_id'] = user['id']
            session['user_role'] = user['role']

            if user['role'] == 'admin':
                return redirect('/admin/dashboard')
            else:
                return redirect('/manager/dashboard')
        else:
            return render_template('login.html', error='Неверный email или пароль')

    return render_template('login.html')


# Выход
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# Админ панель
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('user_role') != 'admin':
        return redirect('/login')

    user = get_user_by_id(session['user_id'])
    stats = get_system_stats()
    return render_template('admin_dashboard.html', user=user, stats=stats)


# Панель менеджера
@app.route('/manager/dashboard')
def manager_dashboard():
    if 'user_id' not in session or session.get('user_role') != 'manager':
        return redirect('/login')

    user = get_user_by_id(session['user_id'])
    stats = get_system_stats()
    return render_template('manager_dashboard.html', user=user, stats=stats)


# API для получения данных пользователя
@app.route('/api/user')
def get_current_user():
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    user = get_user_by_id(session['user_id'])
    return jsonify(user)


# API для получения статистики
@app.route('/api/stats')
def get_stats():
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    stats = get_system_stats()
    return jsonify(stats)


# API для получения списка пользователей (только для админа)
@app.route('/api/users')
def get_users():
    if 'user_id' not in session or session.get('user_role') != 'admin':
        return jsonify({'error': 'Access denied'}), 403

    conn = get_db_connection()
    users = conn.execute('''
        SELECT id, username, email, role, is_active, kpi_score, created_at 
        FROM users 
        ORDER BY created_at DESC
    ''').fetchall()
    conn.close()

    users_list = [dict(user) for user in users]
    return jsonify(users_list)


# API для получения магазинов
@app.route('/api/shops')
def get_shops():
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    conn = get_db_connection()

    if session.get('user_role') == 'admin':
        # Админ видит все магазины
        shops = conn.execute('SELECT * FROM avito_shops ORDER BY created_at DESC').fetchall()
    else:
        # Менеджер видит только назначенные магазины
        shops = conn.execute('''
            SELECT s.* FROM avito_shops s
            JOIN manager_assignments ma ON s.id = ma.shop_id
            WHERE ma.manager_id = ? AND s.is_active = 1
            ORDER BY s.created_at DESC
        ''', (session['user_id'],)).fetchall()

    conn.close()

    shops_list = [dict(shop) for shop in shops]
    return jsonify(shops_list)


# API для получения чатов
@app.route('/api/chats')
def get_chats():
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401

    conn = get_db_connection()

    if session.get('user_role') == 'admin':
        # Админ видит все чаты
        chats = conn.execute('''
            SELECT c.*, s.name as shop_name 
            FROM avito_chats c
            LEFT JOIN avito_shops s ON c.shop_id = s.id
            ORDER BY c.updated_at DESC
        ''').fetchall()
    else:
        # Менеджер видит чаты только из назначенных магазинов
        chats = conn.execute('''
            SELECT c.*, s.name as shop_name 
            FROM avito_chats c
            JOIN avito_shops s ON c.shop_id = s.id
            JOIN manager_assignments ma ON s.id = ma.shop_id
            WHERE ma.manager_id = ?
            ORDER BY c.updated_at DESC
        ''', (session['user_id'],)).fetchall()

    conn.close()

    chats_list = [dict(chat) for chat in chats]
    return jsonify(chats_list)


# Статические файлы
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('../frontend', filename)


# Страница управления чатами
@app.route('/chats')
def chats_page():
    if 'user_id' not in session:
        return redirect('/login')

    user = get_user_by_id(session['user_id'])
    return render_template('chats.html', user=user)

# CSS файлы
@app.route('/css/<filename>')
def serve_css(filename):
    return send_from_directory('../frontend/css', filename)


# Запускаем сервер
if __name__ == '__main__':
    print("🚀 Запускаем CRM систему...")
    print("📊 База данных: tbg_crm.db")
    print("👤 Тестовые пользователи:")
    print("   Админ: admin@tbg.com / admin123")
    print("   Менеджер: dannnnnbb@gmail.com / manager123")
    print("🌐 Сервер доступен по адресу: http://localhost:5000")
    app.run(debug=True, port=5000)