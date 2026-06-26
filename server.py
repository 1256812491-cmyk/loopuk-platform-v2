from __future__ import annotations

import json
import math
import re
import sqlite3
import hashlib
import hmac
import os
import secrets
import threading
import time
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlparse
from storage import create_storage
from mailer import create_mailer


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "loopuk.db"
STORAGE = create_storage(ROOT)
MAILER = create_mailer(ROOT)
SERVER_HOST = os.getenv("LOOPUK_HOST", "127.0.0.1")
SERVER_PORT = int(os.getenv("LOOPUK_PORT", "4173"))
PUBLIC_BASE_URL = os.getenv("LOOPUK_PUBLIC_BASE_URL", f"http://{SERVER_HOST}:{SERVER_PORT}").rstrip("/")
REMINDER_INTERVAL_SECONDS = int(os.getenv("LOOPUK_REMINDER_INTERVAL_SECONDS", "7200"))
VALID_CITIES = {
    "伦敦", "曼彻斯特", "利兹", "爱丁堡", "伯明翰", "格拉斯哥", "布里斯托",
    "谢菲尔德", "诺丁汉", "利物浦", "纽卡斯尔", "牛津", "剑桥", "南安普顿",
    "埃克塞特", "约克", "考文垂", "卡迪夫", "贝尔法斯特",
}
LOGIN_MAX_FAILURES = 4
LOGIN_LOCK_HOURS = 3


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 5000")
        conn.execute("PRAGMA journal_mode = DELETE")
        return conn
    except Exception:
        conn.close()
        raise


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 180_000)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split(":", 1)
        candidate = hash_password(password, bytes.fromhex(salt_hex)).split(":", 1)[1]
        return hmac.compare_digest(candidate, digest_hex)
    except (ValueError, AttributeError):
        return False


def password_error(password: str) -> str | None:
    if len(password) < 10:
        return "密码至少需要 10 个字符"
    if len(password) > 128:
        return "密码不能超过 128 个字符"
    if any(character.isspace() for character in password):
        return "密码不能包含空格"
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "密码必须同时包含字母和数字"
    return None


def send_logged_email(
    conn: sqlite3.Connection,
    *,
    user_id: int | None,
    email_type: str,
    recipient: str,
    subject: str,
    text: str,
    html: str | None = None,
) -> dict:
    try:
        result = MAILER.send(recipient, subject, text, html)
        status = result["status"]
        detail = json.dumps(result, ensure_ascii=False)
    except Exception as exc:
        status = "failed"
        detail = str(exc)
    conn.execute(
        """INSERT INTO email_delivery_log(user_id, email_type, recipient, subject, status, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (user_id, email_type, recipient, subject, status, detail, now()),
    )
    if status == "failed":
        raise RuntimeError(f"邮件发送失败：{detail}")
    return {"status": status, "detail": detail}


def run_unread_email_reminders() -> dict:
    with connect() as conn:
        recipients = conn.execute(
            """SELECT u.id, u.email, u.display_name, COUNT(m.id) AS unread_count,
            COUNT(DISTINCT m.conversation_id) AS conversation_count, MAX(m.id) AS newest_message_id
            FROM users u
            JOIN conversations c ON c.buyer_id = u.id OR c.seller_id = u.id
            JOIN messages m ON m.conversation_id = c.id AND m.sender_id != u.id AND m.read_at IS NULL
                AND m.id > u.last_unread_email_message_id
            WHERE u.unread_email_notifications_enabled = 1
            GROUP BY u.id, u.email, u.display_name, u.last_unread_email_message_id"""
        ).fetchall()
        sent = 0
        failed = 0
        skipped = 0
        cutoff = (
            datetime.now(timezone.utc) - timedelta(seconds=max(60, REMINDER_INTERVAL_SECONDS - 60))
        ).isoformat(timespec="seconds")
        for recipient in recipients:
            recently_sent = conn.execute(
                """SELECT 1 FROM email_delivery_log
                WHERE user_id = ? AND email_type = 'unread_messages' AND status != 'failed' AND created_at > ?
                LIMIT 1""",
                (recipient["id"], cutoff),
            ).fetchone()
            if recently_sent:
                skipped += 1
                continue
            count = recipient["unread_count"]
            conversations = recipient["conversation_count"]
            subject = f"LoopUK：你有 {count} 条未读消息"
            text = (
                f"{recipient['display_name']}，你好！\n\n"
                f"你在 LoopUK 有 {count} 条未读消息，来自 {conversations} 个对话。\n"
                f"打开 LoopUK 查看：{PUBLIC_BASE_URL}\n\n"
                "你可以在个人中心的资料与认证页面关闭此类邮件提醒。"
            )
            html = (
                f"<h2>你有 {count} 条未读消息</h2>"
                f"<p>来自 {conversations} 个对话。及时回复，更容易完成交易。</p>"
                f'<p><a href="{PUBLIC_BASE_URL}">打开 LoopUK 查看消息</a></p>'
                "<p style='color:#777;font-size:12px'>你可以在个人设置中关闭未读消息邮件提醒。</p>"
            )
            try:
                send_logged_email(
                    conn,
                    user_id=recipient["id"],
                    email_type="unread_messages",
                    recipient=recipient["email"],
                    subject=subject,
                    text=text,
                    html=html,
                )
                conn.execute(
                    "UPDATE users SET last_unread_email_message_id = ? WHERE id = ?",
                    (recipient["newest_message_id"], recipient["id"]),
                )
                sent += 1
            except RuntimeError:
                failed += 1
        return {"eligible": len(recipients), "sent": sent, "failed": failed, "skipped_recent": skipped}


def reminder_worker() -> None:
    if REMINDER_INTERVAL_SECONDS <= 0:
        return
    while True:
        time.sleep(REMINDER_INTERVAL_SECONDS)
        try:
            result = run_unread_email_reminders()
            print(f"Unread email reminder check complete: {result}")
        except Exception as exc:
            print(f"Unread email reminder check failed: {exc}")


def ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def initialise_database() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    try:
        initialise_database_once()
    except sqlite3.DatabaseError as exc:
        message = str(exc).lower()
        if "malformed" not in message and "not a database" not in message:
            raise
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        corrupt_backup = DATA_DIR / f"loopuk-corrupt-{timestamp}.db"
        if DB_PATH.exists():
            DB_PATH.replace(corrupt_backup)
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(f"{DB_PATH}{suffix}")
            if sidecar.exists():
                sidecar.unlink()
        print(f"Damaged database backed up to {corrupt_backup.name}; creating a fresh database.")
        initialise_database_once()


def initialise_database_once() -> None:
    with connect() as conn:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise sqlite3.DatabaseError(f"database disk image is malformed: {integrity}")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                school TEXT NOT NULL,
                city TEXT NOT NULL,
                avatar TEXT NOT NULL,
                avatar_url TEXT,
                verified INTEGER NOT NULL DEFAULT 0,
                bio TEXT NOT NULL DEFAULT '',
                response_rate INTEGER NOT NULL DEFAULT 100,
                password_hash TEXT NOT NULL DEFAULT '',
                school_email TEXT,
                failed_login_attempts INTEGER NOT NULL DEFAULT 0,
                login_locked_until TEXT,
                unread_email_notifications_enabled INTEGER NOT NULL DEFAULT 1,
                last_unread_email_message_id INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                seller_id INTEGER NOT NULL REFERENCES users(id),
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                price REAL NOT NULL CHECK(price >= 0),
                original_price REAL CHECK(original_price IS NULL OR original_price >= 0),
                sale_type TEXT NOT NULL DEFAULT 'standard',
                deposit_required INTEGER NOT NULL DEFAULT 0,
                deposit_amount REAL CHECK(deposit_amount IS NULL OR deposit_amount >= 0),
                category TEXT NOT NULL,
                city TEXT NOT NULL,
                condition_label TEXT NOT NULL,
                emoji TEXT NOT NULL DEFAULT '📦',
                color TEXT NOT NULL DEFAULT '#f0e5c8',
                status TEXT NOT NULL DEFAULT 'active',
                view_count INTEGER NOT NULL DEFAULT 0,
                favorite_count INTEGER NOT NULL DEFAULT 0,
                image_url TEXT,
                transaction_method TEXT NOT NULL DEFAULT 'either',
                sold_at TEXT,
                cleared_at TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS product_status_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL REFERENCES products(id),
                actor_id INTEGER NOT NULL REFERENCES users(id),
                from_status TEXT,
                to_status TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS product_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL REFERENCES products(id),
                image_url TEXT NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS favorites (
                user_id INTEGER NOT NULL REFERENCES users(id),
                product_id INTEGER NOT NULL REFERENCES products(id),
                created_at TEXT NOT NULL,
                PRIMARY KEY(user_id, product_id)
            );

            CREATE TABLE IF NOT EXISTS product_views (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                product_id INTEGER NOT NULL REFERENCES products(id),
                viewed_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL REFERENCES products(id),
                buyer_id INTEGER NOT NULL REFERENCES users(id),
                seller_id INTEGER NOT NULL REFERENCES users(id),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(product_id, buyer_id, seller_id)
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL REFERENCES conversations(id),
                sender_id INTEGER NOT NULL REFERENCES users(id),
                body TEXT NOT NULL,
                message_type TEXT NOT NULL DEFAULT 'text',
                created_at TEXT NOT NULL,
                read_at TEXT
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                type TEXT NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS search_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                query TEXT NOT NULL,
                result_count INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL REFERENCES products(id),
                user_id INTEGER NOT NULL REFERENCES users(id),
                body TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS school_verifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                school_email TEXT NOT NULL UNIQUE,
                school_name TEXT NOT NULL,
                code_hash TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                verified_at TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS password_resets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                email TEXT NOT NULL,
                code_hash TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used_at TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                category TEXT NOT NULL,
                body TEXT NOT NULL,
                contact_email TEXT,
                status TEXT NOT NULL DEFAULT 'new',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS email_delivery_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                email_type TEXT NOT NULL,
                recipient TEXT NOT NULL,
                subject TEXT NOT NULL,
                status TEXT NOT NULL,
                detail TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS follows (
                follower_id INTEGER NOT NULL REFERENCES users(id),
                following_id INTEGER NOT NULL REFERENCES users(id),
                created_at TEXT NOT NULL,
                PRIMARY KEY(follower_id, following_id),
                CHECK(follower_id != following_id)
            );

            CREATE TABLE IF NOT EXISTS intention_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL REFERENCES products(id),
                buyer_id INTEGER NOT NULL REFERENCES users(id),
                seller_id INTEGER NOT NULL REFERENCES users(id),
                status TEXT NOT NULL DEFAULT 'interested',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(product_id, buyer_id, seller_id)
            );

            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL REFERENCES intention_orders(id),
                reviewer_id INTEGER NOT NULL REFERENCES users(id),
                reviewee_id INTEGER NOT NULL REFERENCES users(id),
                reviewer_role TEXT NOT NULL,
                rating TEXT NOT NULL DEFAULT 'good',
                tags TEXT NOT NULL DEFAULT '',
                body TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(order_id, reviewer_id)
            );

            CREATE INDEX IF NOT EXISTS idx_products_status_created ON products(status, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_products_category_city ON products(category, city);
            CREATE INDEX IF NOT EXISTS idx_product_status_history_product
            ON product_status_history(product_id, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_product_images_product ON product_images(product_id, sort_order);
            CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_views_user ON product_views(user_id, viewed_at DESC);
            CREATE INDEX IF NOT EXISTS idx_comments_product ON comments(product_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_orders_buyer ON intention_orders(buyer_id, updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_orders_seller ON intention_orders(seller_id, updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_reviews_reviewee ON reviews(reviewee_id, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_password_resets_user ON password_resets(user_id, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_feedback_status ON feedback(status, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_email_delivery_user ON email_delivery_log(user_id, created_at DESC);
            """
        )
        ensure_column(conn, "users", "password_hash", "TEXT NOT NULL DEFAULT ''")
        ensure_column(conn, "users", "avatar_url", "TEXT")
        ensure_column(conn, "users", "school_email", "TEXT")
        ensure_column(conn, "users", "failed_login_attempts", "INTEGER NOT NULL DEFAULT 0")
        ensure_column(conn, "users", "login_locked_until", "TEXT")
        ensure_column(conn, "users", "unread_email_notifications_enabled", "INTEGER NOT NULL DEFAULT 1")
        ensure_column(conn, "users", "last_unread_email_message_id", "INTEGER NOT NULL DEFAULT 0")
        ensure_column(conn, "products", "image_url", "TEXT")
        ensure_column(conn, "products", "original_price", "REAL")
        ensure_column(conn, "products", "sale_type", "TEXT NOT NULL DEFAULT 'standard'")
        ensure_column(conn, "products", "deposit_required", "INTEGER NOT NULL DEFAULT 0")
        ensure_column(conn, "products", "deposit_amount", "REAL")
        ensure_column(conn, "products", "transaction_method", "TEXT NOT NULL DEFAULT 'either'")
        ensure_column(conn, "products", "sold_at", "TEXT")
        ensure_column(conn, "products", "cleared_at", "TEXT")
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_school_email_unique "
            "ON users(school_email) WHERE school_email IS NOT NULL"
        )
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            seed_database(conn)
        demo_hash = hash_password("demo1234")
        conn.execute("UPDATE users SET password_hash = ? WHERE password_hash = ''", (demo_hash,))
        conn.execute(
            "UPDATE users SET school_email = email WHERE verified = 1 AND school_email IS NULL AND email LIKE '%.ac.uk'"
        )
        if conn.execute("SELECT COUNT(*) FROM comments").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO comments(product_id, user_id, body, created_at) VALUES (?, ?, ?, ?)",
                [
                    (2, 3, "这个价格很不错，曼大附近通勤很方便。", now()),
                    (2, 5, "请问车架大概适合多高的人？", now()),
                    (6, 2, "配件齐全的话这个价很香。", now()),
                ],
            )
        if conn.execute("SELECT COUNT(*) FROM follows").fetchone()[0] == 0:
            conn.executemany(
                "INSERT OR IGNORE INTO follows(follower_id, following_id, created_at) VALUES (?, ?, ?)",
                [(1, 2, now()), (1, 3, now()), (4, 1, now()), (5, 2, now())],
            )
        if conn.execute("SELECT COUNT(*) FROM intention_orders").fetchone()[0] == 0:
            order_one = conn.execute(
                """INSERT INTO intention_orders(product_id, buyer_id, seller_id, status, created_at, updated_at)
                VALUES (2, 1, 2, 'completed', ?, ?)""",
                (now(), now()),
            ).lastrowid
            order_two = conn.execute(
                """INSERT INTO intention_orders(product_id, buyer_id, seller_id, status, created_at, updated_at)
                VALUES (3, 1, 3, 'completed', ?, ?)""",
                (now(), now()),
            ).lastrowid
            conn.executemany(
                """INSERT INTO reviews(order_id, reviewer_id, reviewee_id, reviewer_role, rating, tags, body, created_at)
                VALUES (?, ?, ?, ?, 'good', ?, ?, ?)""",
                [
                    (order_one, 1, 2, "buyer", "沟通愉快,描述真实,回复及时", "自行车状态和描述一致，约面交很顺利。", now()),
                    (order_one, 2, 1, "seller", "沟通愉快,确认爽快", "确认很快，沟通高效，推荐。", now()),
                    (order_two, 1, 3, "buyer", "发货快,沟通愉快", "教材整理得很好，感谢分享笔记。", now()),
                ],
            )


def seed_database(conn: sqlite3.Connection) -> None:
    created = now()
    users = [
        ("rui", "芮同学", "rui@ucl.ac.uk", "UCL", "伦敦", "芮", 1, "正在伦敦认真生活，也认真断舍离。", 98),
        ("leo", "Leo", "leo@manchester.ac.uk", "曼彻斯特大学", "曼彻斯特", "L", 1, "毕业清仓，支持校内面交。", 96),
        ("mia", "Mia", "mia@leeds.ac.uk", "利兹大学", "利兹", "M", 1, "商学院在读，教材和家居为主。", 99),
        ("yuki", "Yuki", "yuki@kcl.ac.uk", "KCL", "伦敦", "Y", 1, "Euston / King's Cross 附近可面交。", 94),
        ("alex", "Alex", "alex@ed.ac.uk", "爱丁堡大学", "爱丁堡", "A", 1, "数码爱好者，描述真实。", 97),
        ("annie", "Annie", "annie@bham.ac.uk", "伯明翰大学", "伯明翰", "安", 1, "搬家清仓，整套优先。", 91),
    ]
    conn.executemany(
        """INSERT INTO users
        (username, display_name, email, school, city, avatar, verified, bio, response_rate, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [(*user, created) for user in users],
    )

    products = [
        (4, "宜家简约落地灯", "九成新，灯泡一起送，Euston附近自取。", 8, "家具家居", "伦敦", "九成新", "💡", "#e9e1d0", 37, 8),
        (2, "通勤公路自行车", "骑了一年，刹车灵敏，毕业出。曼大南校区可试骑。", 65, "自行车", "曼彻斯特", "正常使用痕迹", "🚲", "#dce9e1", 102, 15),
        (3, "Marketing 教材套装", "三本打包，部分重点有标记，适合商科新生。", 12, "教材书籍", "利兹", "八成新", "📚", "#efe1d8", 29, 5),
        (5, "复古拍立得相机", "功能正常，附送两盒相纸，可小刀。", 42, "数码电器", "爱丁堡", "九成新", "📷", "#d8e2e9", 71, 12),
        (6, "厨房毕业清仓整套", "锅、餐具、砧板等，整套优先，拎包可用。", 15, "厨房用品", "伯明翰", "正常使用痕迹", "🍳", "#eee5cf", 43, 9),
        (4, "戴森吹风机 HD07", "使用半年，配件包装齐全，伦敦面交。", 145, "数码电器", "伦敦", "九成新", "🌬️", "#e3dae8", 184, 31),
        (2, "宿舍折叠晾衣架", "轻便好收纳，可送到学校附近。", 5, "家具家居", "曼彻斯特", "八成新", "👕", "#dbe9e8", 18, 2),
        (4, "Muji 懒人沙发", "奶油色，干净无污渍，仅限自取。", 28, "家具家居", "伦敦", "九成新", "🛋️", "#eadfd4", 88, 20),
        (5, "雅思备考资料全套", "剑雅 12-18，附手写笔记。", 10, "教材书籍", "爱丁堡", "有笔记", "📝", "#e8e3d4", 52, 7),
        (3, "显示器 24寸 1080P", "居家写论文神器，HDMI线一起送。", 48, "数码电器", "利兹", "九成新", "🖥️", "#dce4e8", 119, 16),
        (4, "羊毛大衣 奶茶色", "S码，只穿过两次，状态很好。", 22, "美妆穿搭", "伦敦", "近全新", "🧥", "#e9ddd2", 64, 11),
        (6, "搬家纸箱 10个", "结实可重复使用，打包带一起送。", 6, "其他", "伯明翰", "可重复使用", "📦", "#e9e1cc", 22, 3),
        (5, "机械键盘 87键", "青轴，支持蓝牙和有线，适合宿舍桌面。", 32, "数码电器", "爱丁堡", "九成新", "⌨️", "#dbe2e9", 75, 14),
        (3, "毕业搬家床品套装", "被子、枕头和收纳袋，已清洗。", 14, "家具家居", "利兹", "已清洁", "🛏️", "#eee4da", 41, 6),
        (2, "足球鞋 UK 8", "人工草使用约十次，无开胶。", 18, "美妆穿搭", "曼彻斯特", "八成新", "👟", "#e4e8dc", 33, 4),
    ]
    for index, product in enumerate(products):
        timestamp = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        conn.execute(
            """INSERT INTO products
            (seller_id, title, description, price, category, city, condition_label, emoji, color,
             view_count, favorite_count, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (*product, timestamp),
        )

    conn.executemany(
        "INSERT INTO favorites(user_id, product_id, created_at) VALUES (?, ?, ?)",
        [(1, 2, created), (1, 6, created), (1, 10, created)],
    )
    conn.executemany(
        "INSERT INTO product_views(user_id, product_id, viewed_at) VALUES (?, ?, ?)",
        [(1, 2, created), (1, 6, created), (1, 10, created), (1, 13, created)],
    )
    cursor = conn.execute(
        """INSERT INTO conversations(product_id, buyer_id, seller_id, created_at, updated_at)
        VALUES (2, 1, 2, ?, ?)""",
        (created, created),
    )
    conversation_id = cursor.lastrowid
    conn.executemany(
        """INSERT INTO messages(conversation_id, sender_id, body, created_at, read_at)
        VALUES (?, ?, ?, ?, ?)""",
        [
            (conversation_id, 1, "你好，自行车还在吗？周五可以在曼大南校区看车吗？", created, created),
            (conversation_id, 2, "还在的，周五下午三点可以。头盔也可以一起送你。", created, None),
        ],
    )
    conn.execute(
        """INSERT INTO notifications(user_id, type, title, body, created_at)
        VALUES (1, 'message', 'Leo 回复了你', '周五下午三点可以，头盔也可以一起送你。', ?)""",
        (created,),
    )


def rows_to_dicts(rows) -> list[dict]:
    return [dict(row) for row in rows]


def product_query(conn: sqlite3.Connection) -> str:
    return """
        SELECT p.*, u.display_name AS seller_name, u.avatar AS seller_avatar,
               u.school, u.verified, u.response_rate, u.avatar_url AS seller_avatar_url,
               EXISTS(SELECT 1 FROM favorites f WHERE f.product_id = p.id AND f.user_id = ?) AS liked
        FROM products p JOIN users u ON u.id = p.seller_id
    """


def recommend_score(product: dict, user: sqlite3.Row, interests: dict[str, int]) -> float:
    score = 0.0
    if product["city"] == user["city"]:
        score += 45
    score += interests.get(product["category"], 0) * 18
    score += math.log1p(product["favorite_count"]) * 5
    score += math.log1p(product["view_count"]) * 2
    if product["seller_id"] == user["id"]:
        score -= 100
    return score


class LoopUKHandler(SimpleHTTPRequestHandler):
    server_version = "LoopUK/0.2"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def translate_path(self, path: str) -> str:
        parsed_path = urlparse(path).path
        if parsed_path.startswith("/media/"):
            relative = parsed_path.removeprefix("/media/").replace("/", os.sep)
            target = (ROOT / "storage" / "objects" / relative).resolve()
            storage_root = (ROOT / "storage" / "objects").resolve()
            if target == storage_root or storage_root in target.parents:
                return str(target)
        return super().translate_path(path)

    def send_json(self, payload, status=HTTPStatus.OK, headers: dict[str, str] | None = None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def session_token(self) -> str | None:
        cookie = SimpleCookie()
        cookie.load(self.headers.get("Cookie", ""))
        return cookie["loopuk_session"].value if "loopuk_session" in cookie else None

    def current_user_id(self, conn: sqlite3.Connection) -> int | None:
        token = self.session_token()
        if not token:
            return None
        session = conn.execute(
            "SELECT user_id FROM sessions WHERE token = ? AND expires_at > ?",
            (token, now()),
        ).fetchone()
        return session["user_id"] if session else None

    def require_user(self, conn: sqlite3.Connection) -> int | None:
        user_id = self.current_user_id(conn)
        if not user_id:
            self.send_json({"error": "请先登录后再继续"}, HTTPStatus.UNAUTHORIZED)
            return None
        return user_id

    def create_session(self, conn: sqlite3.Connection, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO sessions(token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, user_id, now(), expires),
        )
        return token

    def do_GET(self):
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/"):
            return super().do_GET()
        try:
            self.handle_api_get(parsed.path, parse_qs(parsed.query))
        except Exception as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self):
        parsed = urlparse(self.path)
        try:
            self.handle_api_post(parsed.path, self.read_json())
        except ValueError as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except sqlite3.IntegrityError as exc:
            message = "该邮箱已注册" if "users.email" in str(exc) else "数据已存在，请检查后重试"
            self.send_json({"error": message}, HTTPStatus.CONFLICT)
        except Exception as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        with connect() as conn:
            user_id = self.require_user(conn)
            if not user_id:
                return
            favorite_match = re.fullmatch(r"/api/favorites/(\d+)", parsed.path)
            if favorite_match:
                product_id = int(favorite_match.group(1))
                deleted = conn.execute(
                    "DELETE FROM favorites WHERE user_id = ? AND product_id = ?",
                    (user_id, product_id),
                ).rowcount
                if deleted:
                    conn.execute(
                        "UPDATE products SET favorite_count = MAX(0, favorite_count - 1) WHERE id = ?",
                        (product_id,),
                    )
                return self.send_json({"liked": False})
            follow_match = re.fullmatch(r"/api/users/(\d+)/follow", parsed.path)
            if follow_match:
                following_id = int(follow_match.group(1))
                conn.execute(
                    "DELETE FROM follows WHERE follower_id = ? AND following_id = ?",
                    (user_id, following_id),
                )
                return self.send_json({"following": False})
            product_match = re.fullmatch(r"/api/products/(\d+)", parsed.path)
            if product_match:
                product_id = int(product_match.group(1))
                product = conn.execute(
                    "SELECT seller_id, status FROM products WHERE id = ?", (product_id,)
                ).fetchone()
                if not product:
                    return self.send_json({"error": "商品不存在"}, HTTPStatus.NOT_FOUND)
                if product["seller_id"] != user_id:
                    return self.send_json({"error": "只能清除自己发布的商品"}, HTTPStatus.FORBIDDEN)
                if product["status"] != "sold":
                    return self.send_json({"error": "只有已售出的商品可以清除"}, HTTPStatus.BAD_REQUEST)
                timestamp = now()
                conn.execute(
                    "UPDATE products SET status = 'cleared', cleared_at = ? WHERE id = ?",
                    (timestamp, product_id),
                )
                conn.execute(
                    """INSERT INTO product_status_history
                    (product_id, actor_id, from_status, to_status, reason, created_at)
                    VALUES (?, ?, 'sold', 'cleared', 'seller_cleared', ?)""",
                    (product_id, user_id, timestamp),
                )
                return self.send_json({"ok": True, "status": "cleared"})
        self.send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def handle_api_get(self, path: str, params: dict[str, list[str]]):
        with connect() as conn:
            if path == "/api/session":
                user_id = self.current_user_id(conn)
                if not user_id:
                    return self.send_json({"user": None, "unread_messages": 0})
                user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
                unread = conn.execute(
                    """SELECT COUNT(*) FROM messages m JOIN conversations c ON c.id = m.conversation_id
                    WHERE (c.buyer_id = ? OR c.seller_id = ?) AND m.sender_id != ? AND m.read_at IS NULL""",
                    (user_id, user_id, user_id),
                ).fetchone()[0]
                public_user = dict(user)
                for private_field in ("password_hash", "failed_login_attempts", "login_locked_until", "last_unread_email_message_id"):
                    public_user.pop(private_field, None)
                return self.send_json({"user": public_user, "unread_messages": unread})

            if path == "/api/products":
                return self.get_products(conn, params, self.current_user_id(conn))

            match = re.fullmatch(r"/api/products/(\d+)", path)
            if match:
                product_id = int(match.group(1))
                product_row = conn.execute(
                    product_query(conn) + " WHERE p.id = ?",
                    (self.current_user_id(conn) or 0, product_id),
                ).fetchone()
                if not product_row:
                    return self.send_json({"error": "商品不存在"}, HTTPStatus.NOT_FOUND)
                product = dict(product_row)
                viewer_id = self.current_user_id(conn)
                if product["status"] == "cleared":
                    return self.send_json({"error": "商品不存在"}, HTTPStatus.NOT_FOUND)
                product["detail_images"] = [
                    row["image_url"]
                    for row in conn.execute(
                        "SELECT image_url FROM product_images WHERE product_id = ? ORDER BY sort_order, id",
                        (product_id,),
                    ).fetchall()
                ]
                user_id = viewer_id
                if user_id:
                    conn.execute(
                        "INSERT INTO product_views(user_id, product_id, viewed_at) VALUES (?, ?, ?)",
                        (user_id, product_id, now()),
                    )
                conn.execute("UPDATE products SET view_count = view_count + 1 WHERE id = ?", (product_id,))
                return self.send_json(product)

            match = re.fullmatch(r"/api/products/(\d+)/comments", path)
            if match:
                product_id = int(match.group(1))
                rows = conn.execute(
                    """SELECT c.id, c.body, c.created_at, c.user_id,
                    u.display_name, u.avatar, u.avatar_url, u.school, u.verified
                    FROM comments c JOIN users u ON u.id = c.user_id
                    WHERE c.product_id = ? ORDER BY c.id DESC""",
                    (product_id,),
                ).fetchall()
                return self.send_json({"comments": rows_to_dicts(rows), "count": len(rows)})

            match = re.fullmatch(r"/api/users/(\d+)/profile", path)
            if match:
                profile_id = int(match.group(1))
                viewer_id = self.current_user_id(conn) or 0
                user = conn.execute(
                    """SELECT u.id, u.display_name, u.avatar, u.avatar_url, u.school, u.school_email,
                    u.city, u.verified, u.bio, u.response_rate, u.created_at,
                    (SELECT COUNT(*) FROM follows WHERE following_id = u.id) AS follower_count,
                    (SELECT COUNT(*) FROM follows WHERE follower_id = u.id) AS following_count,
                    (SELECT COUNT(*) FROM products WHERE seller_id = u.id AND status = 'active') AS product_count,
                    EXISTS(SELECT 1 FROM follows WHERE follower_id = ? AND following_id = u.id) AS is_following
                    FROM users u WHERE u.id = ?""",
                    (viewer_id, profile_id),
                ).fetchone()
                if not user:
                    return self.send_json({"error": "用户不存在"}, HTTPStatus.NOT_FOUND)
                products = conn.execute(
                    """SELECT p.*, u.display_name AS seller_name, u.avatar AS seller_avatar,
                    u.avatar_url AS seller_avatar_url, u.school, u.verified
                    FROM products p JOIN users u ON u.id = p.seller_id
                    WHERE p.seller_id = ? AND p.status = 'active' ORDER BY p.id DESC""",
                    (profile_id,),
                ).fetchall()
                reviews = conn.execute(
                    """SELECT r.*, u.display_name AS reviewer_name, u.avatar AS reviewer_avatar,
                    u.avatar_url AS reviewer_avatar_url
                    FROM reviews r JOIN users u ON u.id = r.reviewer_id
                    WHERE r.reviewee_id = ? ORDER BY r.id DESC""",
                    (profile_id,),
                ).fetchall()
                review_dicts = rows_to_dicts(reviews)
                tag_counts: dict[str, int] = {}
                for review in review_dicts:
                    for tag in filter(None, review["tags"].split(",")):
                        tag_counts[tag] = tag_counts.get(tag, 0) + 1
                return self.send_json(
                    {
                        "user": dict(user),
                        "products": rows_to_dicts(products),
                        "reviews": review_dicts,
                        "review_summary": {
                            "total": len(review_dicts),
                            "good": sum(1 for review in review_dicts if review["rating"] == "good"),
                            "from_buyers": sum(1 for review in review_dicts if review["reviewer_role"] == "buyer"),
                            "from_sellers": sum(1 for review in review_dicts if review["reviewer_role"] == "seller"),
                            "tags": tag_counts,
                        },
                    }
                )

            if path == "/api/account/summary":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                counts = {
                    "listings": conn.execute(
                        "SELECT COUNT(*) FROM products WHERE seller_id = ? AND status IN ('active', 'sold')",
                        (user_id,),
                    ).fetchone()[0],
                    "favorites": conn.execute(
                        """SELECT COUNT(*) FROM favorites f JOIN products p ON p.id = f.product_id
                        WHERE f.user_id = ? AND p.status != 'cleared'""",
                        (user_id,),
                    ).fetchone()[0],
                    "followers": conn.execute(
                        "SELECT COUNT(*) FROM follows WHERE following_id = ?", (user_id,)
                    ).fetchone()[0],
                    "following": conn.execute(
                        "SELECT COUNT(*) FROM follows WHERE follower_id = ?", (user_id,)
                    ).fetchone()[0],
                }
                return self.send_json({"counts": counts})

            if path == "/api/account/items":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                item_type = params.get("type", ["favorites"])[0]
                if item_type == "listings":
                    rows = conn.execute(
                        """SELECT p.*, u.display_name AS seller_name, u.avatar AS seller_avatar
                        FROM products p JOIN users u ON u.id = p.seller_id
                        WHERE p.seller_id = ? AND p.status IN ('active', 'sold')
                        ORDER BY CASE p.status WHEN 'active' THEN 0 ELSE 1 END, p.id DESC""",
                        (user_id,),
                    ).fetchall()
                elif item_type == "favorites":
                    rows = conn.execute(
                        """SELECT p.*, u.display_name AS seller_name, u.avatar AS seller_avatar
                        FROM favorites f JOIN products p ON p.id = f.product_id
                        JOIN users u ON u.id = p.seller_id
                        WHERE f.user_id = ? AND p.status != 'cleared' ORDER BY f.created_at DESC""",
                        (user_id,),
                    ).fetchall()
                else:
                    return self.send_json({"error": "不支持的清单类型"}, HTTPStatus.BAD_REQUEST)
                return self.send_json({"items": rows_to_dicts(rows), "type": item_type})

            if path == "/api/search/suggestions":
                query = params.get("q", [""])[0].strip()
                if not query:
                    return self.send_json({"suggestions": ["毕业清仓", "自行车", "显示器", "宜家", "教材"]})
                rows = conn.execute(
                    """SELECT title FROM products WHERE status = 'active' AND
                    (title LIKE ? OR description LIKE ? OR category LIKE ?)
                    ORDER BY favorite_count DESC LIMIT 6""",
                    (f"%{query}%", f"%{query}%", f"%{query}%"),
                ).fetchall()
                return self.send_json({"suggestions": [row["title"] for row in rows]})

            if path == "/api/conversations":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                rows = conn.execute(
                    """
                    SELECT c.id, c.updated_at, p.id AS product_id, p.title AS product_title,
                           p.price, p.emoji, p.status,
                           CASE WHEN c.buyer_id = ? THEN seller.display_name ELSE buyer.display_name END AS other_name,
                           CASE WHEN c.buyer_id = ? THEN seller.avatar ELSE buyer.avatar END AS other_avatar,
                           (SELECT body FROM messages WHERE conversation_id = c.id ORDER BY id DESC LIMIT 1) AS last_message,
                           (SELECT COUNT(*) FROM messages WHERE conversation_id = c.id AND sender_id != ? AND read_at IS NULL) AS unread
                    FROM conversations c
                    JOIN products p ON p.id = c.product_id
                    JOIN users buyer ON buyer.id = c.buyer_id
                    JOIN users seller ON seller.id = c.seller_id
                    WHERE c.buyer_id = ? OR c.seller_id = ?
                    ORDER BY c.updated_at DESC
                    """,
                    (user_id, user_id, user_id, user_id, user_id),
                ).fetchall()
                return self.send_json({"conversations": rows_to_dicts(rows)})

            match = re.fullmatch(r"/api/conversations/(\d+)/messages", path)
            if match:
                conversation_id = int(match.group(1))
                user_id = self.require_user(conn)
                if not user_id:
                    return
                member = conn.execute(
                    "SELECT 1 FROM conversations WHERE id = ? AND (buyer_id = ? OR seller_id = ?)",
                    (conversation_id, user_id, user_id),
                ).fetchone()
                if not member:
                    return self.send_json({"error": "无权查看此会话"}, HTTPStatus.FORBIDDEN)
                conn.execute(
                    "UPDATE messages SET read_at = ? WHERE conversation_id = ? AND sender_id != ? AND read_at IS NULL",
                    (now(), conversation_id, user_id),
                )
                rows = conn.execute(
                    """SELECT m.*, u.display_name AS sender_name, u.avatar AS sender_avatar
                    FROM messages m JOIN users u ON u.id = m.sender_id
                    WHERE m.conversation_id = ? ORDER BY m.id""",
                    (conversation_id,),
                ).fetchall()
                return self.send_json({"messages": rows_to_dicts(rows)})

            if path == "/api/notifications":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                rows = conn.execute(
                    "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 20",
                    (user_id,),
                ).fetchall()
                return self.send_json({"notifications": rows_to_dicts(rows)})

        self.send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def get_products(self, conn: sqlite3.Connection, params: dict[str, list[str]], user_id: int | None):
        query = params.get("q", [""])[0].strip()
        category = params.get("category", ["全部"])[0]
        city = params.get("city", ["全部"])[0]
        sort = params.get("sort", ["recommended"])[0]
        sql = product_query(conn) + " WHERE p.status = 'active'"
        values: list = [user_id or 0]
        if category != "全部":
            sql += " AND p.category = ?"
            values.append(category)
        if city != "全部":
            sql += " AND p.city = ?"
            values.append(city)
        if query:
            sql += """ AND (p.title LIKE ? OR p.description LIKE ? OR p.category LIKE ?
                      OR p.city LIKE ? OR u.school LIKE ?)"""
            values.extend([f"%{query}%"] * 5)
        rows = rows_to_dicts(conn.execute(sql, values).fetchall())

        if query:
            lowered = query.lower()
            rows.sort(
                key=lambda p: (
                    lowered in p["title"].lower(),
                    lowered in p["category"].lower(),
                    p["favorite_count"],
                ),
                reverse=True,
            )
            if user_id:
                conn.execute(
                    "INSERT INTO search_events(user_id, query, result_count, created_at) VALUES (?, ?, ?, ?)",
                    (user_id, query, len(rows), now()),
                )
        elif sort == "price":
            rows.sort(key=lambda p: p["price"])
        elif sort == "latest":
            rows.sort(key=lambda p: p["id"], reverse=True)
        elif sort == "popular":
            rows.sort(key=lambda p: (p["favorite_count"], p["view_count"]), reverse=True)
        elif user_id:
            user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            interest_rows = conn.execute(
                """SELECT p.category, COUNT(*) AS weight FROM product_views v
                JOIN products p ON p.id = v.product_id WHERE v.user_id = ? GROUP BY p.category
                UNION ALL
                SELECT p.category, COUNT(*) * 2 AS weight FROM favorites f
                JOIN products p ON p.id = f.product_id WHERE f.user_id = ? GROUP BY p.category""",
                (user_id, user_id),
            ).fetchall()
            interests: dict[str, int] = {}
            for row in interest_rows:
                interests[row["category"]] = interests.get(row["category"], 0) + row["weight"]
            for product in rows:
                product["recommendation_score"] = round(recommend_score(product, user, interests), 2)
            rows.sort(key=lambda p: p["recommendation_score"], reverse=True)
        else:
            rows.sort(key=lambda p: (p["favorite_count"], p["view_count"]), reverse=True)

        return self.send_json({"products": rows, "count": len(rows), "query": query})

    def handle_api_post(self, path: str, payload: dict):
        with connect() as conn:
            if path == "/api/auth/register":
                display_name = str(payload.get("display_name", "")).strip()
                email = str(payload.get("email", "")).strip().lower()
                password = str(payload.get("password", ""))
                password_confirm = str(payload.get("password_confirm", ""))
                city = str(payload.get("city", "")).strip()
                if not display_name or not city:
                    return self.send_json({"error": "请填写完整注册信息"}, HTTPStatus.BAD_REQUEST)
                if len(display_name) < 2 or len(display_name) > 30:
                    return self.send_json({"error": "昵称长度需要在 2 至 30 个字符之间"}, HTTPStatus.BAD_REQUEST)
                if city not in VALID_CITIES:
                    return self.send_json({"error": "请选择有效的常用城市"}, HTTPStatus.BAD_REQUEST)
                if len(email) > 254:
                    return self.send_json({"error": "邮箱地址过长"}, HTTPStatus.BAD_REQUEST)
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                    return self.send_json({"error": "请输入有效邮箱地址"}, HTTPStatus.BAD_REQUEST)
                if password != password_confirm:
                    return self.send_json({"error": "两次输入的密码不一致"}, HTTPStatus.BAD_REQUEST)
                validation_error = password_error(password)
                if validation_error:
                    return self.send_json({"error": validation_error}, HTTPStatus.BAD_REQUEST)
                username_base = re.sub(r"[^a-z0-9_]", "", email.split("@")[0]) or "student"
                username = username_base
                suffix = 1
                while conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
                    suffix += 1
                    username = f"{username_base}{suffix}"
                cursor = conn.execute(
                    """INSERT INTO users
                    (username, display_name, email, school, city, avatar, verified, bio, response_rate, password_hash, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, 0, ?, 100, ?, ?)""",
                    (username, display_name, email, "未认证学校", city, display_name[0], "刚加入 LoopUK。", hash_password(password), now()),
                )
                token = self.create_session(conn, cursor.lastrowid)
                return self.send_json(
                    {"ok": True},
                    HTTPStatus.CREATED,
                    {"Set-Cookie": f"loopuk_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000"},
                )

            if path == "/api/auth/login":
                email = str(payload.get("email", "")).strip().lower()
                password = str(payload.get("password", ""))
                user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
                timestamp = now()
                if user and user["login_locked_until"] and user["login_locked_until"] > timestamp:
                    locked_until = datetime.fromisoformat(user["login_locked_until"])
                    remaining_seconds = max(1, math.ceil((locked_until - datetime.now(timezone.utc)).total_seconds()))
                    return self.send_json(
                        {
                            "error": f"密码连续输错 4 次，账号已暂时锁定。请等待约 {math.ceil(remaining_seconds / 3600)} 小时，或通过邮箱找回密码解锁。",
                            "locked_until": user["login_locked_until"],
                            "retry_after_seconds": remaining_seconds,
                        },
                        HTTPStatus.TOO_MANY_REQUESTS,
                    )
                if user and user["login_locked_until"] and user["login_locked_until"] <= timestamp:
                    conn.execute(
                        "UPDATE users SET failed_login_attempts = 0, login_locked_until = NULL WHERE id = ?",
                        (user["id"],),
                    )
                    user = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
                if not user:
                    return self.send_json({"error": "邮箱或密码不正确"}, HTTPStatus.UNAUTHORIZED)
                if not verify_password(password, user["password_hash"]):
                    failures = user["failed_login_attempts"] + 1
                    if failures >= LOGIN_MAX_FAILURES:
                        locked_until = (
                            datetime.now(timezone.utc) + timedelta(hours=LOGIN_LOCK_HOURS)
                        ).isoformat(timespec="seconds")
                        conn.execute(
                            "UPDATE users SET failed_login_attempts = ?, login_locked_until = ? WHERE id = ?",
                            (LOGIN_MAX_FAILURES, locked_until, user["id"]),
                        )
                        return self.send_json(
                            {
                                "error": f"密码连续输错 4 次，账号已锁定 {LOGIN_LOCK_HOURS} 小时。你也可以通过邮箱找回密码立即解锁。",
                                "locked_until": locked_until,
                                "retry_after_seconds": LOGIN_LOCK_HOURS * 3600,
                            },
                            HTTPStatus.TOO_MANY_REQUESTS,
                        )
                    conn.execute(
                        "UPDATE users SET failed_login_attempts = ? WHERE id = ?",
                        (failures, user["id"]),
                    )
                    return self.send_json(
                        {"error": f"邮箱或密码不正确，还可尝试 {LOGIN_MAX_FAILURES - failures} 次"},
                        HTTPStatus.UNAUTHORIZED,
                    )
                conn.execute(
                    "UPDATE users SET failed_login_attempts = 0, login_locked_until = NULL WHERE id = ?",
                    (user["id"],),
                )
                token = self.create_session(conn, user["id"])
                return self.send_json(
                    {"ok": True},
                    HTTPStatus.OK,
                    {"Set-Cookie": f"loopuk_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000"},
                )

            if path == "/api/auth/password-reset/request":
                email = str(payload.get("email", "")).strip().lower()
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                    return self.send_json({"error": "请输入有效邮箱地址"}, HTTPStatus.BAD_REQUEST)
                user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
                response = {
                    "ok": True,
                    "message": "如果该邮箱已注册，密码重置验证码将发送至该邮箱。",
                    "expires_in_minutes": 15,
                }
                if user:
                    code = f"{secrets.randbelow(1_000_000):06d}"
                    code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
                    expires = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat(timespec="seconds")
                    conn.execute(
                        """INSERT INTO password_resets(user_id, email, code_hash, expires_at, created_at)
                        VALUES (?, ?, ?, ?, ?)""",
                        (user["id"], email, code_hash, expires, now()),
                    )
                    send_logged_email(
                        conn,
                        user_id=user["id"],
                        email_type="password_reset",
                        recipient=email,
                        subject="LoopUK 密码重置验证码",
                        text=f"你的 LoopUK 密码重置验证码是：{code}\n验证码 15 分钟内有效。",
                        html=f"<h2>LoopUK 密码重置</h2><p>你的验证码是：</p><p style='font-size:28px;font-weight:bold;letter-spacing:5px'>{code}</p><p>验证码 15 分钟内有效。</p>",
                    )
                    if MAILER.is_development:
                        response["development_code"] = code
                return self.send_json(response)

            if path == "/api/auth/password-reset/confirm":
                email = str(payload.get("email", "")).strip().lower()
                code_hash = hashlib.sha256(str(payload.get("code", "")).strip().encode("utf-8")).hexdigest()
                password = str(payload.get("password", ""))
                password_confirm = str(payload.get("password_confirm", ""))
                if password != password_confirm:
                    return self.send_json({"error": "两次输入的密码不一致"}, HTTPStatus.BAD_REQUEST)
                validation_error = password_error(password)
                if validation_error:
                    return self.send_json({"error": validation_error}, HTTPStatus.BAD_REQUEST)
                user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
                reset = None
                if user:
                    reset = conn.execute(
                        """SELECT * FROM password_resets
                        WHERE user_id = ? AND email = ? AND code_hash = ? AND used_at IS NULL AND expires_at > ?
                        ORDER BY created_at DESC LIMIT 1""",
                        (user["id"], email, code_hash, now()),
                    ).fetchone()
                if not reset:
                    return self.send_json({"error": "验证码错误或已过期"}, HTTPStatus.BAD_REQUEST)
                used_at = now()
                conn.execute(
                    """UPDATE users SET password_hash = ?, failed_login_attempts = 0, login_locked_until = NULL
                    WHERE id = ?""",
                    (hash_password(password), user["id"]),
                )
                conn.execute("UPDATE password_resets SET used_at = ? WHERE id = ?", (used_at, reset["id"]))
                conn.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
                return self.send_json({"ok": True, "message": "密码已更新，账号锁定状态已解除"})

            if path == "/api/feedback":
                category = str(payload.get("category", "suggestion")).strip()
                body = str(payload.get("body", "")).strip()
                contact_email = str(payload.get("contact_email", "")).strip().lower() or None
                if category not in {"suggestion", "bug", "safety", "other"}:
                    return self.send_json({"error": "请选择有效的反馈类型"}, HTTPStatus.BAD_REQUEST)
                if len(body) < 10 or len(body) > 2000:
                    return self.send_json({"error": "反馈内容需要在 10 至 2000 个字符之间"}, HTTPStatus.BAD_REQUEST)
                if contact_email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", contact_email):
                    return self.send_json({"error": "请输入有效的联系邮箱"}, HTTPStatus.BAD_REQUEST)
                user_id = self.current_user_id(conn)
                conn.execute(
                    """INSERT INTO feedback(user_id, category, body, contact_email, created_at)
                    VALUES (?, ?, ?, ?, ?)""",
                    (user_id, category, body, contact_email, now()),
                )
                return self.send_json({"ok": True, "message": "感谢你的反馈，我们已经记录下来。"}, HTTPStatus.CREATED)

            if path == "/api/auth/logout":
                token = self.session_token()
                if token:
                    conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
                return self.send_json(
                    {"ok": True},
                    HTTPStatus.OK,
                    {"Set-Cookie": "loopuk_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"},
                )

            if path == "/api/school-verification/request":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                school_email = str(payload.get("school_email", "")).strip().lower()
                school_name = str(payload.get("school_name", "")).strip()
                if not school_name:
                    return self.send_json({"error": "请填写学校名称"}, HTTPStatus.BAD_REQUEST)
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.ac\.uk", school_email):
                    return self.send_json({"error": "学校认证必须使用英国大学 .ac.uk 邮箱"}, HTTPStatus.BAD_REQUEST)
                bound = conn.execute(
                    "SELECT id FROM users WHERE school_email = ? AND id != ?",
                    (school_email, user_id),
                ).fetchone()
                if bound:
                    return self.send_json({"error": "这个大学邮箱已经绑定了其他账户"}, HTTPStatus.CONFLICT)
                existing = conn.execute(
                    "SELECT user_id, verified_at, expires_at FROM school_verifications WHERE school_email = ?",
                    (school_email,),
                ).fetchone()
                if (
                    existing
                    and existing["user_id"] != user_id
                    and (existing["verified_at"] or existing["expires_at"] > now())
                ):
                    return self.send_json({"error": "这个大学邮箱已经用于其他账户认证"}, HTTPStatus.CONFLICT)
                code = f"{secrets.randbelow(1_000_000):06d}"
                code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
                expires = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat(timespec="seconds")
                conn.execute(
                    """INSERT INTO school_verifications(user_id, school_email, school_name, code_hash, expires_at, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(school_email) DO UPDATE SET user_id=excluded.user_id, school_name=excluded.school_name,
                    code_hash=excluded.code_hash, expires_at=excluded.expires_at, verified_at=NULL, created_at=excluded.created_at""",
                    (user_id, school_email, school_name, code_hash, expires, now()),
                )
                send_logged_email(
                    conn,
                    user_id=user_id,
                    email_type="school_verification",
                    recipient=school_email,
                    subject="LoopUK 大学邮箱认证验证码",
                    text=f"你的 LoopUK 大学邮箱认证验证码是：{code}\n验证码 15 分钟内有效。",
                    html=f"<h2>LoopUK 大学邮箱认证</h2><p>你的验证码是：</p><p style='font-size:28px;font-weight:bold;letter-spacing:5px'>{code}</p><p>验证码 15 分钟内有效。</p>",
                )
                response = {"ok": True, "expires_in_minutes": 15}
                if MAILER.is_development:
                    response["development_code"] = code
                return self.send_json(response)

            if path == "/api/school-verification/confirm":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                school_email = str(payload.get("school_email", "")).strip().lower()
                code_hash = hashlib.sha256(str(payload.get("code", "")).strip().encode("utf-8")).hexdigest()
                verification = conn.execute(
                    """SELECT * FROM school_verifications
                    WHERE user_id = ? AND school_email = ? AND code_hash = ? AND expires_at > ?""",
                    (user_id, school_email, code_hash, now()),
                ).fetchone()
                if not verification:
                    return self.send_json({"error": "验证码错误或已过期"}, HTTPStatus.BAD_REQUEST)
                if conn.execute(
                    "SELECT 1 FROM users WHERE school_email = ? AND id != ?", (school_email, user_id)
                ).fetchone():
                    return self.send_json({"error": "这个大学邮箱已经绑定了其他账户"}, HTTPStatus.CONFLICT)
                verified_at = now()
                conn.execute(
                    "UPDATE users SET school = ?, school_email = ?, verified = 1 WHERE id = ?",
                    (verification["school_name"], school_email, user_id),
                )
                conn.execute(
                    "UPDATE school_verifications SET verified_at = ? WHERE id = ?",
                    (verified_at, verification["id"]),
                )
                return self.send_json({"ok": True, "school": verification["school_name"]})

            match = re.fullmatch(r"/api/users/(\d+)/follow", path)
            if match:
                user_id = self.require_user(conn)
                if not user_id:
                    return
                following_id = int(match.group(1))
                if following_id == user_id:
                    return self.send_json({"error": "不能关注自己"}, HTTPStatus.BAD_REQUEST)
                if not conn.execute("SELECT 1 FROM users WHERE id = ?", (following_id,)).fetchone():
                    return self.send_json({"error": "用户不存在"}, HTTPStatus.NOT_FOUND)
                conn.execute(
                    "INSERT OR IGNORE INTO follows(follower_id, following_id, created_at) VALUES (?, ?, ?)",
                    (user_id, following_id, now()),
                )
                return self.send_json({"following": True})

            if path == "/api/orders/intention":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                product_id = int(payload.get("product_id", 0))
                product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
                if not product:
                    return self.send_json({"error": "商品不存在"}, HTTPStatus.NOT_FOUND)
                if product["seller_id"] == user_id:
                    return self.send_json({"error": "不能购买自己的商品"}, HTTPStatus.BAD_REQUEST)
                timestamp = now()
                conn.execute(
                    """INSERT INTO intention_orders(product_id, buyer_id, seller_id, status, created_at, updated_at)
                    VALUES (?, ?, ?, 'interested', ?, ?)
                    ON CONFLICT(product_id, buyer_id, seller_id) DO UPDATE SET
                    status=CASE WHEN intention_orders.status='cancelled' THEN 'interested' ELSE intention_orders.status END,
                    updated_at=excluded.updated_at""",
                    (product_id, user_id, product["seller_id"], timestamp, timestamp),
                )
                order = conn.execute(
                    "SELECT * FROM intention_orders WHERE product_id = ? AND buyer_id = ? AND seller_id = ?",
                    (product_id, user_id, product["seller_id"]),
                ).fetchone()
                return self.send_json(dict(order), HTTPStatus.CREATED)

            match = re.fullmatch(r"/api/orders/(\d+)/complete", path)
            if match:
                user_id = self.require_user(conn)
                if not user_id:
                    return
                order_id = int(match.group(1))
                updated = conn.execute(
                    """UPDATE intention_orders SET status='completed', updated_at=?
                    WHERE id=? AND (buyer_id=? OR seller_id=?)""",
                    (now(), order_id, user_id, user_id),
                ).rowcount
                if not updated:
                    return self.send_json({"error": "意向单不存在"}, HTTPStatus.NOT_FOUND)
                return self.send_json({"ok": True, "status": "completed"})

            if path == "/api/reviews":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                order_id = int(payload.get("order_id", 0))
                order = conn.execute(
                    "SELECT * FROM intention_orders WHERE id = ? AND (buyer_id = ? OR seller_id = ?)",
                    (order_id, user_id, user_id),
                ).fetchone()
                if not order:
                    return self.send_json({"error": "意向单不存在"}, HTTPStatus.NOT_FOUND)
                if order["status"] != "completed":
                    return self.send_json({"error": "完成交易后才能评价"}, HTTPStatus.BAD_REQUEST)
                body = str(payload.get("body", "")).strip()
                if not body:
                    return self.send_json({"error": "请填写评价内容"}, HTTPStatus.BAD_REQUEST)
                rating = payload.get("rating", "good")
                if rating not in {"good", "neutral", "bad"}:
                    return self.send_json({"error": "评价类型不支持"}, HTTPStatus.BAD_REQUEST)
                tags_value = payload.get("tags", [])
                tags = ",".join(tags_value[:5]) if isinstance(tags_value, list) else str(tags_value)
                reviewee_id = order["seller_id"] if order["buyer_id"] == user_id else order["buyer_id"]
                reviewer_role = "buyer" if order["buyer_id"] == user_id else "seller"
                cursor = conn.execute(
                    """INSERT INTO reviews(order_id, reviewer_id, reviewee_id, reviewer_role, rating, tags, body, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (order_id, user_id, reviewee_id, reviewer_role, rating, tags, body[:500], now()),
                )
                review = conn.execute("SELECT * FROM reviews WHERE id = ?", (cursor.lastrowid,)).fetchone()
                return self.send_json(dict(review), HTTPStatus.CREATED)

            if path == "/api/products":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                required = ["title", "description", "price", "category", "city", "transaction_method"]
                if any(not str(payload.get(field, "")).strip() for field in required):
                    return self.send_json({"error": "请填写完整商品信息"}, HTTPStatus.BAD_REQUEST)
                transaction_method = str(payload["transaction_method"]).strip()
                if transaction_method not in {"meetup", "shipping", "either"}:
                    return self.send_json({"error": "请选择有效的交易方式"}, HTTPStatus.BAD_REQUEST)
                sale_type = str(payload.get("sale_type", "standard")).strip() or "standard"
                if sale_type not in {"standard", "presale"}:
                    return self.send_json({"error": "请选择有效的发布类型"}, HTTPStatus.BAD_REQUEST)
                deposit_required = 1 if sale_type == "presale" and str(payload.get("deposit_required", "0")).strip() == "1" else 0
                if not payload.get("image_data"):
                    return self.send_json({"error": "请上传一张宝贝首页主图"}, HTTPStatus.BAD_REQUEST)
                detail_image_data = payload.get("detail_image_data", [])
                if not isinstance(detail_image_data, list):
                    return self.send_json({"error": "宝贝细节图格式不正确"}, HTTPStatus.BAD_REQUEST)
                if len(detail_image_data) > 6:
                    return self.send_json({"error": "宝贝细节图最多上传 6 张"}, HTTPStatus.BAD_REQUEST)
                original_price_value = str(payload.get("original_price", "")).strip()
                deposit_amount_value = str(payload.get("deposit_amount", "")).strip()
                try:
                    price = float(payload["price"])
                    original_price = float(original_price_value) if original_price_value else None
                    deposit_amount = float(deposit_amount_value) if deposit_amount_value else None
                except (TypeError, ValueError):
                    return self.send_json({"error": "请填写有效的价格"}, HTTPStatus.BAD_REQUEST)
                if not math.isfinite(price) or (original_price is not None and not math.isfinite(original_price)) or (
                    deposit_amount is not None and not math.isfinite(deposit_amount)
                ):
                    return self.send_json({"error": "请填写有效的价格"}, HTTPStatus.BAD_REQUEST)
                if original_price is not None and original_price < 0:
                    return self.send_json({"error": "原价不能小于 0"}, HTTPStatus.BAD_REQUEST)
                if price < 0:
                    return self.send_json({"error": "售价不能小于 0"}, HTTPStatus.BAD_REQUEST)
                if deposit_required and (deposit_amount is None or deposit_amount <= 0):
                    return self.send_json({"error": "需要定金时请填写大于 0 的定金金额"}, HTTPStatus.BAD_REQUEST)
                if deposit_amount is not None and deposit_amount < 0:
                    return self.send_json({"error": "定金不能小于 0"}, HTTPStatus.BAD_REQUEST)
                if deposit_amount is not None and deposit_amount > price:
                    return self.send_json({"error": "定金不能高于售价"}, HTTPStatus.BAD_REQUEST)
                if not deposit_required:
                    deposit_amount = None
                image_url = STORAGE.save_image(payload["image_data"], "products/main")
                detail_image_urls = [
                    STORAGE.save_image(image_data, "products/details") for image_data in detail_image_data
                ]
                cursor = conn.execute(
                    """INSERT INTO products
                    (seller_id, title, description, price, original_price, sale_type, deposit_required,
                     deposit_amount, category, city, condition_label,
                     emoji, color, image_url, transaction_method, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        user_id,
                        payload["title"].strip(),
                        payload["description"].strip(),
                        price,
                        original_price,
                        sale_type,
                        deposit_required,
                        deposit_amount,
                        payload["category"],
                        payload["city"],
                        payload.get("condition_label", "正常使用痕迹"),
                        payload.get("emoji", "📦"),
                        payload.get("color", "#f0e5c8"),
                        image_url,
                        transaction_method,
                        now(),
                    ),
                )
                conn.executemany(
                    """INSERT INTO product_images(product_id, image_url, sort_order, created_at)
                    VALUES (?, ?, ?, ?)""",
                    [
                        (cursor.lastrowid, detail_url, index, now())
                        for index, detail_url in enumerate(detail_image_urls)
                        if detail_url
                    ],
                )
                conn.execute(
                    """INSERT INTO product_status_history
                    (product_id, actor_id, from_status, to_status, reason, created_at)
                    VALUES (?, ?, NULL, 'active', 'published', ?)""",
                    (cursor.lastrowid, user_id, now()),
                )
                product = conn.execute(
                    product_query(conn) + " WHERE p.id = ?",
                    (user_id, cursor.lastrowid),
                ).fetchone()
                return self.send_json(dict(product), HTTPStatus.CREATED)

            match = re.fullmatch(r"/api/products/(\d+)/status", path)
            if match:
                user_id = self.require_user(conn)
                if not user_id:
                    return
                product_id = int(match.group(1))
                product = conn.execute(
                    "SELECT seller_id, status FROM products WHERE id = ?", (product_id,)
                ).fetchone()
                if not product:
                    return self.send_json({"error": "商品不存在"}, HTTPStatus.NOT_FOUND)
                if product["seller_id"] != user_id:
                    return self.send_json({"error": "只能更改自己发布的商品状态"}, HTTPStatus.FORBIDDEN)
                target_status = str(payload.get("status", "")).strip()
                if target_status not in {"active", "sold"}:
                    return self.send_json({"error": "不支持的商品状态"}, HTTPStatus.BAD_REQUEST)
                if product["status"] not in {"active", "sold"}:
                    return self.send_json({"error": "已清除的商品不能更改状态"}, HTTPStatus.BAD_REQUEST)
                if target_status == product["status"]:
                    return self.send_json({"ok": True, "status": target_status})
                timestamp = now()
                conn.execute(
                    """UPDATE products SET status = ?,
                    sold_at = CASE WHEN ? = 'sold' THEN ? ELSE NULL END
                    WHERE id = ?""",
                    (target_status, target_status, timestamp, product_id),
                )
                conn.execute(
                    """INSERT INTO product_status_history
                    (product_id, actor_id, from_status, to_status, reason, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        product_id,
                        user_id,
                        product["status"],
                        target_status,
                        "seller_marked_sold" if target_status == "sold" else "seller_relisted",
                        timestamp,
                    ),
                )
                return self.send_json({"ok": True, "status": target_status})

            if path == "/api/profile":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                display_name = str(payload.get("display_name", "")).strip()
                bio = str(payload.get("bio", "")).strip()
                city = str(payload.get("city", "")).strip()
                if not display_name or not city:
                    return self.send_json({"error": "昵称和城市不能为空"}, HTTPStatus.BAD_REQUEST)
                if len(display_name) > 30 or len(bio) > 160:
                    return self.send_json({"error": "昵称或签名过长"}, HTTPStatus.BAD_REQUEST)
                avatar_url = STORAGE.save_image(payload.get("avatar_data"), "avatars")
                if avatar_url:
                    conn.execute(
                        "UPDATE users SET display_name = ?, bio = ?, city = ?, avatar = ?, avatar_url = ? WHERE id = ?",
                        (display_name, bio, city, display_name[0], avatar_url, user_id),
                    )
                else:
                    conn.execute(
                        "UPDATE users SET display_name = ?, bio = ?, city = ?, avatar = ? WHERE id = ?",
                        (display_name, bio, city, display_name[0], user_id),
                    )
                user = dict(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())
                for private_field in ("password_hash", "failed_login_attempts", "login_locked_until", "last_unread_email_message_id"):
                    user.pop(private_field, None)
                return self.send_json({"user": user})

            if path == "/api/account/settings":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                enabled = 1 if payload.get("unread_email_notifications_enabled") else 0
                conn.execute(
                    "UPDATE users SET unread_email_notifications_enabled = ? WHERE id = ?",
                    (enabled, user_id),
                )
                return self.send_json({"ok": True, "unread_email_notifications_enabled": enabled})

            match = re.fullmatch(r"/api/products/(\d+)/comments", path)
            if match:
                user_id = self.require_user(conn)
                if not user_id:
                    return
                product_id = int(match.group(1))
                body = str(payload.get("body", "")).strip()
                if not body:
                    return self.send_json({"error": "评论不能为空"}, HTTPStatus.BAD_REQUEST)
                if len(body) > 300:
                    return self.send_json({"error": "评论不能超过 300 个字符"}, HTTPStatus.BAD_REQUEST)
                if not conn.execute("SELECT 1 FROM products WHERE id = ?", (product_id,)).fetchone():
                    return self.send_json({"error": "商品不存在"}, HTTPStatus.NOT_FOUND)
                cursor = conn.execute(
                    "INSERT INTO comments(product_id, user_id, body, created_at) VALUES (?, ?, ?, ?)",
                    (product_id, user_id, body, now()),
                )
                comment = conn.execute(
                    """SELECT c.id, c.body, c.created_at, c.user_id,
                    u.display_name, u.avatar, u.avatar_url, u.school, u.verified
                    FROM comments c JOIN users u ON u.id = c.user_id WHERE c.id = ?""",
                    (cursor.lastrowid,),
                ).fetchone()
                return self.send_json(dict(comment), HTTPStatus.CREATED)

            match = re.fullmatch(r"/api/favorites/(\d+)", path)
            if match:
                user_id = self.require_user(conn)
                if not user_id:
                    return
                product_id = int(match.group(1))
                conn.execute(
                    "INSERT OR IGNORE INTO favorites(user_id, product_id, created_at) VALUES (?, ?, ?)",
                    (user_id, product_id, now()),
                )
                conn.execute(
                    """UPDATE products SET favorite_count =
                    (SELECT COUNT(*) FROM favorites WHERE product_id = ?) WHERE id = ?""",
                    (product_id, product_id),
                )
                return self.send_json({"liked": True})

            if path == "/api/conversations":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                product_id = int(payload["product_id"])
                product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
                if not product:
                    return self.send_json({"error": "商品不存在"}, HTTPStatus.NOT_FOUND)
                if product["seller_id"] == user_id:
                    return self.send_json({"error": "不能和自己聊天"}, HTTPStatus.BAD_REQUEST)
                timestamp = now()
                conn.execute(
                    """INSERT OR IGNORE INTO conversations(product_id, buyer_id, seller_id, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)""",
                    (product_id, user_id, product["seller_id"], timestamp, timestamp),
                )
                conversation = conn.execute(
                    "SELECT * FROM conversations WHERE product_id = ? AND buyer_id = ? AND seller_id = ?",
                    (product_id, user_id, product["seller_id"]),
                ).fetchone()
                return self.send_json(dict(conversation), HTTPStatus.CREATED)

            match = re.fullmatch(r"/api/conversations/(\d+)/messages", path)
            if match:
                conversation_id = int(match.group(1))
                user_id = self.require_user(conn)
                if not user_id:
                    return
                body = str(payload.get("body", "")).strip()
                if not body:
                    return self.send_json({"error": "消息不能为空"}, HTTPStatus.BAD_REQUEST)
                conversation = conn.execute(
                    "SELECT * FROM conversations WHERE id = ? AND (buyer_id = ? OR seller_id = ?)",
                    (conversation_id, user_id, user_id),
                ).fetchone()
                if not conversation:
                    return self.send_json({"error": "无权发送消息"}, HTTPStatus.FORBIDDEN)
                timestamp = now()
                cursor = conn.execute(
                    """INSERT INTO messages(conversation_id, sender_id, body, message_type, created_at)
                    VALUES (?, ?, ?, ?, ?)""",
                    (conversation_id, user_id, body, payload.get("message_type", "text"), timestamp),
                )
                conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (timestamp, conversation_id))
                other_id = conversation["seller_id"] if conversation["buyer_id"] == user_id else conversation["buyer_id"]
                conn.execute(
                    """INSERT INTO notifications(user_id, type, title, body, created_at)
                    VALUES (?, 'message', '你收到一条新消息', ?, ?)""",
                    (other_id, body[:80], timestamp),
                )
                message = conn.execute("SELECT * FROM messages WHERE id = ?", (cursor.lastrowid,)).fetchone()
                return self.send_json(dict(message), HTTPStatus.CREATED)

            if path == "/api/notifications/read":
                user_id = self.require_user(conn)
                if not user_id:
                    return
                conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))
                return self.send_json({"ok": True})

        self.send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)


def run() -> None:
    initialise_database()
    host, port = SERVER_HOST, SERVER_PORT
    threading.Thread(target=reminder_worker, name="unread-email-reminders", daemon=True).start()
    print(f"LoopUK running at http://{host}:{port}")
    ThreadingHTTPServer((host, port), LoopUKHandler).serve_forever()


if __name__ == "__main__":
    run()
