import os

ADMIN_ID = ...  # вставьте сюда свой id. как получить узнаете прочитав README.md

BOT_TOKEN = ""  # вставьте сюда токен от @BotFather. README.md

TON_WALLET = ""  # вставьте сюда адрес вашего crypto wallet. где и как получить узнаете прочитав README.md
TON_API_KEY = ""  # API ключ от https://toncenter.com . подробнее узнаете прочитав README.md
TON_NETWORK = "mainnet"  # "mainnet" or "testnet". подробнее об этом в README.md

START_BALANCE = 0  # начальный баланс пользователя
DEPOSIT_COMMISSION_PERCENT = 2  # процент комиссии при пополнении
MAX_DEPOSIT_TON = 1000  # максимальная сумма пополнения

MIN_WITHDRAW_STARS = 100  # минимальная сумма вывода в звездах
WITHDRAW_FEE_PERCENT = 2  # процент комиссии при выводе

TON_MNEMONIC = ""  # сюда seed фразы вашего кошелька

CLOUDPUD_EMAIL = ""  # сюда email от cloudpub
CLOUDPUD_PASSWORD = ""  # сюда пароль от cloudpub

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "app.db")

CORS_ORIGINS = [  # разрешенные источники для CORS
    "*"
]