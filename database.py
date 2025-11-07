import sqlite3
import json
import os
from datetime import datetime
import hashlib


def init_database():
    """Инициализация базы данных для CRM Авито"""
    conn = sqlite3.connect('tbg_crm.db')
    cursor = conn.cursor()

    # Таблица пользователей с ролями
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'manager', -- admin/manager
        is_active BOOLEAN DEFAULT 1,
        salary DECIMAL(10,2) DEFAULT 0,
        kpi_score DECIMAL(5,2) DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        settings TEXT DEFAULT '{}'
    )
    ''')

    # Таблица магазинов Авито
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS avito_shops (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        shop_url TEXT UNIQUE NOT NULL,
        api_key TEXT,
        is_active BOOLEAN DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # Таблица назначений менеджеров на магазины
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS manager_assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        manager_id INTEGER,
        shop_id INTEGER,
        assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (manager_id) REFERENCES users (id),
        FOREIGN KEY (shop_id) REFERENCES avito_shops (id)
    )
    ''')

    # Таблица чатов
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS avito_chats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shop_id INTEGER,
        chat_id TEXT UNIQUE NOT NULL,
        client_name TEXT,
        client_phone TEXT,
        product_url TEXT,
        last_message TEXT,
        priority TEXT DEFAULT 'new', -- urgent/new/active/waiting/delivery
        status TEXT DEFAULT 'active',
        unread_count INTEGER DEFAULT 0,
        response_timer INTEGER DEFAULT 0, -- время в минутах
        assigned_manager_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (shop_id) REFERENCES avito_shops (id),
        FOREIGN KEY (assigned_manager_id) REFERENCES users (id)
    )
    ''')

    # Таблица сообщений
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS avito_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER,
        message_text TEXT NOT NULL,
        message_type TEXT DEFAULT 'incoming', -- incoming/outgoing
        sender_name TEXT,
        is_read BOOLEAN DEFAULT 0,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (chat_id) REFERENCES avito_chats (id)
    )
    ''')

    # Таблица доставок
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS deliveries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER,
        manager_id INTEGER,
        delivery_status TEXT DEFAULT 'processing', -- processing/shipped/delivered
        address TEXT,
        tracking_number TEXT,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (chat_id) REFERENCES avito_chats (id),
        FOREIGN KEY (manager_id) REFERENCES users (id)
    )
    ''')

    # Таблица KPI настроек
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS kpi_settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        parameter_name TEXT UNIQUE NOT NULL, -- response_time, conversion, etc
        weight DECIMAL(3,2) DEFAULT 1.0,
        min_value DECIMAL(5,2) DEFAULT 0,
        penalty_amount DECIMAL(10,2) DEFAULT 0,
        bonus_amount DECIMAL(10,2) DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # Таблица тем и настроек
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS user_settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE,
        theme TEXT DEFAULT 'dark', -- dark/light
        colors TEXT DEFAULT '{}',
        sound_alerts BOOLEAN DEFAULT 1,
        push_notifications BOOLEAN DEFAULT 1,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    ''')

    # Добавляем тестовые данные
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        # Хешируем пароли
        def hash_password(password):
            return hashlib.sha256(password.encode()).hexdigest()

        # Добавляем администратора
        cursor.execute('''
        INSERT INTO users (username, email, password, role, salary, settings)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            'Администратор',
            'admin@tbg.com',
            hash_password('admin123'),
            'admin',
            0,
            json.dumps({'theme': 'dark', 'notifications': True})
        ))

        # Добавляем менеджера
        cursor.execute('''
        INSERT INTO users (username, email, password, role, salary, kpi_score, settings)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            'Адлан Джабраилов',
            'dannnnnbb@gmail.com',
            hash_password('manager123'),
            'manager',
            50000,
            85.5,
            json.dumps({'theme': 'dark', 'sound_alerts': True})
        ))

        # Добавляем тестовые магазины
        cursor.execute('''
        INSERT INTO avito_shops (name, shop_url, api_key)
        VALUES (?, ?, ?)
        ''', ('Магазин электроники', 'https://www.avito.ru/user123', 'test_api_key_1'))

        cursor.execute('''
        INSERT INTO avito_shops (name, shop_url, api_key) 
        VALUES (?, ?, ?)
        ''', ('Магазин одежды', 'https://www.avito.ru/user456', 'test_api_key_2'))

        # Назначаем менеджера на магазины
        cursor.execute('''
        INSERT INTO manager_assignments (manager_id, shop_id)
        VALUES (?, ?)
        ''', (2, 1))

        cursor.execute('''
        INSERT INTO manager_assignments (manager_id, shop_id)
        VALUES (?, ?)
        ''', (2, 2))

        # Добавляем KPI настройки
        kpi_parameters = [
            ('response_time', 0.3, 10, 500, 1000),
            ('conversion_rate', 0.4, 20, 300, 800),
            ('customer_satisfaction', 0.2, 80, 200, 500),
            ('messages_per_chat', 0.1, 5, 100, 300)
        ]

        for param in kpi_parameters:
            cursor.execute('''
            INSERT INTO kpi_settings (parameter_name, weight, min_value, penalty_amount, bonus_amount)
            VALUES (?, ?, ?, ?, ?)
            ''', param)

        # Добавляем настройки пользователей
        cursor.execute('INSERT INTO user_settings (user_id) VALUES (?)', (1,))
        cursor.execute('INSERT INTO user_settings (user_id) VALUES (?)', (2,))

        # Добавляем тестовые чаты для демонстрации
        test_chats = [
            # СРОЧНЫЕ чаты (>20 минут)
            (1, 'chat_001', 'Иван Петров', '+79161234567', 'https://www.avito.ru/iphone',
             'Здравствуйте! Интересует iPhone 13. Есть в наличии?', 'urgent', 'active', 1, 25, 2),
            (1, 'chat_002', 'Мария Сидорова', '+79167654321', 'https://www.avito.ru/macbook',
             'Срочно нужен MacBook Pro! Цена актуальна?', 'urgent', 'active', 2, 35, 2),

            # НОВЫЕ чаты (<1 часа)
            (2, 'chat_003', 'Алексей Козлов', '+79169998877', 'https://www.avito.ru/jacket',
             'Добрый день! Какой размер посоветуете?', 'new', 'active', 0, 5, 2),
            (1, 'chat_004', 'Елена Васнецова', '+79165554433', 'https://www.avito.ru/airpods',
             'Здравствуйте! AirPods Pro есть в наличии?', 'new', 'active', 0, 15, 2),

            # АКТИВНЫЕ чаты
            (2, 'chat_005', 'Дмитрий Орлов', '+79162223344', 'https://www.avito.ru/shoes', 'Спасибо! Жду доставку',
             'active', 'active', 0, 120, 2),
            (1, 'chat_006', 'Ольга Новикова', '+79163332211', 'https://www.avito.ru/watch', 'Уточните гарантию',
             'active', 'active', 1, 180, 2),

            # ЧАТЫ В ДОСТАВКЕ
            (2, 'chat_007', 'Сергей Волков', '+79164445566', 'https://www.avito.ru/dress', 'Заказ получен, спасибо!',
             'delivery', 'completed', 0, 300, 2),
            (1, 'chat_008', 'Анна Морозова', '+79167778899', 'https://www.avito.ru/camera', 'Когда будет доставка?',
             'delivery', 'processing', 0, 250, 2),
        ]

        for chat in test_chats:
            cursor.execute('''
            INSERT INTO avito_chats (shop_id, chat_id, client_name, client_phone, product_url, last_message, priority, status, unread_count, response_timer, assigned_manager_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', chat)

        # Добавляем тестовые сообщения
        test_messages = [
            (1, 'Здравствуйте! Интересует iPhone 13. Есть в наличии?', 'incoming', 'Иван Петров', 0),
            (2, 'Срочно нужен MacBook Pro! Цена актуальна?', 'incoming', 'Мария Сидорова', 0),
            (3, 'Добрый день! Какой размер посоветуете?', 'incoming', 'Алексей Козлов', 0),
            (4, 'Здравствуйте! AirPods Pro есть в наличии?', 'incoming', 'Елена Васнецова', 0),
            (5, 'Спасибо! Жду доставку', 'incoming', 'Дмитрий Орлов', 1),
            (6, 'Уточните гарантию', 'incoming', 'Ольга Новикова', 0),
            (7, 'Заказ получен, спасибо!', 'incoming', 'Сергей Волков', 1),
            (8, 'Когда будет доставка?', 'incoming', 'Анна Морозова', 0),
        ]

        for msg in test_messages:
            cursor.execute('''
            INSERT INTO avito_messages (chat_id, message_text, message_type, sender_name, is_read)
            VALUES (?, ?, ?, ?, ?)
            ''', msg)

        print("✅ Тестовые чаты и сообщения добавлены")

    conn.commit()
    conn.close()
    print("✅ CRM база данных инициализирована")


def get_db_connection():
    """Получение соединения с базой данных"""
    conn = sqlite3.connect('tbg_crm.db')
    conn.row_factory = sqlite3.Row
    return conn


# Инициализируем базу данных при импорте
init_database()