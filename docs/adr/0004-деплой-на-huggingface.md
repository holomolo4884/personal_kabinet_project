# ADR-0004: Развёртывание на Hugging Face Spaces (Docker SDK)

## Контекст
Нужно бесплатное публичное демо, доступное проверяющему без локального запуска.

## Решение
Использовать Hugging Face Spaces в режиме Docker SDK. Многоэтапный Dockerfile (Node.js для сборки фронтенда + Python 3.12 для бэкенда).

## Следствия
- Изолированная среда выполнения.
- Поддержка health-check и keep-warm workflow.
