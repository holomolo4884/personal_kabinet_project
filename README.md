---
title: Personal Cabinet
emoji: 🗓️
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
---

# Личный кабинет: календарь, привычки и новости

Персональная страница-плитка. Профиль с датой рождения и интересами, календарь привычек,
развлекательные элементы и подборка реальных новостей с объяснением порядка.

## Запуск

```bash
make install     # venv + зависимости
make ui          # сборка Vue -> app/static
make run         # http://localhost:8000