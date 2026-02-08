# Как выложить проект в свой GitHub

Папка проекта: `/Users/bonx/Downloads/PREDICT.FUN PUBLIC`  
Репозиторий уже настроен: `https://github.com/kkorolev07/predict-fun-bot.git`

---

## Ошибка 401 / Missing or invalid credentials

GitHub **не принимает пароль от аккаунта** при `git push` по HTTPS. Нужен **Personal Access Token (PAT)**.

---

## Шаг 1: Создать токен на GitHub

1. Зайди на **https://github.com/settings/tokens**
2. **Generate new token** → **Generate new token (classic)**
3. **Note:** например `predict-fun-bot`
4. Срок: 90 days или No expiration (по желанию)
5. Отметь право **repo** (полный доступ к репозиториям)
6. Нажми **Generate token**
7. **Скопируй токен** (он показывается один раз; потом не посмотреть).

---

## Шаг 2: Репозиторий на GitHub

Убедись, что репозиторий **существует** и принадлежит тебе:

- **https://github.com/kkorolev07/predict-fun-bot** — открой в браузере. Если 404, создай репо:  
  **https://github.com/new** → имя `predict-fun-bot`, Public, без README/.gitignore.

---

## Шаг 3: Push из терминала

```bash
cd "/Users/bonx/Downloads/PREDICT.FUN PUBLIC"

# Remote уже добавлен, при необходимости сменить URL:
# git remote set-url origin https://github.com/kkorolev07/predict-fun-bot.git

git push -u origin main
```

Когда запросит:
- **Username:** `kkorolev07`
- **Password:** вставь **токен** (не пароль). В терминале пароль **не отображается** при вводе — просто вставь токен (Cmd+V) и нажми Enter.

**Если в Cursor не даёт ввести пароль или окошко не вылезает:** открой **системный Терминал** (Spotlight → «Terminal» или «Терминал»), выполни:
```bash
cd "/Users/bonx/Downloads/PREDICT.FUN PUBLIC"
git push -u origin main
```
Вставь токен в запрос пароля и Enter.

---

## Если пишет "remote origin already exists"

Это нормально — remote уже есть. Просто делай **только** `git push -u origin main`, без `git remote add origin ...`.

---

## Важно

Файлы **Bot/.env**, **venv/**, **bot_settings.json** в `.gitignore` — в репозиторий не попадут.
