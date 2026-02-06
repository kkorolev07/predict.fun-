# Predict.fun API Documentation

> **⚠️ API находится в стадии Beta. Сообщайте о любых проблемах в Discord сервере.**

**Официальная документация**: https://dev.predict.fun/  
**Swagger UI**: https://api.predict.fun/docs  
**Discord**: https://discord.gg/predictdotfun

---

## 📋 Содержание

1. [Обзор](#обзор)
2. [Поддерживаемые сети](#поддерживаемые-сети)
3. [Получение API ключа](#получение-api-ключа)
4. [Rate Limits](#rate-limits)
5. [SDK](#sdk)
6. [Аутентификация](#аутентификация)
7. [API Endpoints](#api-endpoints)
   - [Authorization](#authorization)
   - [Orders](#orders)
   - [Markets](#markets)
   - [Account](#account)
   - [Positions](#positions)
   - [Categories](#categories)
   - [OAuth](#oauth)
8. [Deployed Contracts](#deployed-contracts)
9. [Понимание Orderbook](#понимание-orderbook)
10. [Примеры использования Python SDK](#примеры-использования-python-sdk)

---

## Обзор

Predict.fun - это платформа для предсказательных рынков на блокчейне BNB. API позволяет:
- Получать информацию о рынках
- Создавать и отменять ордера
- Просматривать позиции
- Управлять аккаунтом

---

## Поддерживаемые сети

| Сеть | URL | API ключ |
|------|-----|----------|
| **BNB Mainnet** | `https://api.predict.fun/` | Требуется |
| **BNB Testnet** | `https://api-testnet.predict.fun/` | Не требуется |

---

## Получение API ключа

Для получения API ключа:
1. Присоединитесь к Discord серверу Predict: https://discord.gg/predictdotfun
2. Откройте support ticket

---

## Rate Limits

| Сеть | Лимит запросов |
|------|----------------|
| Testnet | 240 запросов в минуту (без API ключа) |
| Mainnet | 240 запросов в минуту (с API ключом) |

---

## SDK

### Python SDK
- **PyPI**: https://pypi.org/project/predict-sdk/
- **GitHub**: https://github.com/PredictDotFun/sdk-python

Установка:
```bash
pip install predict-sdk
```

### TypeScript SDK
- **NPM**: https://www.npmjs.com/package/@predictdotfun/sdk
- **GitHub**: https://github.com/PredictDotFun/sdk

Установка:
```bash
npm install @predictdotfun/sdk
```

### AI-помощники для SDK
- **Predict TypeScript SDK**: https://context7.com/predictdotfun/sdk?tab=chat
- **Predict Python SDK**: https://context7.com/predictdotfun/sdk-python?tab=chat
- **Predict REST API**: https://context7.com/llmstxt/dev_predict_fun_llms_txt?tab=chat

---

## Аутентификация

Predict поддерживает два типа кошельков:
1. **EOA (Externally Owned Account)** - традиционный кошелек
2. **Smart Wallet (Predict Account)** - автоматически создается при использовании веб-приложения

### Для Smart Wallet вам понадобится:
1. Адрес Predict аккаунта (deposit address)
2. Приватный ключ Privy Wallet

Экспортировать можно из настроек аккаунта: https://predict.fun/account/settings

### Процесс аутентификации:

#### Шаг 1: Получить сообщение для подписи
```
GET /v1/auth/message
```

**Ответ:**
```json
{
  "message": "Sign this message to authenticate...",
  "timestamp": 1234567890
}
```

#### Шаг 2: Подписать сообщение и получить JWT
```
POST /v1/auth
```

**Тело запроса:**
```json
{
  "signer": "0x...",
  "message": "Sign this message...",
  "signature": "0x..."
}
```

> **Примечание:** Поле `signer` также может называться `address` в некоторых версиях API.

**Ответ:**
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "expiresAt": 1234567890
}
```

### Использование JWT токена

После получения JWT токена, добавляйте его в заголовок Authorization:
```
Authorization: Bearer <JWT_TOKEN>
```

---

## API Endpoints

### Base URLs

| Сеть | URL |
|------|-----|
| Mainnet | `https://api.predict.fun` |
| Testnet | `https://api-testnet.predict.fun` |

---

### Authorization

#### GET /v1/auth/message
Получить сообщение для подписи.

**Параметры:** Нет

**Ответ:**
```json
{
  "message": "string",
  "timestamp": 1234567890
}
```

---

#### POST /v1/auth
Получить JWT токен с валидной подписью.

**Тело запроса:**
```json
{
  "signature": "string",
  "address": "string"
}
```

**Ответ:**
```json
{
  "token": "string",
  "expiresAt": 1234567890
}
```

---

### Orders

#### GET /v1/orders/{hash}
Получить ордер по хешу.

**Параметры:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| hash | string | Хеш ордера |

---

#### GET /v1/orders
Получить список ордеров.

**Query параметры:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| marketId | string | ID рынка (опционально) |
| status | string | Статус ордера (опционально) |
| limit | number | Лимит результатов (опционально) |
| offset | number | Смещение (опционально) |

---

#### POST /v1/orders
Создать новый ордер.

**Требуется аутентификация:** Да

**Тело запроса:**
```json
{
  "marketId": "string",
  "side": "BUY" | "SELL",
  "outcome": "YES" | "NO",
  "price": "string",
  "size": "string",
  "signature": "string",
  "salt": "string",
  "expiration": 1234567890
}
```

---

#### POST /v1/orders/remove
Удалить ордера из orderbook.

**Требуется аутентификация:** Да

**Тело запроса:**
```json
{
  "orderHashes": ["string"]
}
```

---

#### GET /v1/orders/matches
Получить события сопоставления ордеров.

**Query параметры:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| marketId | string | ID рынка (опционально) |
| limit | number | Лимит результатов (опционально) |

---

### Markets

#### GET /v1/markets
Получить список рынков.

**Query параметры:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| category | string | Категория (опционально) |
| status | string | Статус рынка (опционально) |
| limit | number | Лимит результатов (опционально) |
| offset | number | Смещение (опционально) |

---

#### GET /v1/markets/{id}
Получить рынок по ID.

**Параметры:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| id | string | ID рынка |

---

#### GET /v1/markets/{id}/stats
Получить статистику рынка.

**Параметры:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| id | string | ID рынка |

---

#### GET /v1/markets/{id}/last-sale
Получить информацию о последней сделке на рынке.

**Параметры:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| id | string | ID рынка |

---

#### GET /v1/markets/{id}/orderbook
Получить orderbook для рынка.

**Параметры:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| id | string | ID рынка |

**Ответ:**
```json
{
  "bids": [
    {
      "price": "0.50",
      "size": "100",
      "outcome": "YES"
    }
  ],
  "asks": [
    {
      "price": "0.55",
      "size": "50",
      "outcome": "YES"
    }
  ]
}
```

---

### Account

#### GET /v1/account
Получить информацию о подключенном аккаунте.

**Требуется аутентификация:** Да

---

#### POST /v1/account/referral
Установить реферала.

**Требуется аутентификация:** Да

**Тело запроса:**
```json
{
  "referralCode": "string"
}
```

---

### Positions

#### GET /v1/positions
Получить позиции пользователя.

**Требуется аутентификация:** Да

**Query параметры:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| marketId | string | ID рынка (опционально) |

---

### Categories

#### GET /v1/categories
Получить список категорий.

---

#### GET /v1/categories/{slug}
Получить категорию по slug.

**Параметры:**
| Параметр | Тип | Описание |
|----------|-----|----------|
| slug | string | Slug категории |

---

### OAuth

OAuth endpoints позволяют интегрировать внешние приложения.

#### POST /v1/oauth/finalize
Завершить OAuth соединение.

---

#### POST /v1/oauth/orders
Получить ордера для OAuth соединения.

---

#### POST /v1/oauth/orders/create
Создать ордер для OAuth соединения.

---

#### POST /v1/oauth/orders/cancel
Отменить ордера для OAuth соединения.

---

#### POST /v1/oauth/positions
Получить позиции для OAuth соединения.

---

## Понимание Orderbook

### Структура Orderbook

Orderbook содержит два типа ордеров:
- **Bids (заявки на покупку)** - ордера на покупку shares
- **Asks (заявки на продажу)** - ордера на продажу shares

### Цены

Цены выражаются в диапазоне от 0 до 1:
- `0.01` = 1% вероятность
- `0.50` = 50% вероятность
- `0.99` = 99% вероятность

### Outcomes

Каждый рынок имеет два возможных исхода:
- `YES` - событие произойдет
- `NO` - событие не произойдет

### Пример структуры ордера

```json
{
  "hash": "0x...",
  "maker": "0x...",
  "marketId": "market-id",
  "side": "BUY",
  "outcome": "YES",
  "price": "0.60",
  "size": "100",
  "filledSize": "50",
  "status": "OPEN",
  "createdAt": "2024-01-01T00:00:00Z",
  "expiresAt": "2024-12-31T23:59:59Z"
}
```

---

## Примеры использования Python SDK

### Установка

```bash
pip install predict-sdk
```

### Инициализация клиента

```python
from predict_sdk import PredictClient

# Для EOA кошелька
client = PredictClient(
    private_key="your_private_key",
    api_key="your_api_key",  # Только для mainnet
    network="mainnet"  # или "testnet"
)

# Для Smart Wallet (Predict Account)
client = PredictClient(
    private_key="your_privy_wallet_private_key",
    api_key="your_api_key",
    network="mainnet",
    smart_wallet_address="your_predict_account_address"
)
```

### Аутентификация

```python
# Получить сообщение для подписи
message = client.get_auth_message()

# Подписать и получить JWT
jwt_token = client.authenticate()
print(f"JWT Token: {jwt_token}")
```

### Получение рынков

```python
# Получить все рынки
markets = client.get_markets()
for market in markets:
    print(f"Market: {market['title']}, ID: {market['id']}")

# Получить конкретный рынок
market = client.get_market("market-id")
print(f"Market: {market['title']}")

# Получить orderbook рынка
orderbook = client.get_market_orderbook("market-id")
print(f"Bids: {orderbook['bids']}")
print(f"Asks: {orderbook['asks']}")
```

### Создание ордера

```python
# Создать ордер на покупку YES по цене 0.60
order = client.create_order(
    market_id="market-id",
    side="BUY",
    outcome="YES",
    price="0.60",
    size="100"
)
print(f"Order created: {order['hash']}")
```

### Отмена ордера

```python
# Отменить ордер
client.cancel_order(order_hash="0x...")

# Отменить несколько ордеров
client.cancel_orders(order_hashes=["0x...", "0x..."])
```

### Получение позиций

```python
# Получить все позиции
positions = client.get_positions()
for position in positions:
    print(f"Market: {position['marketId']}, Outcome: {position['outcome']}, Size: {position['size']}")
```

### Получение ордеров

```python
# Получить все ордера
orders = client.get_orders()
for order in orders:
    print(f"Order: {order['hash']}, Status: {order['status']}")

# Получить ордер по хешу
order = client.get_order("0x...")
```

---

## Deployed Contracts

> Адреса контрактов доступны в официальной документации: https://dev.predict.fun/

Контракты развернуты на:
- **BNB Mainnet** (Chain ID: 56)
- **BNB Testnet** (Chain ID: 97)

---

## Полезные ссылки

- **Официальная документация**: https://dev.predict.fun/
- **Swagger UI**: https://api.predict.fun/docs
- **Discord**: https://discord.gg/predictdotfun
- **Python SDK GitHub**: https://github.com/PredictDotFun/sdk-python
- **TypeScript SDK GitHub**: https://github.com/PredictDotFun/sdk
- **Веб-приложение**: https://predict.fun/

---

## Статус коды ответов

| Код | Описание |
|-----|----------|
| 200 | Успешный запрос |
| 400 | Неверный запрос |
| 401 | Не авторизован |
| 403 | Доступ запрещен |
| 404 | Ресурс не найден |
| 429 | Превышен лимит запросов |
| 500 | Внутренняя ошибка сервера |

---

## Обработка ошибок

Все ошибки возвращаются в формате:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable error message"
  }
}
```

### Частые ошибки

| Код | Описание | Решение |
|-----|----------|---------|
| `INVALID_SIGNATURE` | Неверная подпись | Проверьте приватный ключ |
| `ORDER_NOT_FOUND` | Ордер не найден | Проверьте хеш ордера |
| `MARKET_NOT_FOUND` | Рынок не найден | Проверьте ID рынка |
| `INSUFFICIENT_BALANCE` | Недостаточно средств | Пополните баланс |
| `RATE_LIMIT_EXCEEDED` | Превышен лимит запросов | Подождите перед следующим запросом |

---

*Документация обновлена: Декабрь 2024*

