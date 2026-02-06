# Как выложить проект в свой GitHub

Выполни эти команды **в терминале** по порядку. Папка проекта:  
`/Users/bonx/Downloads/PREDICT.FUN PUBLIC`

---

## 1. Создать репозиторий на GitHub

1. Открой **https://github.com/new**
2. **Repository name:** например `predict-fun-bot` (или любое имя)
3. Описание по желанию
4. Выбери **Public**
5. **Не** ставь галочки "Add a README" / ".gitignore" — репозиторий должен быть пустой
6. Нажми **Create repository**

---

## 2. В терминале (из папки проекта)

Подставь вместо `ТВОЙ_USERNAME` и `ИМЯ_РЕПО` свои данные (например `bonx` и `predict-fun-bot`).

```bash
cd "/Users/bonx/Downloads/PREDICT.FUN PUBLIC"

# Инициализация git (если ещё не сделано)
git init

# Добавить все файлы (секреты из .gitignore не попадут)
git add .
git status

# Первый коммит
git commit -m "Initial commit: PREDICT.FUN liquidity farming bot"

# Подключить твой репозиторий (замени ТВОЙ_USERNAME и ИМЯ_РЕПО)
git remote add origin https://github.com/ТВОЙ_USERNAME/ИМЯ_РЕПО.git

# Отправить код на GitHub
git branch -M main
git push -u origin main
```

---

## 3. Если попросит логин/пароль

- **Пароль** GitHub больше не подходит — нужен **Personal Access Token**.
- Создать: GitHub → Settings → Developer settings → Personal access tokens → Generate new token.  
  Права: отметь **repo**.
- При `git push` в поле пароля вставь этот токен.

Либо используй **GitHub CLI** (если установлен):

```bash
gh auth login
# потом снова
git push -u origin main
```

---

## Важно

Файлы **Bot/.env**, **venv/**, **bot_settings.json**, **selected_markets.json** в `.gitignore` — в репозиторий **не попадут** (секреты и локальные настройки останутся только у тебя).
