import aiosqlite
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from config import DB_PATH, REFERRAL_PERCENT

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                referrer_id INTEGER,
                balance REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notified_expiry INTEGER DEFAULT 0
            )
        ''')
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                plan_id INTEGER,
                plan_type TEXT,
                start_date TIMESTAMP,
                end_date TIMESTAMP,
                is_active INTEGER DEFAULT 1,
                channel_id TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (plan_id) REFERENCES plans(id)
            )
        ''')
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                description TEXT,
                price REAL,
                old_price REAL,
                duration_days INTEGER,
                channel_id TEXT,
                is_active INTEGER DEFAULT 1
            )
        ''')
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS packs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                price REAL,
                channel_id TEXT,
                preview_link TEXT,
                is_active INTEGER DEFAULT 1
            )
        ''')
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS pack_purchases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                pack_id INTEGER,
                purchase_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                channel_id TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (pack_id) REFERENCES packs(id)
            )
        ''')
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount REAL,
                payment_method TEXT,
                payment_type TEXT,
                item_id TEXT,
                status TEXT DEFAULT 'pending',
                payment_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS withdrawals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount REAL,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                processed_at TIMESTAMP,
                admin_note TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE,
                channel_name TEXT,
                channel_type TEXT,
                is_active INTEGER DEFAULT 1
            )
        ''')
        
        await db.execute('''
            CREATE TABLE IF NOT EXISTS support_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                message_text TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')
        
        await db.commit()
        
        await init_default_settings(db)
        await init_default_plans(db)

async def init_default_settings(db):
    settings = [
        ('referral_percent', str(REFERRAL_PERCENT)),
        ('min_withdrawal', '100'),
        ('main_channel_id', ''),
        ('welcome_message', 'Добро пожаловать в бот! Выберите желаемый тарифный план:'),
        ('public_offer_text', 'Публичная оферта\n\n[Здесь должен быть текст оферты]')
    ]
    
    for key, value in settings:
        await db.execute(
            'INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)',
            (key, value)
        )
    await db.commit()

async def init_default_plans(db):
    plans = [
        ('Доступ на 1 месяц (Все Паки)', 'Полный доступ ко всем материалам', 479, None, 30, ''),
        ('Доступ Навсегда (Все Паки)', 'Единоразовый платёж = контент НАВСЕГДА!', 999, None, 0, '')
    ]
    
    for name, desc, price, old_price, days, channel in plans:
        await db.execute(
            'INSERT OR IGNORE INTO plans (id, name, description, price, old_price, duration_days, channel_id) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (plans.index((name, desc, price, old_price, days, channel)) + 1, name, desc, price, old_price, days, channel)
        )
    await db.commit()

async def add_user(user_id: int, username: str = None, referrer_id: int = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT OR IGNORE INTO users (user_id, username, referrer_id) VALUES (?, ?, ?)',
            (user_id, username, referrer_id)
        )
        await db.commit()

async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
            return await cursor.fetchone()

async def update_balance(user_id: int, amount: float):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE users SET balance = balance + ? WHERE user_id = ?',
            (amount, user_id)
        )
        await db.commit()

async def create_subscription(user_id: int, plan_type: str, duration_days: int):
    start_date = datetime.now()
    end_date = start_date + timedelta(days=duration_days) if duration_days > 0 else None
    
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO subscriptions (user_id, plan_type, start_date, end_date) VALUES (?, ?, ?, ?)',
            (user_id, plan_type, start_date, end_date)
        )
        await db.commit()

async def get_active_subscription(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            'SELECT * FROM subscriptions WHERE user_id = ? AND is_active = 1 ORDER BY id DESC LIMIT 1',
            (user_id,)
        ) as cursor:
            return await cursor.fetchone()

async def get_plans():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM plans WHERE is_active = 1') as cursor:
            return await cursor.fetchall()

async def get_packs():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM packs WHERE is_active = 1') as cursor:
            return await cursor.fetchall()

async def get_pack(pack_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM packs WHERE id = ?', (pack_id,)) as cursor:
            return await cursor.fetchone()

async def add_pack_purchase(user_id: int, pack_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO pack_purchases (user_id, pack_id) VALUES (?, ?)',
            (user_id, pack_id)
        )
        await db.commit()

async def get_referral_stats(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            'SELECT COUNT(*) as count FROM users WHERE referrer_id = ?',
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0

async def create_withdrawal(user_id: int, amount: float):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO withdrawals (user_id, amount) VALUES (?, ?)',
            (user_id, amount)
        )
        await db.commit()

async def get_expiring_subscriptions(days_before: int = 3):
    target_date = datetime.now() + timedelta(days=days_before)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            '''SELECT * FROM subscriptions 
               WHERE is_active = 1 
               AND end_date IS NOT NULL 
               AND date(end_date) = date(?)''',
            (target_date,)
        ) as cursor:
            return await cursor.fetchall()

async def deactivate_expired_subscriptions():
    now = datetime.now()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE subscriptions SET is_active = 0 WHERE end_date < ? AND is_active = 1',
            (now,)
        )
        await db.commit()

async def add_user(user_id: int, username: str = None, referrer_id: int = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT OR IGNORE INTO users (user_id, username, referrer_id) VALUES (?, ?, ?)',
            (user_id, username, referrer_id)
        )
        await db.commit()

async def get_user(user_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def get_all_users() -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM users') as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def update_balance(user_id: int, amount: float):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE users SET balance = balance + ? WHERE user_id = ?',
            (amount, user_id)
        )
        await db.commit()

async def set_balance(user_id: int, amount: float):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE users SET balance = ? WHERE user_id = ?',
            (amount, user_id)
        )
        await db.commit()

async def create_subscription(user_id: int, plan_id: int, plan_type: str, duration_days: int, channel_id: str):
    start_date = datetime.now()
    end_date = start_date + timedelta(days=duration_days) if duration_days > 0 else None
    
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO subscriptions (user_id, plan_id, plan_type, start_date, end_date, channel_id) VALUES (?, ?, ?, ?, ?, ?)',
            (user_id, plan_id, plan_type, start_date, end_date, channel_id)
        )
        await db.commit()

async def get_active_subscription(user_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            'SELECT * FROM subscriptions WHERE user_id = ? AND is_active = 1 ORDER BY id DESC LIMIT 1',
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def get_all_active_subscriptions() -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM subscriptions WHERE is_active = 1') as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def deactivate_subscription(subscription_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE subscriptions SET is_active = 0 WHERE id = ?',
            (subscription_id,)
        )
        await db.commit()

async def get_plan(plan_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM plans WHERE id = ?', (plan_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def get_plans() -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM plans WHERE is_active = 1') as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def add_plan(name: str, description: str, price: float, old_price: float, duration_days: int, channel_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO plans (name, description, price, old_price, duration_days, channel_id) VALUES (?, ?, ?, ?, ?, ?)',
            (name, description, price, old_price, duration_days, channel_id)
        )
        await db.commit()

async def update_plan(plan_id: int, name: str, description: str, price: float, old_price: float, duration_days: int, channel_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE plans SET name = ?, description = ?, price = ?, old_price = ?, duration_days = ?, channel_id = ? WHERE id = ?',
            (name, description, price, old_price, duration_days, channel_id, plan_id)
        )
        await db.commit()

async def delete_plan(plan_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('UPDATE plans SET is_active = 0 WHERE id = ?', (plan_id,))
        await db.commit()

async def get_packs() -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM packs WHERE is_active = 1') as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def get_pack(pack_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM packs WHERE id = ?', (pack_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def add_pack(name: str, price: float, channel_id: str, preview_link: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            'INSERT INTO packs (name, price, channel_id, preview_link) VALUES (?, ?, ?, ?)',
            (name, price, channel_id, preview_link)
        )
        await db.commit()
        return cursor.lastrowid

async def update_pack(pack_id: int, name: str, price: float, channel_id: str, preview_link: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE packs SET name = ?, price = ?, channel_id = ?, preview_link = ? WHERE id = ?',
            (name, price, channel_id, preview_link, pack_id)
        )
        await db.commit()

async def delete_pack(pack_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('UPDATE packs SET is_active = 0 WHERE id = ?', (pack_id,))
        await db.commit()

async def add_pack_purchase(user_id: int, pack_id: int, channel_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO pack_purchases (user_id, pack_id, channel_id) VALUES (?, ?, ?)',
            (user_id, pack_id, channel_id)
        )
        await db.commit()

async def has_pack_access(user_id: int, pack_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            'SELECT COUNT(*) FROM pack_purchases WHERE user_id = ? AND pack_id = ?',
            (user_id, pack_id)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] > 0

async def get_user_packs(user_id: int) -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            '''SELECT p.* FROM packs p 
               JOIN pack_purchases pp ON p.id = pp.pack_id 
               WHERE pp.user_id = ?''',
            (user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def create_payment(user_id: int, amount: float, payment_method: str, payment_type: str, item_id: str, payment_id: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO payments (user_id, amount, payment_method, payment_type, item_id, payment_id) VALUES (?, ?, ?, ?, ?, ?)',
            (user_id, amount, payment_method, payment_type, item_id, payment_id)
        )
        await db.commit()

async def update_payment_status(payment_id: str, status: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE payments SET status = ? WHERE payment_id = ?',
            (status, payment_id)
        )
        await db.commit()

async def get_referral_stats(user_id: int) -> Dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            'SELECT COUNT(*) as count FROM users WHERE referrer_id = ?',
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            ref_count = row[0] if row else 0
        
        async with db.execute(
            '''SELECT COUNT(*) as paid_count FROM users u
               JOIN payments p ON u.user_id = p.user_id
               WHERE u.referrer_id = ? AND p.status = "completed"
               GROUP BY u.user_id''',
            (user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            paid_count = len(rows)
        
        return {'total': ref_count, 'paid': paid_count}

async def get_user_referrals(user_id: int) -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            'SELECT user_id, username, created_at FROM users WHERE referrer_id = ?',
            (user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def create_withdrawal(user_id: int, amount: float):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO withdrawals (user_id, amount) VALUES (?, ?)',
            (user_id, amount)
        )
        await db.commit()

async def get_pending_withdrawals() -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            'SELECT * FROM withdrawals WHERE status = "pending" ORDER BY created_at DESC'
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def get_withdrawal(withdrawal_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM withdrawals WHERE id = ?', (withdrawal_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def approve_withdrawal(withdrawal_id: int, admin_note: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE withdrawals SET status = "approved", processed_at = ?, admin_note = ? WHERE id = ?',
            (datetime.now(), admin_note, withdrawal_id)
        )
        await db.commit()

async def reject_withdrawal(withdrawal_id: int, admin_note: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        withdrawal = await get_withdrawal(withdrawal_id)
        if withdrawal:
            await update_balance(withdrawal['user_id'], withdrawal['amount'])
        
        await db.execute(
            'UPDATE withdrawals SET status = "rejected", processed_at = ?, admin_note = ? WHERE id = ?',
            (datetime.now(), admin_note, withdrawal_id)
        )
        await db.commit()

async def get_expiring_subscriptions(days_before: int = 3) -> List[Dict]:
    target_date = datetime.now() + timedelta(days=days_before)
    target_date_str = target_date.strftime('%Y-%m-%d')
    
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            '''SELECT s.*, u.notified_expiry FROM subscriptions s
               JOIN users u ON s.user_id = u.user_id
               WHERE s.is_active = 1 
               AND s.end_date IS NOT NULL 
               AND date(s.end_date) = ?
               AND u.notified_expiry = 0''',
            (target_date_str,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def mark_user_notified(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE users SET notified_expiry = 1 WHERE user_id = ?',
            (user_id,)
        )
        await db.commit()

async def reset_expiry_notifications():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('UPDATE users SET notified_expiry = 0')
        await db.commit()

async def deactivate_expired_subscriptions() -> List[Dict]:
    now = datetime.now()
    
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            'SELECT * FROM subscriptions WHERE end_date < ? AND is_active = 1',
            (now,)
        ) as cursor:
            expired = await cursor.fetchall()
            expired_list = [dict(row) for row in expired]
        
        await db.execute(
            'UPDATE subscriptions SET is_active = 0 WHERE end_date < ? AND is_active = 1',
            (now,)
        )
        await db.commit()
        
        return expired_list

async def get_setting(key: str) -> Optional[str]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute('SELECT value FROM settings WHERE key = ?', (key,)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None

async def set_setting(key: str, value: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)',
            (key, value)
        )
        await db.commit()

async def add_channel(channel_id: str, channel_name: str, channel_type: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT OR REPLACE INTO channels (channel_id, channel_name, channel_type) VALUES (?, ?, ?)',
            (channel_id, channel_name, channel_type)
        )
        await db.commit()

async def get_channels() -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM channels WHERE is_active = 1') as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

async def delete_channel(channel_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('UPDATE channels SET is_active = 0 WHERE channel_id = ?', (channel_id,))
        await db.commit()

async def save_support_message(user_id: int, message_text: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO support_messages (user_id, message_text) VALUES (?, ?)',
            (user_id, message_text)
        )
        await db.commit()

async def get_statistics() -> Dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute('SELECT COUNT(*) FROM users') as cursor:
            total_users = (await cursor.fetchone())[0]
        
        async with db.execute('SELECT COUNT(*) FROM subscriptions WHERE is_active = 1') as cursor:
            active_subs = (await cursor.fetchone())[0]
        
        async with db.execute('SELECT SUM(amount) FROM payments WHERE status = "completed"') as cursor:
            result = await cursor.fetchone()
            total_revenue = result[0] if result[0] else 0
        
        async with db.execute('SELECT COUNT(*) FROM payments WHERE status = "completed"') as cursor:
            total_payments = (await cursor.fetchone())[0]
        
        async with db.execute('SELECT COUNT(*) FROM pack_purchases') as cursor:
            total_pack_purchases = (await cursor.fetchone())[0]
        
        async with db.execute('SELECT SUM(amount) FROM withdrawals WHERE status = "approved"') as cursor:
            result = await cursor.fetchone()
            total_withdrawals = result[0] if result[0] else 0
        
        async with db.execute('SELECT COUNT(*) FROM withdrawals WHERE status = "pending"') as cursor:
            pending_withdrawals = (await cursor.fetchone())[0]
        
        return {
            'total_users': total_users,
            'active_subscriptions': active_subs,
            'total_revenue': total_revenue,
            'total_payments': total_payments,
            'total_pack_purchases': total_pack_purchases,
            'total_withdrawals': total_withdrawals,
            'pending_withdrawals': pending_withdrawals
        }
