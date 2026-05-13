from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
import urllib.parse
import requests
import threading

from datetime import datetime, timezone
from functools import wraps
from typing import Any

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    WebAppInfo, FSInputFile
)
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.token import TokenValidationError

from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from cloudpub_python_sdk import Connection, Protocol, Auth
from cloudpub_python_sdk import CloudPubError, AuthenticationError

import config

WEB_APP_URL = None
FOR_PING = None

app = Flask(__name__)

CORS(app, resources={
    r"/api/*": {"origins": config.CORS_ORIGINS if hasattr(config, 'CORS_ORIGINS') else "*"},
    r"/img/*": {"origins": "*"}
})

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["500 per day", "200 per hour"],
    storage_uri="memory://",
)

BASE_DIR = config.BASE_DIR
DB_PATH = config.DB_PATH
START_BALANCE = config.START_BALANCE

CASE_IMAGES = {
    "we-opened": "img/we_open.png",
    "summer-case": "img/solarfarm.png",
    "durov-farm": "img/durovfarm.png",
    "heroic-helmet-farm": "img/heroicfarm.png",
    "telegram-case": "img/telegramfarm.png",
    "plush-durova": "img/LogoPanel.png",
    "case-for-proger": "img/LogoPanel.png"
}

UPGRADE_DEFS = [
    {"multiplier": 2, "chance": 60.0, "price": 50},
    {"multiplier": 3, "chance": 30.0, "price": 150},
    {"multiplier": 5, "chance": 5.0, "price": 500},
]

CASE_SEED_DATA = [
    {
        "id": "we-opened",
        "name": "We Openned! 🎉",
        "price": 500,
        "items": [
            {"item_name": "Plush Pepe", "value": 900000, "chance": 0.2, "file": "GiftStickersByAutoGiftNews_1.gif", "rarity": "super-legendary", "rarity_ru": "Супер-Легендарный"},
            {"item_name": "Heart Lockets", "value": 200000, "chance": 0.5, "file": "GiftStickersByAutoGiftNews_2.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Nail Bracelets", "value": 50000, "chance": 0.5, "file": "GiftStickersByAutoGiftNews_3.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Signet Ring", "value": 4627, "chance": 2.0, "file": "GiftStickersByAutoGiftNews_70.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Hanging Star", "value": 700, "chance": 15.0, "file": "GiftStickersByAutoGiftNews_76.gif", "rarity": "rare", "rarity_ru": "Редкий"},
            {"item_name": "B-Day Candle", "value": 150, "chance": 20.0, "file": "GiftStickersByAutoGiftNews_21.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "Lol Pop", "value": 200, "chance": 20.0, "file": "GiftStickersByAutoGiftNews_102.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "B-Day Calendar", "value": 200, "chance": 20.0, "file": "GiftStickersByAutoGiftNews_104.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "NY Snake", "value": 200, "chance": 21.8, "file": "GiftStickersByAutoGiftNews_51.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
        ],
    },
    {
        "id": "summer-case",
        "name": "Summer case 🎉",
        "price": 500,
        "items": [
            {"item_name": "Plush Pepe", "value": 900000, "chance": 0.2, "file": "GiftStickersByAutoGiftNews_1.gif", "rarity": "super-legendary", "rarity_ru": "Супер-Легендарный"},
            {"item_name": "Heart Lockets", "value": 200000, "chance": 0.5, "file": "GiftStickersByAutoGiftNews_2.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Nail Bracelets", "value": 50000, "chance": 0.5, "file": "GiftStickersByAutoGiftNews_3.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Signet Ring", "value": 4627, "chance": 2.0, "file": "GiftStickersByAutoGiftNews_70.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Hanging Star", "value": 700, "chance": 15.0, "file": "GiftStickersByAutoGiftNews_76.gif", "rarity": "rare", "rarity_ru": "Редкий"},
            {"item_name": "B-Day Candle", "value": 150, "chance": 20.0, "file": "GiftStickersByAutoGiftNews_21.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "Lol Pop", "value": 200, "chance": 20.0, "file": "GiftStickersByAutoGiftNews_102.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "B-Day Calendar", "value": 200, "chance": 20.0, "file": "GiftStickersByAutoGiftNews_104.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "NY Snake", "value": 200, "chance": 21.8, "file": "GiftStickersByAutoGiftNews_51.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
        ],
    },
    {
        "id": "durov-farm",
        "name": "Durov Cap Farm 🧢",
        "price": 400,
        "items": [
            {"item_name": "Durov Cap", "value": 100000, "chance": 0.3, "file": "GiftStickersByAutoGiftNews_77.gif", "rarity": "super-legendary", "rarity_ru": "Супер-Легендарный"},
            {"item_name": "Nail Bracelets", "value": 33000, "chance": 0.5, "file": "GiftStickersByAutoGiftNews_3.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Heroic Helmets", "value": 20000, "chance": 0.5, "file": "GiftStickersByAutoGiftNews_6.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Ion Gems", "value": 10000, "chance": 0.5, "file": "GiftStickersByAutoGiftNews_7.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Neko Helmets", "value": 3555, "chance": 3.0, "file": "GiftStickersByAutoGiftNews_8.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Vintage Cigars", "value": 2805, "chance": 3.0, "file": "GiftStickersByAutoGiftNews_84.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Unusual items", "value": 150, "chance": 15.0, "file": "GiftStickersByAutoGiftNews_21.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "Common items", "value": 25, "chance": 77.3, "file": "GiftStickersByAutoGiftNews_10.gif", "rarity": "common", "rarity_ru": "Обычный"},
        ],
    },
    {
        "id": "heroic-helmet-farm",
        "name": "Heroic Helmet Farm ⛑️",
        "price": 400,
        "items": [
            {"item_name": "Heroic Helmets", "value": 20000, "chance": 1.5, "file": "GiftStickersByAutoGiftNews_6.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Vintage Cigars", "value": 2805, "chance": 7.0, "file": "GiftStickersByAutoGiftNews_84.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Scared Cats", "value": 3525, "chance": 7.0, "file": "GiftStickersByAutoGiftNews_8.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Swiss Watch", "value": 3000, "chance": 7.0, "file": "GiftStickersByAutoGiftNews_69.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Signet Ring", "value": 2627, "chance": 7.0, "file": "GiftStickersByAutoGiftNews_70.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Hanging Star", "value": 700, "chance": 35.0, "file": "GiftStickersByAutoGiftNews_76.gif", "rarity": "rare", "rarity_ru": "Редкий"},
            {"item_name": "Unusual items", "value": 150, "chance": 25.0, "file": "GiftStickersByAutoGiftNews_21.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "Common items", "value": 25, "chance": 15.5, "file": "GiftStickersByAutoGiftNews_10.gif", "rarity": "common", "rarity_ru": "Обычный"},
        ],
    },
    {
        "id": "plush-durova",
        "name": "Плюшевый Дуров",
        "price": 200,
        "items": [
            {"item_name": "Plush Pepe", "value": 900000, "chance": 0.2, "file": "GiftStickersByAutoGiftNews_1.gif", "rarity": "super-legendary", "rarity_ru": "Супер-Легендарный"},
            {"item_name": "Heart Lockets", "value": 200000, "chance": 0.5, "file": "GiftStickersByAutoGiftNews_2.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Nail Bracelets", "value": 50000, "chance": 0.5, "file": "GiftStickersByAutoGiftNews_3.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Signet Ring", "value": 4627, "chance": 2.0, "file": "GiftStickersByAutoGiftNews_70.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Hanging Star", "value": 700, "chance": 15.0, "file": "GiftStickersByAutoGiftNews_76.gif", "rarity": "rare", "rarity_ru": "Редкий"},
            {"item_name": "B-Day Candle", "value": 150, "chance": 20.0, "file": "GiftStickersByAutoGiftNews_21.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "Lol Pop", "value": 200, "chance": 20.0, "file": "GiftStickersByAutoGiftNews_102.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "B-Day Calendar", "value": 200, "chance": 20.0, "file": "GiftStickersByAutoGiftNews_104.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "NY Snake", "value": 200, "chance": 21.8, "file": "GiftStickersByAutoGiftNews_51.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
        ],
    },
    {
        "id": "telegram-case",
        "name": "Telegram Кейс 📱",
        "price": 200,
        "items": [
            {"item_name": "Heroic Helmets", "value": 20000, "chance": 1.0, "file": "GiftStickersByAutoGiftNews_6.gif", "rarity": "legendary", "rarity_ru": "Легендарный"},
            {"item_name": "Vintage Cigars", "value": 2805, "chance": 7.0, "file": "GiftStickersByAutoGiftNews_84.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Scared Cats", "value": 3525, "chance": 7.0, "file": "GiftStickersByAutoGiftNews_8.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Swiss Watch", "value": 3000, "chance": 7.0, "file": "GiftStickersByAutoGiftNews_69.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Signet Ring", "value": 2627, "chance": 7.0, "file": "GiftStickersByAutoGiftNews_70.gif", "rarity": "epic", "rarity_ru": "Эпический"},
            {"item_name": "Hanging Star", "value": 700, "chance": 16.0, "file": "GiftStickersByAutoGiftNews_76.gif", "rarity": "rare", "rarity_ru": "Редкий"},
            {"item_name": "Unusual items", "value": 150, "chance": 25.0, "file": "GiftStickersByAutoGiftNews_21.gif", "rarity": "unusual", "rarity_ru": "Необычный"},
            {"item_name": "Common items", "value": 25, "chance": 35.0, "file": "GiftStickersByAutoGiftNews_10.gif", "rarity": "common", "rarity_ru": "Обычный"},
        ],
    }
]

def validate_telegram_init_data(init_data: str) -> dict | None:
    if not init_data:
        return None
    try:
        parsed = urllib.parse.parse_qs(init_data)
        received_hash = parsed.pop("hash", [None])[0]
        if not received_hash:
            return None
        data_check_arr = [f"{k}={v[0]}" for k, v in sorted(parsed.items()) if k != "hash"]
        data_check_string = "\n".join(data_check_arr)
        secret_key = hmac.new(b"WebAppData", config.BOT_TOKEN.encode(), hashlib.sha256).digest()
        computed_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(computed_hash, received_hash):
            return None
        user_str = parsed.get("user", [None])[0]
        if not user_str:
            return None
        try:
            user_data = json.loads(user_str)
        except json.JSONDecodeError:
            return None
        return user_data
    except Exception as e:
        print(f"Error validating initData: {e}")
        return None

def get_telegram_id_from_request() -> int | None:
    init_data = request.headers.get("X-Telegram-Init-Data")
    if not init_data:
        return None
    user = validate_telegram_init_data(init_data)
    return user["id"] if user else None

def require_telegram_auth(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        telegram_id = get_telegram_id_from_request()
        if not telegram_id:
            return jsonify({"success": False, "error": "Unauthorized"}), 401
        return f(telegram_id, *args, **kwargs)
    return wrapper

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    return conn

def init_db() -> None:
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE,
                username TEXT,
                first_name TEXT,
                balance INTEGER NOT NULL DEFAULT 0,
                total_deposited INTEGER NOT NULL DEFAULT 0,
                total_won INTEGER NOT NULL DEFAULT 0,
                total_wins INTEGER NOT NULL DEFAULT 0,
                total_opens INTEGER NOT NULL DEFAULT 0,
                banned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                last_active TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS cases (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                price INTEGER NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL,
                item_name TEXT NOT NULL,
                value INTEGER NOT NULL,
                chance REAL NULL,
                file TEXT,
                rarity TEXT,
                rarity_ru TEXT,
                FOREIGN KEY(case_id) REFERENCES cases(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS open_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                case_id TEXT NOT NULL,
                upgrade_multiplier INTEGER NOT NULL,
                won_item TEXT,
                won_value INTEGER NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('win', 'lose')),
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(case_id) REFERENCES cases(id)
            );

            CREATE TABLE IF NOT EXISTS upgrades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                multiplier INTEGER NOT NULL UNIQUE,
                chance REAL NOT NULL,
                price INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS deposits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount_ton REAL NOT NULL,
                amount_stars INTEGER NOT NULL,
                comment TEXT UNIQUE NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS user_inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                value INTEGER NOT NULL,
                file TEXT,
                rarity TEXT,
                rarity_ru TEXT,
                case_id TEXT,
                obtained_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS event_flags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                flag_100_super INTEGER NOT NULL DEFAULT 0,
                flag_100_legendary INTEGER NOT NULL DEFAULT 0,
                flag_double INTEGER NOT NULL DEFAULT 0,
                flag_trible INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS exchange_rates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ton_amount REAL NOT NULL,
                stars_amount INTEGER NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS withdraws (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                ton_address TEXT NOT NULL,
                stars_amount INTEGER NOT NULL,
                ton_amount REAL NOT NULL,
                fee_ton REAL NOT NULL DEFAULT 0,
                ton_to_send REAL NOT NULL,
                tx_hash TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
        """)

        for upgrade in UPGRADE_DEFS:
            conn.execute(
                "INSERT INTO upgrades (multiplier, chance, price) VALUES (?, ?, ?) ON CONFLICT(multiplier) DO UPDATE SET chance = excluded.chance, price = excluded.price",
                (upgrade["multiplier"], upgrade["chance"], upgrade["price"]),
            )

        for case in CASE_SEED_DATA:
            conn.execute(
                "INSERT INTO cases (id, name, price, is_active) VALUES (?, ?, ?, 1) ON CONFLICT(id) DO UPDATE SET name = excluded.name, price = excluded.price, is_active = 1",
                (case["id"], case["name"], case["price"]),
            )
            conn.execute("DELETE FROM items WHERE case_id = ?", (case["id"],))
            for item in case["items"]:
                conn.execute(
                    "INSERT INTO items (case_id, item_name, value, chance, file, rarity, rarity_ru) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (case["id"], item["item_name"], item["value"], item["chance"], item.get("file"), item.get("rarity"), item.get("rarity_ru")),
                )

        conn.execute(
            "INSERT INTO exchange_rates (ton_amount, stars_amount, created_at) SELECT 0.5, 100, ? WHERE NOT EXISTS (SELECT 1 FROM exchange_rates)",
            (now_iso(),)
        )

        conn.execute("INSERT OR IGNORE INTO event_flags (id, flag_100_super, flag_100_legendary, flag_double, flag_trible) VALUES (1, 0, 0, 0, 0)")

def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}

def is_user_banned(conn: sqlite3.Connection, telegram_id: int) -> bool:
    user = conn.execute("SELECT banned FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()
    return user is not None and user["banned"] == 1

def get_or_create_user_by_telegram_id(conn: sqlite3.Connection, telegram_id: int, username: str = None, first_name: str = None) -> sqlite3.Row:
    user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()
    now = now_iso()
    if user is None:
        conn.execute(
            "INSERT INTO users (telegram_id, username, first_name, balance, created_at, last_active) VALUES (?, ?, ?, ?, ?, ?)",
            (telegram_id, username or "", first_name or "", START_BALANCE, now, now),
        )
        user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()
    else:
        updates = ["last_active = ?"]
        params = [now]
        if username:
            updates.append("username = ?")
            params.append(username)
        if first_name:
            updates.append("first_name = ?")
            params.append(first_name)
        params.append(user["id"])
        conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", params)
        user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()
    if user is None:
        raise RuntimeError("Failed to create or load user")
    return user

def get_active_exchange_rate(conn: sqlite3.Connection) -> dict:
    rate = conn.execute(
        "SELECT ton_amount, stars_amount FROM exchange_rates WHERE is_active = 1 ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if rate:
        return {"ton_amount": rate["ton_amount"], "stars_amount": rate["stars_amount"]}
    return {"ton_amount": 0.5, "stars_amount": 100}

def calculate_stars(conn: sqlite3.Connection, amount_ton: float) -> int:
    rate = get_active_exchange_rate(conn)
    if rate["ton_amount"] <= 0:
        return 0
    return int((amount_ton / rate["ton_amount"]) * rate["stars_amount"])

def calculate_ton(conn: sqlite3.Connection, stars_amount: int) -> float:
    rate = get_active_exchange_rate(conn)
    if rate["stars_amount"] <= 0:
        return 0
    return (stars_amount / rate["stars_amount"]) * rate["ton_amount"]

def get_stats(conn: sqlite3.Connection) -> dict:
    total_users = conn.execute("SELECT COUNT(*) as count FROM users").fetchone()["count"]
    total_opens = conn.execute("SELECT COUNT(*) as count FROM open_history").fetchone()["count"]
    total_deposits = conn.execute("SELECT COUNT(*) as count FROM deposits WHERE status = 'completed'").fetchone()["count"]
    total_deposited = conn.execute("SELECT COALESCE(SUM(amount_stars), 0) as total FROM deposits WHERE status = 'completed'").fetchone()["total"]
    total_turnover = conn.execute("SELECT COALESCE(SUM(won_value), 0) as total FROM open_history").fetchone()["total"]
    total_wins = conn.execute("SELECT COUNT(*) as count FROM open_history WHERE status = 'win'").fetchone()["count"]
    return {
        "total_users": total_users,
        "total_opens": total_opens,
        "total_deposits": total_deposits,
        "total_deposited": total_deposited,
        "total_turnover": total_turnover,
        "total_wins": total_wins,
    }

def get_user_stats(conn: sqlite3.Connection, user_id: int) -> dict:
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        return None
    total_opens = conn.execute("SELECT COUNT(*) as count FROM open_history WHERE user_id = ?", (user_id,)).fetchone()["count"]
    total_wins = conn.execute("SELECT COUNT(*) as count FROM open_history WHERE user_id = ? AND status = 'win'", (user_id,)).fetchone()["count"]
    total_won = conn.execute("SELECT COALESCE(SUM(won_value), 0) as total FROM open_history WHERE user_id = ? AND status = 'win'", (user_id,)).fetchone()["total"]
    total_deposited = conn.execute("SELECT COALESCE(SUM(amount_stars), 0) as total FROM deposits WHERE user_id = ? AND status = 'completed'", (user_id,)).fetchone()["total"]
    inventory = conn.execute("SELECT * FROM user_inventory WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    favorite = conn.execute(
        "SELECT case_id, COUNT(*) as cnt FROM open_history WHERE user_id = ? GROUP BY case_id ORDER BY cnt DESC LIMIT 1",
        (user_id,)
    ).fetchone()
    best = conn.execute(
        "SELECT won_item, won_value FROM open_history WHERE user_id = ? AND status = 'win' ORDER BY won_value DESC LIMIT 1",
        (user_id,)
    ).fetchone()
    return {
        "id": user["id"],
        "telegram_id": user["telegram_id"],
        "username": user["username"],
        "first_name": user["first_name"],
        "balance": user["balance"],
        "total_opens": total_opens,
        "total_wins": total_wins,
        "total_won": total_won,
        "total_deposited": total_deposited,
        "banned": user["banned"],
        "inventory": [dict(row) for row in inventory],
        "best_drop": {"name": best["won_item"], "value": best["won_value"]} if best else None,
        "favorite_case": favorite["case_id"] if favorite else None,
    }

def fetch_cases(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, name, price, is_active FROM cases WHERE is_active = 1 ORDER BY CASE id WHEN 'we-opened' THEN 1 WHEN 'summer-case' THEN 2 WHEN 'heroic-helmet-farm' THEN 3 WHEN 'durov-farm' THEN 4 WHEN 'plush-durova' THEN 5 WHEN 'telegram-case' THEN 6 ELSE 100 END, id"
    ).fetchall()
    result = []
    for case_row in rows:
        item_rows = conn.execute(
            "SELECT id, item_name, value, chance, file, rarity, rarity_ru FROM items WHERE case_id = ? ORDER BY id",
            (case_row["id"],),
        ).fetchall()
        result.append({
            "id": case_row["id"],
            "name": case_row["name"],
            "price": int(case_row["price"]),
            "is_active": bool(case_row["is_active"]),
            "image": CASE_IMAGES.get(case_row["id"], "img/LogoPanel.png"),
            "items": [{
                "id": int(item["id"]),
                "item_name": item["item_name"],
                "value": int(item["value"]),
                "chance": float(item["chance"]) if item["chance"] is not None else None,
                "file": item["file"] or f"{item['item_name'].replace(' ', '_')}.gif",
                "rarity": item["rarity"] or "common",
                "rarity_ru": item["rarity_ru"] or "Обычный",
            } for item in item_rows],
        })
    return result

def fetch_upgrades(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT multiplier, chance, price FROM upgrades ORDER BY multiplier").fetchall()
    return [{"multiplier": int(r["multiplier"]), "chance": float(r["chance"]), "price": int(r["price"])} for r in rows]

def fetch_history(conn: sqlite3.Connection, user_id: int, limit: int = 15) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT h.id, h.case_id, c.name AS case_name, h.upgrade_multiplier, h.won_item, h.won_value, h.status, h.created_at FROM open_history h JOIN cases c ON c.id = h.case_id WHERE h.user_id = ? ORDER BY h.id DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    return [{"id": r["id"], "case_id": r["case_id"], "case_name": r["case_name"], "upgrade_multiplier": r["upgrade_multiplier"], "won_item": r["won_item"], "won_value": r["won_value"], "status": r["status"], "created_at": r["created_at"]} for r in rows]

def deterministic_roll(seed_material: str) -> float:
    digest = hashlib.sha256(seed_material.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") / float(2**64)

def get_event_flags(conn: sqlite3.Connection) -> dict:
    conn.execute("INSERT OR IGNORE INTO event_flags (id, flag_100_super, flag_100_legendary, flag_double, flag_trible) VALUES (1, 0, 0, 0, 0)")
    flags = conn.execute("SELECT * FROM event_flags LIMIT 1").fetchone()
    return {
        "flag_100_super": bool(flags["flag_100_super"]),
        "flag_100_legendary": bool(flags["flag_100_legendary"]),
        "flag_double": bool(flags["flag_double"]),
        "flag_trible": bool(flags["flag_trible"])
    }

def apply_event_flags_to_items(items: list[sqlite3.Row], flags: dict) -> list[sqlite3.Row]:
    modified_items = []
    for item in items:
        item_dict = dict(item)
        rarity = item_dict.get("rarity", "common")
        chance = float(item_dict.get("chance", 0))
        
        if flags["flag_100_super"] and rarity == "super-legendary":
            item_dict["chance"] = 100.0
        elif flags["flag_100_legendary"] and rarity == "legendary":
            item_dict["chance"] = 100.0
        
        if flags["flag_double"]:
            item_dict["chance"] = chance * 2
        elif flags["flag_trible"]:
            item_dict["chance"] = chance * 3
        
        modified_items.append(item_dict)
    return modified_items

def pick_item_with_flags(items: list[sqlite3.Row], flags: dict, seed_material: str) -> tuple:
    if flags["flag_100_super"]:
        super_legendary_items = [item for item in items if item["rarity"] == "super-legendary"]
        if super_legendary_items:
            roll = deterministic_roll(seed_material)
            return super_legendary_items[0], roll
    
    if flags["flag_100_legendary"]:
        legendary_items = [item for item in items if item["rarity"] == "legendary"]
        if legendary_items:
            roll = deterministic_roll(seed_material)
            index = min(int(roll * len(legendary_items)), len(legendary_items) - 1)
            return legendary_items[index], roll
    
    modified_items = apply_event_flags_to_items(items, flags)
    
    if not modified_items:
        raise ValueError("Case has no items")
    
    roll = deterministic_roll(seed_material)
    weighted_total = sum(float(item["chance"] or 0.0) for item in modified_items)
    if weighted_total > 0:
        target = roll * weighted_total
        cumulative = 0.0
        for item in modified_items:
            cumulative += float(item["chance"] or 0.0)
            if target <= cumulative:
                for original in items:
                    if original["id"] == item["id"]:
                        return original, roll
        for original in items:
            if original["id"] == modified_items[-1]["id"]:
                return original, roll
    
    index = min(int(roll * len(items)), len(items) - 1)
    return items[index], roll

def pick_item(items: list[sqlite3.Row], seed_material: str) -> tuple:
    if not items:
        raise ValueError("Case has no items")
    roll = deterministic_roll(seed_material)
    weighted_total = sum(float(item["chance"] or 0.0) for item in items)
    if weighted_total > 0:
        target = roll * weighted_total
        cumulative = 0.0
        for item in items:
            cumulative += float(item["chance"] or 0.0)
            if target <= cumulative:
                return item, roll
        return items[-1], roll
    index = min(int(roll * len(items)), len(items) - 1)
    return items[index], roll

def resolve_upgrade(conn: sqlite3.Connection, multiplier: int) -> dict | None:
    if multiplier == 1:
        return {"multiplier": 1, "chance": 100.0, "price": 0}
    row = conn.execute("SELECT multiplier, chance, price FROM upgrades WHERE multiplier = ?", (multiplier,)).fetchone()
    if row is None:
        return None
    return {"multiplier": int(row["multiplier"]), "chance": float(row["chance"]), "price": int(row["price"])}

def check_ton_transaction(comment: str, expected_amount_ton: float) -> bool:
    try:
        url = f"https://toncenter.com/api/v2/getTransactions"
        params = {
            "address": config.TON_WALLET,
            "limit": 100,
            "archival": "true"
        }
        headers = {"X-API-Key": config.TON_API_KEY}
        response = requests.get(url, params=params, headers=headers, timeout=10)
        if response.status_code != 200:
            print(f"TonCenter API error: {response.status_code}")
            return False
        data = response.json()
        if not data.get("ok"):
            return False
        expected_nanotons = int(expected_amount_ton * 1e9)
        tolerance = int(expected_nanotons * 0.01)
        for tx in data.get("result", []):
            if tx.get("in_msg"):
                msg = tx["in_msg"]
                destination = msg.get("destination", "")
                if destination != config.TON_WALLET:
                    continue
                value = int(msg.get("value", 0))
                if abs(value - expected_nanotons) > tolerance:
                    continue
                if tx.get("transaction_type") != "trans_ord":
                    continue
                message_text = msg.get("message", "")
                if comment in message_text:
                    return True
                tx_data = str(tx.get("data", ""))
                if comment in tx_data:
                    return True
                if comment in str(tx):
                    return True
        return False
    except Exception as e:
        print(f"Error checking TON transaction: {e}")
        return False

try:
    from pytoniq import LiteBalancer, WalletV4R2
    PYTONIQ_AVAILABLE = True
except ImportError:
    PYTONIQ_AVAILABLE = False
    print("⚠️ pytoniq не установлен. Вывод TON будет недоступен.")
    print("   Установите: pip install pytoniq")

async def send_ton_async(to_address: str, amount_ton: float, comment: str = "") -> str | None:
    if not PYTONIQ_AVAILABLE:
        print("❌ pytoniq не установлен")
        return None
    
    mnemonic_str = config.TON_MNEMONIC
    if not mnemonic_str:
        print("❌ TON_MNEMONIC не задана в config.py")
        return None
    
    try:
        mnemonic = mnemonic_str.strip().split()
        if len(mnemonic) != 24:
            print(f"❌ Неверное количество слов в seed-фразе: {len(mnemonic)}")
            return None
        
        async with LiteBalancer.from_mainnet_config() as provider:
            wallet = await WalletV4R2.from_mnemonic(provider, mnemonic)
            
            amount_nanoton = int(amount_ton * 1e9)
            
            tx_hash = await wallet.transfer(
                destination=to_address,
                amount=amount_nanoton,
                comment=comment
            )
            
            print(f"✅ TON отправлены: {amount_ton} TON -> {to_address}")
            print(f"   Хеш транзакции: {tx_hash}")
            print(f"   Комментарий: {comment}")
            
            return str(tx_hash)
    except Exception as e:
        print(f"❌ Ошибка отправки TON: {e}")
        return None

def send_ton_sync(to_address: str, amount_ton: float, comment: str = "") -> str | None:
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, send_ton_async(to_address, amount_ton, comment))
                return future.result()
        return loop.run_until_complete(send_ton_async(to_address, amount_ton, comment))
    except RuntimeError:
        return asyncio.run(send_ton_async(to_address, amount_ton, comment))

@app.route("/")
def serve_frontend():
    return send_from_directory(BASE_DIR, "index.html")

@app.route('/img/<path:filename>')
def serve_img(filename):
    return send_from_directory(os.path.join(BASE_DIR, 'img'), filename)

@app.route("/api/state", methods=["GET"])
@require_telegram_auth
def api_state(telegram_id):
    username = request.args.get("username")
    first_name = request.args.get("first_name")
    with get_connection() as conn:
        user = get_or_create_user_by_telegram_id(conn, telegram_id, username, first_name)
        if user["banned"]:
            return jsonify({"success": False, "error": "User is banned"}), 403
        cases = fetch_cases(conn)
        upgrades = fetch_upgrades(conn)
        history = fetch_history(conn, int(user["id"]))
        stats = get_user_stats(conn, int(user["id"]))
        rate = get_active_exchange_rate(conn)
        flags = get_event_flags(conn)
    return jsonify({
        "success": True,
        "user": {**row_to_dict(user), **stats},
        "cases": cases,
        "upgrades": upgrades,
        "history": history,
        "exchange_rate": rate,
        "event_flags": flags,
    })

@app.route("/api/open_case", methods=["POST"])
@require_telegram_auth
@limiter.limit("1 per second")
def api_open_case(telegram_id):
    payload = request.get_json(silent=True) or {}
    case_id = payload.get("case_id")
    try:
        upgrade_multiplier = int(payload.get("upgrade_multiplier", 1))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid upgrade_multiplier"}), 400
    if not case_id or not isinstance(case_id, str):
        return jsonify({"success": False, "error": "Invalid case_id"}), 400
    if upgrade_multiplier not in [1, 2, 3, 5]:
        return jsonify({"success": False, "error": "Invalid upgrade_multiplier"}), 400

    with get_connection() as conn:
        try:
            conn.execute("BEGIN IMMEDIATE")
            if is_user_banned(conn, telegram_id):
                conn.rollback()
                return jsonify({"success": False, "error": "User is banned"}), 403
            user = get_or_create_user_by_telegram_id(conn, telegram_id)
            case_row = conn.execute("SELECT id, name, price FROM cases WHERE id = ? AND is_active = 1", (case_id,)).fetchone()
            if case_row is None:
                conn.rollback()
                return jsonify({"success": False, "error": "Case not found"}), 404
            upgrade = resolve_upgrade(conn, upgrade_multiplier)
            if upgrade is None:
                conn.rollback()
                return jsonify({"success": False, "error": "Unsupported upgrade"}), 400
            total_cost = int(case_row["price"]) + int(upgrade["price"])
            if int(user["balance"]) < total_cost:
                conn.rollback()
                return jsonify({"success": False, "error": "Insufficient balance"}), 402
            items = conn.execute("SELECT * FROM items WHERE case_id = ? ORDER BY id", (case_id,)).fetchall()
            flags = get_event_flags(conn)
            seed = secrets.token_hex(16)
            seed_hash = hashlib.sha256(seed.encode("utf-8")).hexdigest()
            nonce = secrets.randbelow(1_000_000_000)
            salt = f"{telegram_id}:{case_id}:{upgrade_multiplier}:{time.time_ns()}:{nonce}"
            
            selected_item, item_roll = pick_item_with_flags(items, flags, f"{seed}:{salt}:item")
            
            if upgrade_multiplier == 1:
                success = True
                upgrade_roll = 0.0
            else:
                upgrade_roll = deterministic_roll(f"{seed}:{salt}:upgrade")
                success = upgrade_roll <= float(upgrade["chance"]) / 100.0
            base_item_value = int(selected_item["value"])
            won_value = base_item_value * upgrade_multiplier if success else 0
            status = "win" if success else "lose"
            won_item_name = selected_item["item_name"] if success else None
            new_balance = int(user["balance"]) - total_cost
            timestamp = now_iso()
            conn.execute(
                "UPDATE users SET balance = ?, last_active = ?, total_opens = total_opens + 1 WHERE id = ?",
                (new_balance, timestamp, user["id"]),
            )
            
            if success:
                conn.execute(
                    "UPDATE users SET total_wins = total_wins + 1, total_won = total_won + ? WHERE id = ?",
                    (won_value, user["id"]),
                )
                conn.execute(
                    "INSERT INTO user_inventory (user_id, item_name, value, file, rarity, rarity_ru, case_id, obtained_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], selected_item["item_name"], base_item_value, 
                    selected_item["file"] or f"{selected_item['item_name'].replace(' ', '_')}.gif",
                    selected_item["rarity"] or "common",
                    selected_item["rarity_ru"] or "Обычный",
                    case_id, timestamp),
                )
            conn.execute(
                "INSERT INTO open_history (user_id, case_id, upgrade_multiplier, won_item, won_value, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user["id"], case_id, upgrade_multiplier, won_item_name, won_value, status, timestamp),
            )
            conn.commit()
            return jsonify({
                "success": True,
                "result": {
                    "status": status,
                    "case_id": case_id,
                    "case_name": case_row["name"],
                    "upgrade_multiplier": upgrade_multiplier,
                    "total_cost": total_cost,
                    "won_item": won_item_name,
                    "won_value": won_value,
                    "new_balance": new_balance,
                    "item": {
                        "item_name": selected_item["item_name"],
                        "value": base_item_value,
                        "file": selected_item["file"] or f"{selected_item['item_name'].replace(' ', '_')}.gif",
                        "rarity": selected_item["rarity"] or "common",
                        "rarity_ru": selected_item["rarity_ru"] or "Обычный",
                    },
                    "seed": seed,
                    "seed_hash": seed_hash,
                    "nonce": nonce,
                },
            })
        except sqlite3.Error as exc:
            conn.rollback()
            return jsonify({"success": False, "error": f"DB error: {exc}"}), 500

@app.route("/api/history", methods=["GET"])
@require_telegram_auth
def api_history(telegram_id):
    with get_connection() as conn:
        if is_user_banned(conn, telegram_id):
            return jsonify({"success": False, "error": "User is banned"}), 403
        user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()
        if user is None:
            return jsonify({"success": True, "history": []})
        history = fetch_history(conn, int(user["id"]), limit=25)
    return jsonify({"success": True, "history": history})

@app.route("/api/deposit", methods=["POST"])
@require_telegram_auth
def api_deposit(telegram_id):
    payload = request.get_json(silent=True) or {}
    try:
        amount_ton = float(payload.get("amount_ton", 0))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid amount"}), 400
    if amount_ton <= 0:
        return jsonify({"success": False, "error": "Amount must be positive"}), 400
    max_deposit = getattr(config, 'MAX_DEPOSIT_TON', 10)
    if amount_ton > max_deposit:
        return jsonify({"success": False, "error": f"Maximum deposit is {max_deposit} TON"}), 400
    with get_connection() as conn:
        if is_user_banned(conn, telegram_id):
            return jsonify({"success": False, "error": "User is banned"}), 403
        user = get_or_create_user_by_telegram_id(conn, telegram_id)
        comment = f"GIFT-{secrets.token_hex(8)}"
        amount_stars = calculate_stars(conn, amount_ton)
        rate = get_active_exchange_rate(conn)
        conn.execute(
            "INSERT INTO deposits (user_id, amount_ton, amount_stars, comment, created_at) VALUES (?, ?, ?, ?, ?)",
            (user["id"], amount_ton, amount_stars, comment, now_iso()),
        )
        conn.commit()
        payment_link = f"ton://transfer/{config.TON_WALLET}?amount={int(amount_ton * 1e9)}&text={comment}"
        return jsonify({
            "success": True,
            "payment_link": payment_link,
            "comment": comment,
            "amount_ton": amount_ton,
            "amount_stars": amount_stars,
            "rate": rate,
        })

@app.route("/api/check_deposit", methods=["POST"])
@require_telegram_auth
def api_check_deposit(telegram_id):
    payload = request.get_json(silent=True) or {}
    comment = payload.get("comment")
    if not comment:
        return jsonify({"success": False, "error": "Comment is required"}), 400
    with get_connection() as conn:
        deposit = conn.execute("SELECT * FROM deposits WHERE comment = ? AND status = 'pending'", (comment,)).fetchone()
        if not deposit:
            return jsonify({"success": False, "error": "Deposit not found"}), 404
        paid = check_ton_transaction(comment, deposit["amount_ton"])
        if paid:
            conn.execute("UPDATE deposits SET status = 'completed' WHERE id = ?", (deposit["id"],))
            conn.execute(
                "UPDATE users SET balance = balance + ?, total_deposited = total_deposited + ? WHERE id = ?",
                (deposit["amount_stars"], deposit["amount_stars"], deposit["user_id"]),
            )
            conn.commit()
            user = conn.execute("SELECT balance FROM users WHERE id = ?", (deposit["user_id"],)).fetchone()
            return jsonify({
                "success": True,
                "paid": True,
                "new_balance": user["balance"],
                "amount_stars": deposit["amount_stars"],
            })
        return jsonify({"success": True, "paid": False})

@app.route("/api/inventory", methods=["GET"])
@require_telegram_auth
def api_inventory(telegram_id):
    with get_connection() as conn:
        if is_user_banned(conn, telegram_id):
            return jsonify({"success": False, "error": "User is banned"}), 403
        user = conn.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()
        if not user:
            return jsonify({"success": True, "inventory": []})
        items = conn.execute(
            "SELECT * FROM user_inventory WHERE user_id = ? ORDER BY id DESC",
            (user["id"],)
        ).fetchall()
        return jsonify({
            "success": True,
            "inventory": [dict(item) for item in items]
        })

@app.route("/api/sell_item", methods=["POST"])
@require_telegram_auth
def api_sell_item(telegram_id):
    payload = request.get_json(silent=True) or {}
    item_id = payload.get("item_id")
    if not item_id:
        return jsonify({"success": False, "error": "item_id is required"}), 400
    try:
        item_id = int(item_id)
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid item_id"}), 400
    with get_connection() as conn:
        if is_user_banned(conn, telegram_id):
            return jsonify({"success": False, "error": "User is banned"}), 403
        user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        item = conn.execute(
            "SELECT * FROM user_inventory WHERE id = ? AND user_id = ?",
            (item_id, user["id"])
        ).fetchone()
        if not item:
            return jsonify({"success": False, "error": "Item not found in your inventory"}), 404
        item_value = int(item["value"])
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM user_inventory WHERE id = ?", (item_id,))
            conn.execute(
                "UPDATE users SET balance = balance + ? WHERE id = ?",
                (item_value, user["id"])
            )
            conn.commit()
            new_balance = conn.execute("SELECT balance FROM users WHERE id = ?", (user["id"],)).fetchone()["balance"]
            return jsonify({
                "success": True,
                "sold_item": {
                    "item_name": item["item_name"],
                    "value": item_value,
                },
                "new_balance": new_balance,
            })
        except sqlite3.Error as exc:
            conn.rollback()
            return jsonify({"success": False, "error": f"DB error: {exc}"}), 500

@app.route("/api/withdraw", methods=["POST"])
@require_telegram_auth
def api_withdraw(telegram_id):
    payload = request.get_json(silent=True) or {}
    ton_address = payload.get("ton_address", "").strip()
    if not ton_address:
        return jsonify({"success": False, "error": "TON address is required"}), 400
    try:
        stars_amount = int(payload.get("stars_amount", 0))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid stars amount"}), 400
    if stars_amount <= 0:
        return jsonify({"success": False, "error": "Amount must be positive"}), 400
    min_withdraw = getattr(config, 'MIN_WITHDRAW_STARS', 100)
    if stars_amount < min_withdraw:
        return jsonify({"success": False, "error": f"Minimum withdraw is {min_withdraw} ⭐"}), 400
    with get_connection() as conn:
        if is_user_banned(conn, telegram_id):
            return jsonify({"success": False, "error": "User is banned"}), 403
        user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        if int(user["balance"]) < stars_amount:
            return jsonify({"success": False, "error": "Insufficient balance"}), 402
        rate = get_active_exchange_rate(conn)
        ton_amount = (stars_amount / rate["stars_amount"]) * rate["ton_amount"]
        ton_amount = round(ton_amount, 9)
        withdraw_fee_percent = getattr(config, 'WITHDRAW_FEE_PERCENT', 0)
        fee_ton = round(ton_amount * withdraw_fee_percent / 100, 9)
        ton_to_send = round(ton_amount - fee_ton, 9)
        if ton_to_send <= 0:
            return jsonify({"success": False, "error": "Amount too small after fee"}), 400
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "UPDATE users SET balance = balance - ? WHERE id = ?",
                (stars_amount, user["id"])
            )
            timestamp = now_iso()
            conn.execute(
                """INSERT INTO withdraws 
                   (user_id, ton_address, stars_amount, ton_amount, fee_ton, ton_to_send, status, created_at) 
                   VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)""",
                (user["id"], ton_address, stars_amount, ton_amount, fee_ton, ton_to_send, timestamp)
            )
            withdraw_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
            
            comment = f"GiftRunner-Withdraw-{withdraw_id}"
            tx_hash = send_ton_sync(ton_address, ton_to_send, comment)
            
            if tx_hash:
                conn.execute(
                    "UPDATE withdraws SET status = 'completed', tx_hash = ? WHERE id = ?",
                    (tx_hash, withdraw_id)
                )
                conn.commit()
                new_balance = conn.execute("SELECT balance FROM users WHERE id = ?", (user["id"],)).fetchone()["balance"]
                return jsonify({
                    "success": True,
                    "withdraw": {
                        "id": withdraw_id,
                        "ton_address": ton_address,
                        "stars_amount": stars_amount,
                        "ton_amount": ton_amount,
                        "fee_ton": fee_ton,
                        "ton_to_send": ton_to_send,
                        "tx_hash": tx_hash,
                        "status": "completed",
                        "rate": rate,
                    },
                    "new_balance": new_balance,
                })
            else:
                conn.execute(
                    "UPDATE withdraws SET status = 'failed' WHERE id = ?",
                    (withdraw_id,)
                )
                conn.execute(
                    "UPDATE users SET balance = balance + ? WHERE id = ?",
                    (stars_amount, user["id"])
                )
                conn.commit()
                new_balance = conn.execute("SELECT balance FROM users WHERE id = ?", (user["id"],)).fetchone()["balance"]
                return jsonify({
                    "success": False,
                    "error": "TON transaction failed. Balance restored.",
                    "new_balance": new_balance,
                }), 500
        except sqlite3.Error as exc:
            conn.rollback()
            return jsonify({"success": False, "error": f"DB error: {exc}"}), 500

@app.route("/api/withdraw_rate", methods=["GET"])
@require_telegram_auth
def api_withdraw_rate(telegram_id):
    with get_connection() as conn:
        if is_user_banned(conn, telegram_id):
            return jsonify({"success": False, "error": "User is banned"}), 403
        rate = get_active_exchange_rate(conn)
        fee = getattr(config, 'WITHDRAW_FEE_PERCENT', 0)
        min_wd = getattr(config, 'MIN_WITHDRAW_STARS', 100)
        return jsonify({
            "success": True,
            "rate": rate,
            "fee_percent": fee,
            "min_withdraw_stars": min_wd,
        })

@app.route("/api/event_flags", methods=["GET"])
def api_get_event_flags():
    with get_connection() as conn:
        flags = get_event_flags(conn)
        return jsonify({
            "success": True,
            "flags": flags
        })

class DepositStates(StatesGroup):
    waiting_amount = State()

class AdminStates(StatesGroup):
    waiting_user_for_balance = State()
    waiting_balance_amount = State()
    waiting_user_for_ban = State()
    waiting_broadcast_message = State()
    waiting_broadcast_button = State()
    waiting_exchange_rate = State()

try:
    bot = Bot(token=config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
except TokenValidationError:
    print("📛 Недействительный токен бота")

storage = MemoryStorage()
dp = Dispatcher(storage=storage)
router = Router()

def get_photo():
    return FSInputFile('img/LogoPanel.png')

def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Открыть мини-апп", web_app=WebAppInfo(url=WEB_APP_URL))],
        [InlineKeyboardButton(text="👤 Профиль", callback_data="profile"),
        InlineKeyboardButton(text="💰 Баланс", callback_data="balance")],
    ])

def get_owner_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats"),
        InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users_list"),
        InlineKeyboardButton(text="📨 Рассылка", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="🔨 Бан | Разбан", callback_data="admin_ban_menu"),
        InlineKeyboardButton(text="💳 Выдать | Забрать баланс", callback_data="admin_balance_menu")],
        [InlineKeyboardButton(text="⚙️ Флаги дропа", callback_data="admin_flags_menu"),
        InlineKeyboardButton(text="💱 Курс обмена", callback_data="admin_exchange_menu")]
    ])

@router.message(Command("start"))
async def cmd_start(message: Message):
    with get_connection() as conn:
        user = get_or_create_user_by_telegram_id(
            conn,
            message.from_user.id,
            message.from_user.username or "",
            message.from_user.first_name or ""
        )
        if user["banned"]:
            await message.answer(
                "🚫 <b>Вы заблокированы</b>\n\n"
                "Доступ к GiftRunner ограничен. Если вы считаете это ошибкой, обратитесь к администратору.",
                parse_mode="HTML"
            )
            return
    await message.answer(
        "🎁 <b>Добро пожаловать в GiftRunner!</b>\n\n"
        "Здесь вы можете получить удовольствие, а также поднять много бабла на прокрутке рулеток 🎰\n\n"
        "Выберите действие:",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )

@router.message(Command("thebest"))
async def cmd_owner(message: Message):
    if message.from_user.id != config.ADMIN_ID:
        await message.answer("❌ Такому бездарю как ты - эта команда не доступна")
        return
    await message.answer(
        "🛡️ <b>Админ панель</b>\n\nВыберите действие:",
        reply_markup=get_owner_keyboard(),
        parse_mode="HTML"
    )

@router.message(Command("ping"))
async def cmd_ping_cloudpub(message: Message):
    if FOR_PING is True:
        try:
            latency_us = conn.ping()
            latency_ms = latency_us / 1000.0
            await message.answer(f"<b>CloudPub Пинг: <code>{latency_ms:.2f}</code>мс</b>")
        except CloudPubError as error:
            print(f"❌ Ошибка: {error}")
    elif FOR_PING is None or FOR_PING is False:
        await message.answer("<b>❌ Проверка пинга недоступна</b>")
        return
    else:
        await message.answer("<b>❌ Че-то не так</b>")
        return

@router.message(Command("zxc"))
async def cmd_poshalko(message: Message):
    await message.answer("""<b>1000-7</b>""")

@router.message(Command("L"))
async def cmd_lawliet(message: Message):
    await message.answer("""<b>Lawliet более известный как L (яп. エル)(«Свет закона») — один из главных героев аниме и манги «Тетрадь Смерти». Считается лучшим детективом мира, расследует дело серийного убийцы по прозвищу «Кира»</b>""")

@router.message(Command("Light"))
async def cmd_light(message: Message):
    await message.answer("""<b>Ягами Лайт (яп. 夜神月)(«Справедливость») — главный герой серии «Тетрадь Смерти». После обнаружения тетради смерти он решает использовать её, чтобы избавить мир от преступников. Его убийства в конце концов были названы японцами работой «Киры»</b>""")

def check_ban_decorator(func):
    async def wrapper(callback: CallbackQuery, *args, **kwargs):
        with get_connection() as conn:
            if is_user_banned(conn, callback.from_user.id):
                await callback.answer("🚫 Вы заблокированы", show_alert=True)
                return
        return await func(callback, *args, **kwargs)
    return wrapper

@router.callback_query(F.data == "profile")
@check_ban_decorator
async def cmd_profile(callback: CallbackQuery, **kwargs):
    with get_connection() as conn:
        user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (callback.from_user.id,)).fetchone()
        if not user:
            await callback.message.edit_text("❌ Профиль не найден. Откройте мини-апп для регистрации.")
            return
        stats = get_user_stats(conn, user["id"])
        text = (
            f"👤 <b>Профиль</b>\n\n"
            f"🆔 <b>ID:</b> {callback.from_user.id}\n"
            f"📛 <b>Имя:</b> {user['first_name'] or 'Не указано'}\n"
            f"💰 <b>Баланс:</b> {stats['balance']} ⭐\n\n"
            f"🎰 <b>Открыто кейсов:</b> {stats['total_opens']}\n"
            f"🏆 <b>Побед:</b> {stats['total_wins']}\n"
            f"💵 <b>Выиграно:</b> {stats['total_won']} ⭐\n\n"
            f"💎 <b>Депозитов:</b> {stats['total_deposited']} ⭐\n"
            f"🎒 <b>Предметов в инвентаре:</b> {len(stats['inventory'])}"
        )
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💳 Пополнить баланс", callback_data="deposit")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")],
        ])
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "balance")
@check_ban_decorator
async def cmd_balance(callback: CallbackQuery, **kwargs):
    with get_connection() as conn:
        user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (callback.from_user.id,)).fetchone()
        if not user:
            await callback.message.edit_text("❌ Профиль не найден.")
            return
        text = f"💰 <b>Ваш баланс:</b> {user['balance']} ⭐\n\nХотите пополнить?"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💳 Пополнить баланс", callback_data="deposit")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")],
        ])
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "deposit")
@check_ban_decorator
async def cmd_deposit_start(callback: CallbackQuery, state: FSMContext, **kwargs):
    with get_connection() as conn:
        rate = get_active_exchange_rate(conn)
    await callback.message.edit_text(
        "💎 <b>Пополнение баланса</b>\n\n"
        f"📊 <b>Текущий курс:</b> {rate['ton_amount']} TON = {rate['stars_amount']} ⭐\n\n"
        "Введите сумму пополнения в TON:",
        parse_mode="HTML"
    )
    await state.set_state(DepositStates.waiting_amount)
    await callback.answer()

@router.message(DepositStates.waiting_amount)
async def process_deposit_amount(message: Message, state: FSMContext):
    with get_connection() as conn:
        if is_user_banned(conn, message.from_user.id):
            await message.answer("🚫 Вы заблокированы и не можете пополнять баланс.")
            await state.clear()
            return
    try:
        amount = float(message.text)
        if amount <= 0:
            raise ValueError
        max_deposit = getattr(config, 'MAX_DEPOSIT_TON', 10)
        if amount > max_deposit:
            await message.answer(f"❌ Максимальная сумма пополнения: {max_deposit} TON")
            await state.set_state(DepositStates.waiting_amount)
            return
        comment = f"GIFT-{secrets.token_hex(8)}"
        with get_connection() as conn:
            user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (message.from_user.id,)).fetchone()
            if not user:
                await message.answer("❌ Сначала откройте мини-апп для регистрации.")
                await state.clear()
                return
            amount_stars = calculate_stars(conn, amount)
            rate = get_active_exchange_rate(conn)
            conn.execute(
                "INSERT INTO deposits (user_id, amount_ton, amount_stars, comment, created_at) VALUES (?, ?, ?, ?, ?)",
                (user["id"], amount, amount_stars, comment, now_iso()),
            )
            conn.commit()
        payment_link = f"ton://transfer/{config.TON_WALLET}?amount={int(amount * 1e9)}&text={comment}"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💎 Оплатить", url=payment_link)],
            [InlineKeyboardButton(text="✅ Проверить оплату", callback_data=f"check_payment_{comment}")],
        ])
        await message.answer(
            "✅ <b>Счет создан</b>\n\n"
            f"💎 Сумма: <b>{amount:.2f} TON</b>\n"
            f"⭐ К зачислению: <b>{amount_stars} ⭐</b>\n"
            f"📊 Курс: <b>{rate['ton_amount']} TON = {rate['stars_amount']} ⭐</b>\n\n"
            "Оплатите и нажмите «Проверить оплату»",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        await state.clear()
    except ValueError:
        await message.answer("❌ Введите корректную сумму.")

@router.callback_query(F.data.startswith("check_payment_"))
async def check_payment(callback: CallbackQuery):
    with get_connection() as conn:
        if is_user_banned(conn, callback.from_user.id):
            await callback.answer("🚫 Вы заблокированы", show_alert=True)
            return
    comment = callback.data.replace("check_payment_", "")
    with get_connection() as conn:
        deposit = conn.execute("SELECT * FROM deposits WHERE comment = ? AND status = 'pending'", (comment,)).fetchone()
        if not deposit:
            await callback.answer("❌ Счет не найден", show_alert=True)
            return
        paid = check_ton_transaction(comment, deposit["amount_ton"])
        if paid:
            conn.execute("UPDATE deposits SET status = 'completed' WHERE id = ?", (deposit["id"],))
            conn.execute(
                "UPDATE users SET balance = balance + ?, total_deposited = total_deposited + ? WHERE id = ?",
                (deposit["amount_stars"], deposit["amount_stars"], deposit["user_id"]),
            )
            conn.commit()
            user = conn.execute("SELECT balance FROM users WHERE id = ?", (deposit["user_id"],)).fetchone()
            await callback.message.edit_text(
                f"✅ <b>Оплата успешна!</b>\n\n"
                f"Зачислено: <b>{deposit['amount_stars']} ⭐</b>\n"
                f"Баланс: <b>{user['balance']} ⭐</b>",
                parse_mode="HTML"
            )
        else:
            await callback.answer("⏳ Оплата еще не поступила. Проверьте сумму и комментарий.", show_alert=True)

@router.callback_query(F.data == "back_to_main")
@check_ban_decorator
async def back_to_main(callback: CallbackQuery, **kwargs):
    await callback.message.edit_text(
        "🎁 <b>Добро пожаловать в GiftRunner!</b>\n\n"
        "Здесь вы можете получить удовольствие, а также поднять немного бабла на прокрутке рулеток 🎰\n\n"
        "Выберите действие:",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "admin_exchange_menu")
async def admin_exchange_menu(callback: CallbackQuery):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    with get_connection() as conn:
        rates = conn.execute("SELECT * FROM exchange_rates ORDER BY id DESC LIMIT 5").fetchall()
        active_rate = get_active_exchange_rate(conn)
        text = (
            "💱 <b>Управление курсом обмена</b>\n\n"
            f"📊 <b>Текущий курс:</b> {active_rate['ton_amount']} TON = {active_rate['stars_amount']} ⭐\n\n"
            "<b>Последние курсы:</b>\n"
        )
        for r in rates:
            text += f"• {r['ton_amount']} TON = {r['stars_amount']} ⭐ ({'Активен' if r['is_active'] else 'Неактивен'})\n"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Изменить курс", callback_data="admin_set_exchange")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")],
        ])
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "admin_set_exchange")
async def admin_set_exchange(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    await callback.message.edit_text(
        "💱 <b>Установка нового курса</b>\n\n"
        "Введите курс в формате:\n<code>сумма_ton|сумма_звезд</code>\n\n"
        "Например: <code>0.5|100</code> (0.5 ton = 100 ⭐)\n"
        "<code>1|250</code> (1 ton = 250 ⭐)",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_exchange_rate)
    await callback.answer()

@router.message(AdminStates.waiting_exchange_rate)
async def process_exchange_rate(message: Message, state: FSMContext):
    if message.from_user.id != config.ADMIN_ID:
        await state.clear()
        return
    try:
        parts = message.text.strip().split("|")
        if len(parts) != 2:
            raise ValueError("Неверный формат")
        ton_amount = float(parts[0].strip())
        stars_amount = int(parts[1].strip())
        if ton_amount <= 0 or stars_amount <= 0:
            raise ValueError("Суммы должны быть положительными")
        with get_connection() as conn:
            conn.execute("UPDATE exchange_rates SET is_active = 0")
            conn.execute(
                "INSERT INTO exchange_rates (ton_amount, stars_amount, is_active, created_at) VALUES (?, ?, 1, ?)",
                (ton_amount, stars_amount, now_iso())
            )
            conn.commit()
        await message.answer(
            f"✅ <b>Курс обновлен!</b>\n\n"
            f"📊 Новый курс: <b>{ton_amount} TON = {stars_amount} ⭐</b>",
            parse_mode="HTML"
        )
    except (ValueError, IndexError):
        await message.answer("❌ Неверный формат. Используйте: <code>0.5|100</code>", parse_mode="HTML")
    await state.clear()

@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    with get_connection() as conn:
        stats = get_stats(conn)
        rate = get_active_exchange_rate(conn)
        text = (
            "📊 <b>Статистика GiftRunner</b>\n\n"
            f"👥 <b>Пользователей:</b> {stats['total_users']}\n"
            f"🎰 <b>Открытий кейсов:</b> {stats['total_opens']}\n"
            f"💎 <b>Депозитов:</b> {stats['total_deposits']}\n"
            f"💰 <b>Сумма депозитов:</b> {stats['total_deposited']} ⭐\n"
            f"🔄 <b>Оборот:</b> {stats['total_turnover']} ⭐\n"
            f"🏆 <b>Выигрышей:</b> {stats['total_wins']}\n\n"
            f"💱 <b>Курс:</b> {rate['ton_amount']} TON = {rate['stars_amount']} ⭐"
        )
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")],
        ])
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "admin_users_list")
async def admin_users_list(callback: CallbackQuery):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    with get_connection() as conn:
        users = conn.execute("SELECT id, username, first_name, telegram_id, balance, banned FROM users ORDER BY id DESC LIMIT 20").fetchall()
        if not users:
            await callback.message.edit_text("👥 Нет пользователей")
            return
        buttons = []
        for user in users:
            status = "🔴" if user["banned"] else "🟢"
            display_name = user['username'] or f"ID:{user['telegram_id']}"
            buttons.append([InlineKeyboardButton(
                text=f"{status} {display_name} | {user['balance']} ⭐",
                callback_data=f"admin_user_detail_{user['id']}"
            )])
        buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")])
        await callback.message.edit_text(
            "👥 <b>Список пользователей</b>",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
            parse_mode="HTML"
        )
    await callback.answer()

@router.callback_query(F.data.startswith("admin_user_detail_"))
async def admin_user_detail(callback: CallbackQuery):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    user_id = int(callback.data.replace("admin_user_detail_", ""))
    with get_connection() as conn:
        stats = get_user_stats(conn, user_id)
        if not stats:
            await callback.answer("Пользователь не найден")
            return
        text = (
            f"👤 <b>Детальная статистика</b>\n\n"
            f"📛 <b>Имя:</b> {stats['first_name'] or 'Не указано'}\n"
            f"🆔 <b>Telegram ID:</b> {stats['telegram_id']}\n"
            f"🏷️ <b>Username:</b> @{stats['username'] or 'Нет'}\n"
            f"💰 <b>Баланс:</b> {stats['balance']} ⭐\n"
            f"🎰 <b>Открытий:</b> {stats['total_opens']}\n"
            f"🏆 <b>Побед:</b> {stats['total_wins']}\n"
            f"💵 <b>Выиграно:</b> {stats['total_won']} ⭐\n"
            f"💎 <b>Депозитов:</b> {stats['total_deposited']} ⭐\n"
            f"🎒 <b>Предметов:</b> {len(stats['inventory'])}\n"
            f"🚫 <b>Статус:</b> {'🔴 Забанен' if stats['banned'] else '🟢 Активен'}"
        )
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💳 Изменить баланс", callback_data=f"admin_set_balance_{user_id}")],
            [InlineKeyboardButton(text="🔨 Бан | Разбан", callback_data=f"admin_toggle_ban_{user_id}")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_users_list")],
        ])
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "admin_flags_menu")
async def admin_flags_menu(callback: CallbackQuery):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    with get_connection() as conn:
        conn.execute("INSERT OR IGNORE INTO event_flags (id, flag_100_super, flag_100_legendary, flag_double, flag_trible) VALUES (1, 0, 0, 0, 0)")
        flags = conn.execute("SELECT * FROM event_flags LIMIT 1").fetchone()
        text = (
            "⚙️ <b>Флаги дропа</b>\n\n"
            f"100% Супер-Легендарный: {'✅' if flags['flag_100_super'] else '❌'}\n"
            f"100% Легендарный: {'✅' if flags['flag_100_legendary'] else '❌'}\n"
            f"Двойные шансы: {'✅' if flags['flag_double'] else '❌'}\n"
            f"Тройные шансы: {'✅' if flags['flag_trible'] else '❌'}"
        )
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="100% Супер-Лег", callback_data="admin_toggle_flag_100_super")],
            [InlineKeyboardButton(text="100% Легендарка", callback_data="admin_toggle_flag_100_legendary")],
            [InlineKeyboardButton(text="Двойные шансы", callback_data="admin_toggle_flag_double")],
            [InlineKeyboardButton(text="Тройные шансы", callback_data="admin_toggle_flag_trible")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")],
        ])
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data.startswith("admin_toggle_flag_"))
async def admin_toggle_flag(callback: CallbackQuery):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    flag = callback.data.replace("admin_toggle_flag_", "")
    with get_connection() as conn:
        if flag in ["double", "trible"]:
            other = "flag_trible" if flag == "double" else "flag_double"
            conn.execute(f"UPDATE event_flags SET {other} = 0")
        if flag in ["100_super", "100_legendary"]:
            other_100 = "flag_100_legendary" if flag == "100_super" else "flag_100_super"
            conn.execute(f"UPDATE event_flags SET {other_100} = 0, flag_double = 0, flag_trible = 0")
        elif flag in ["double", "trible"]:
            conn.execute("UPDATE event_flags SET flag_100_super = 0, flag_100_legendary = 0")
        conn.execute(f"UPDATE event_flags SET flag_{flag} = CASE WHEN flag_{flag} = 0 THEN 1 ELSE 0 END")
        conn.commit()
    await admin_flags_menu(callback)

@router.callback_query(F.data.startswith("admin_toggle_ban_"))
async def admin_toggle_ban(callback: CallbackQuery):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    user_id = int(callback.data.replace("admin_toggle_ban_", ""))
    with get_connection() as conn:
        user = conn.execute("SELECT id, first_name, username, banned FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            await callback.answer("Пользователь не найден", show_alert=True)
            return
        new_ban = 0 if user["banned"] else 1
        conn.execute("UPDATE users SET banned = ? WHERE id = ?", (new_ban, user_id))
        conn.commit()
        display_name = user['first_name'] or user['username'] or f"ID:{user_id}"
        action = "забанен 🔴" if new_ban else "разбанен 🟢"
        await callback.answer(f"{display_name} {action}", show_alert=True)

@router.callback_query(F.data.startswith("admin_set_balance_"))
async def admin_set_balance(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    user_id = int(callback.data.replace("admin_set_balance_", ""))
    with get_connection() as conn:
        user = conn.execute("SELECT id, first_name, username, balance FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            await callback.answer("Пользователь не найден", show_alert=True)
            return
        await state.update_data(balance_user_id=user_id)
        display_name = user['first_name'] or user['username'] or f"ID:{user_id}"
        await callback.message.edit_text(
            f"💳 <b>Изменение баланса</b>\n\n"
            f"👤 {display_name}\n"
            f"💰 Текущий: {user['balance']} ⭐\n\n"
            f"Введите сумму и действие:\n"
            f"<code>сумма даровать</code> - выдать\n"
            f"<code>сумма стереть</code> - забрать\n\n"
            f"Пример: <code>1000 даровать</code>",
            parse_mode="HTML"
        )
        await state.set_state(AdminStates.waiting_balance_amount)
    await callback.answer()

@router.callback_query(F.data == "admin_balance_menu")
async def admin_balance_menu(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    await callback.message.edit_text(
        "💳 <b>Управление балансом</b>\n\nВведите Telegram ID пользователя:",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_user_for_balance)
    await callback.answer()

@router.message(AdminStates.waiting_user_for_balance)
async def process_balance_user(message: Message, state: FSMContext):
    if message.from_user.id != config.ADMIN_ID:
        return
    try:
        target_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите корректный Telegram ID")
        await state.set_state(AdminStates.waiting_user_for_balance)
        return
    with get_connection() as conn:
        user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (target_id,)).fetchone()
        if not user:
            await message.answer("❌ Пользователь не найден")
            await state.clear()
            return
        await state.update_data(balance_user_id=user["id"])
        display_name = user['username'] or user['first_name'] or f"ID:{target_id}"
        await message.answer(
            f"👤 @{display_name}\n"
            f"💰 Баланс: <b>{user['balance']} ⭐</b>\n\n"
            f"Введите сумму и действие:\n"
            f"<code>сумма даровать</code> — выдать\n"
            f"<code>сумма стереть</code> — забрать\n\n"
            f"Пример: <code>1000 даровать</code>",
            parse_mode="HTML"
        )
        await state.set_state(AdminStates.waiting_balance_amount)

@router.message(AdminStates.waiting_balance_amount)
async def process_balance_amount(message: Message, state: FSMContext):
    if message.from_user.id != config.ADMIN_ID:
        return
    try:
        parts = message.text.strip().split()
        if len(parts) < 2:
            await message.answer("❌ Используйте формат: <code>сумма даровать</code> или <code>сумма стереть</code>", parse_mode="HTML")
            await state.set_state(AdminStates.waiting_balance_amount)
            return
        amount = int(parts[0])
        action = parts[-1].lower()
        if action not in ["даровать", "стереть"]:
            await message.answer("❌ Укажите «даровать» для выдачи или «стереть» для снятия", parse_mode="HTML")
            await state.set_state(AdminStates.waiting_balance_amount)
            return
        data = await state.get_data()
        user_id = data["balance_user_id"]
        with get_connection() as conn:
            if action == "даровать":
                conn.execute("UPDATE users SET balance = balance + ? WHERE id = ?", (amount, user_id))
            elif action == "стереть":
                conn.execute("UPDATE users SET balance = MAX(0, balance - ?) WHERE id = ?", (amount, user_id))
            conn.commit()
            user = conn.execute("SELECT first_name, username, balance FROM users WHERE id = ?", (user_id,)).fetchone()
            display_name = user['username'] or f"ID:{user_id}"
            await message.answer(
                f"✅ <b>Баланс обновлен!</b>\n\n"
                f"👤 @{display_name}\n"
                f"💰 Новый баланс: <b>{user['balance']} ⭐</b>",
                parse_mode="HTML"
            )
    except ValueError:
        await message.answer("❌ Введите корректное число")
    await state.clear()

@router.callback_query(F.data == "admin_ban_menu")
async def admin_ban_menu(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    await callback.message.edit_text(
        "🔨 <b>Бан | Разбан</b>\n\nВведите Telegram ID пользователя:",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_user_for_ban)
    await callback.answer()

@router.message(AdminStates.waiting_user_for_ban)
async def process_ban_user(message: Message, state: FSMContext):
    if message.from_user.id != config.ADMIN_ID:
        return
    try:
        target_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите корректный Telegram ID")
        await state.clear()
        return
    with get_connection() as conn:
        user = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (target_id,)).fetchone()
        if not user:
            await message.answer("❌ Пользователь не найден")
            await state.clear()
            return
        new_ban = 0 if user["banned"] else 1
        conn.execute("UPDATE users SET banned = ? WHERE id = ?", (new_ban, user["id"]))
        conn.commit()
        display_name = user['username'] or f"ID:{target_id}"
        action = "забанен 🔴" if new_ban else "разбанен 🟢"
        await message.answer(
            f"✅ @{display_name} <b>{action}</b>",
            parse_mode="HTML"
        )
    await state.clear()

@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Без кнопки", callback_data="broadcast_no_button")],
        [InlineKeyboardButton(text="🔘 С кнопкой-ссылкой", callback_data="broadcast_with_button")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")],
    ])
    
    await callback.message.edit_text(
        "📨 <b>Рассылка</b>\n\n"
        "Выберите тип рассылки:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "broadcast_no_button")
async def broadcast_no_button(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    
    await state.update_data(broadcast_type="no_button")
    await callback.message.edit_text(
        "📨 <b>Рассылка без кнопки</b>\n\n"
        "Введите текст сообщения:\n"
        "<i>Поддерживается html разметка</i>",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_broadcast_message)
    await callback.answer()

@router.callback_query(F.data == "broadcast_with_button")
async def broadcast_with_button(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    
    await state.update_data(broadcast_type="with_button")
    await callback.message.edit_text(
        "📨 <b>Рассылка с кнопкой</b>\n\n"
        "Введите текст сообщения:\n"
        "<i>Поддерживается html разметка</i>",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_broadcast_message)
    await callback.answer()

@router.message(AdminStates.waiting_broadcast_message)
async def process_broadcast_text(message: Message, state: FSMContext):
    if message.from_user.id != config.ADMIN_ID:
        return
    
    text = message.text
    data = await state.get_data()
    broadcast_type = data.get("broadcast_type", "no_button")
    
    if broadcast_type == "with_button":
        await state.update_data(broadcast_text=text)
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Синий", callback_data="btn_color_primary")],
            [InlineKeyboardButton(text="Зеленый", callback_data="btn_color_success")],
            [InlineKeyboardButton(text="Красный", callback_data="btn_color_danger")],
        ])
        
        await message.answer(
            "🔘 <b>Настройка кнопки</b>\n\n"
            "Выберите цвет кнопки:\n",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        await state.set_state(AdminStates.waiting_broadcast_button)
    else:
        sent = await send_broadcast_to_users(text, None, None, "primary")
    
        total = sent["total"]
        success = sent["success"]
        failed = sent["failed"]
        
        await message.answer(
            f"✅ <b>Рассылка завершена!</b>\n\n"
            f"📊 <b>Статистика:</b>\n"
            f"👥 Всего пользователей: <b>{total}</b>\n"
            f"✅ Успешно: <b>{success}</b>\n"
            f"❌ Не удалось: <b>{failed}</b>",
            parse_mode="HTML"
        )
        await state.clear()

@router.callback_query(F.data.startswith("btn_color_"))
async def process_button_color(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    
    color = callback.data.replace("btn_color_", "")
    await state.update_data(button_color=color)
    
    color_names = {
        "primary": "primary",
        "success": "success",
        "danger": "danger"
    }
    
    await callback.message.edit_text(
        f"🔘 <b>Настройка кнопки</b>\n\n"
        f"Выбран цвет: <b>{color_names.get(color, color)}</b>\n\n"
        "<i>Пример:</i>\n"
        "<code>Открыть сайт | https://example.com</code>",
        parse_mode="HTML"
    )
    await callback.answer()

@router.message(AdminStates.waiting_broadcast_button)
async def process_broadcast_button(message: Message, state: FSMContext):
    if message.from_user.id != config.ADMIN_ID:
        return
    
    try:
        parts = message.text.strip().split("|")
        if len(parts) != 2:
            raise ValueError("Неверный формат")
        
        button_text = parts[0].strip()
        button_url = parts[1].strip()
        
        if not button_text or not button_url:
            raise ValueError("Текст и url обязательны")
        
        if not button_url.startswith("https://"):
            raise ValueError("url должен начинаться с https://")
        
        data = await state.get_data()
        broadcast_text = data.get("broadcast_text")
        button_color = data.get("button_color", "primary")
        
        color_emoji = {"primary": "🔵", "success": "🟢", "danger": "🔴"}
        
        preview_keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=button_text, url=button_url, style=button_color)],
            [InlineKeyboardButton(text="✅ Отправить рассылку", callback_data="broadcast_confirm", style="success")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="admin_back", style="danger")],
        ])
        
        await state.update_data(
            button_text=button_text,
            button_url=button_url
        )
        
        preview_text = (
            f"📨 <b>Превью рассылки</b>\n\n"
            f"{color_emoji.get(button_color, '🔵')} Цвет кнопки: <b>{button_color}</b>\n"
            f"🔘 Текст кнопки: <b>{button_text}</b>\n"
            f"🔗 url: {button_url}\n\n"
            f"━━━━━━━━━━━━━━━\n\n"
            f"<b>Сообщение:</b>\n"
            f"{broadcast_text}\n\n"
            f"━━━━━━━━━━━━━━━\n\n"
            f"<i>Нажмите «Отправить рассылку» для начала рассылки</i>"
        )
        
        await message.answer(
            preview_text,
            reply_markup=preview_keyboard,
            parse_mode="HTML"
        )
        
    except ValueError as e:
        await message.answer(f"❌ {e}\n\nИспользуйте формат: <code>Текст кнопки | https://ссылка.ру</code>", parse_mode="HTML")
        return

@router.callback_query(F.data == "broadcast_confirm")
async def broadcast_confirm(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    
    data = await state.get_data()
    broadcast_text = data.get("broadcast_text")
    button_text = data.get("button_text")
    button_url = data.get("button_url")
    button_color = data.get("button_color", "primary")
    
    await callback.message.edit_text("📨 <b>Начинаю рассылку</b>", parse_mode="HTML")
    
    sent = await send_broadcast_to_users(broadcast_text, button_text, button_url, button_color)
    
    total = sent["total"]
    success = sent["success"]
    failed = sent["failed"]
    
    await callback.message.edit_text(
        f"✅ <b>Рассылка завершена</b>\n"
        f"📊 <b>Статистика:</b>\n\n"
        f"👥 Всего пользователей: <b>{total}</b>\n"
        f"✅ Успешно: <b>{success}</b>\n"
        f"❌ Не удалось: <b>{failed}</b>",
        parse_mode="HTML"
    )
    await state.clear()
    await callback.answer()

async def send_broadcast_to_users(text: str, button_text: str = None, button_url: str = None, button_color: str = "primary") -> dict:
    result = {"total": 0, "success": 0, "failed": 0}
    
    reply_markup = None
    if button_text and button_url:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=button_text, url=button_url, style=button_color)]
        ])
        reply_markup = keyboard
    
    with get_connection() as conn:
        users = conn.execute(
            "SELECT telegram_id FROM users WHERE banned = 0 AND telegram_id IS NOT NULL"
        ).fetchall()
        
        result["total"] = len(users)
        
        for user in users:
            try:
                await bot.send_message(
                    user["telegram_id"],
                    text,
                    parse_mode="HTML",
                    reply_markup=reply_markup,
                    disable_web_page_preview=False
                )
                result["success"] += 1
                await asyncio.sleep(0.05)
            except Exception as e:
                print(f"Failed to send to {user['telegram_id']}: {e}")
                result["failed"] += 1
    
    return result

@router.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery):
    if callback.from_user.id != config.ADMIN_ID:
        await callback.answer("❌ Такому бездарю как ты - эта команда не доступна", show_alert=True)
        return
    await callback.message.edit_text(
        "🛡️ <b>Админ панель</b>\n\nВыберите действие:",
        reply_markup=get_owner_keyboard(),
        parse_mode="HTML"
    )

def open_tunnel():
    global WEB_APP_URL

    conn = Connection(
        email=config.CLOUDPUD_EMAIL,
        password=config.CLOUDPUD_PASSWORD
    )

    endpoint = conn.publish(
        Protocol.HTTP,
        "127.0.0.1:5000",
        name="WebApp",
        auth=Auth.NONE
    )

    print(f"Сервис опубликован по адресу: {endpoint.url}")
    
    status_ping = False

    try:
        latency_us = conn.ping()
        latency_ms = latency_us / 1000.0
        print(f"Задержка сервера: {latency_ms:.2f}мс")
        status_ping = True
    except Exception as error:
        print(f"❌ Ошибка: {error}")

    oneupd = endpoint.url
    twoupd = oneupd.split(":443")
    threeupd = twoupd[0]

    WEB_APP_URL = threeupd

    return conn, endpoint, status_ping

def close_tunnel(conn, endpoint):
    try:
        conn.logout()
        conn.unpublish(endpoint.guid)
        print("Туннель CloudPub закрыт")
    except CloudPubError as error:
        print(f"❌ Ошибка на стороне cloudpub:\n{error}")
    except Exception as error:
        print(f"❌ Ошибка: {error}")

dp.include_router(router)

async def run_bot():
    await dp.start_polling(bot)

def run_flask():
    app.run(host="0.0.0.0", port=5000, debug=False)

if __name__ == "__main__":
    init_db()

    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()

    if WEB_APP_URL is None:
        conn = None
        endpoint = None

        try:
            conn, endpoint, status_ping = open_tunnel()
            FOR_PING = status_ping
        except Exception as e:
            print(f"Ошибка открытия туннеля: {e}")

        try:
            asyncio.run(run_bot())
        except KeyboardInterrupt:
            print("⚠️ Бот остановлен")
        except Exception as error:
            print(f"📛 Ошибка: {error}")
        finally:
            if conn and endpoint:
                close_tunnel(conn, endpoint)
            print("Завершение работы")
            exit()
    else:
        try:
            asyncio.run(run_bot())
        except KeyboardInterrupt:
            print("⚠️ Бот остановлен")
        except Exception as error:
            print(f"📛 Ошибка: {error}")
        finally:
            exit()