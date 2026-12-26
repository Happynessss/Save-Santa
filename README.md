# Save Santa

**[Играть в браузере](https://save-santa-exentric1.vercel.app/)**

Готовый раннер на Python/Pygame с браузерной сборкой. Соберите 12 подарков:
перепрыгивайте лёд и приседайте под летящими роботами. В игре используются
все 15 изображений команды из `winter_runner/sprites`.

## Запуск на компьютере

Проверено с Python 3.12:

```sh
python -m pip install -r requirements.txt
python winter_runner/main.py
```

Управление: Enter — старт/рестарт; Space, ↑ или W — прыжок; ↓ или S —
присесть; P — пауза; Esc — выход на компьютере, пауза в браузере.
Мышью или касанием можно использовать кнопки экрана. DUCK нужно удерживать.
После потери фокуса игра автоматически приостанавливается.

Есть победа, поражение, рестарт, постепенное ускорение, индикатор прогресса,
снег и параллакс. Рекорд сохраняется в `record.json` на компьютере и в
localStorage браузера. При недоступном хранилище игра продолжает работать.

## Браузерная сборка

```sh
python -m pip install -r requirements-web.txt
python tools/build_web.py
python -m http.server 8877 --directory web
```

Откройте `http://localhost:8877`. Используется тот же Python-код, упакованный
Pygbag 0.9.3 в WebAssembly. Первый запуск загружает Python и Pygame с
`pygame-web.github.io`, поэтому требуется интернет. На телефоне можно
играть в обеих ориентациях; в горизонтальной персонаж и кнопки крупнее.

Сайт опубликован в Vercel, проект `save-santa` в аккаунте `exentric1`.
Сейчас публикация выполнена прямой загрузкой проверенной папки `web/`.
Автоматическое обновление из GitHub не настроено: интеграция репозитория
в Vercel ещё не подключена. Для её подключения укажите Root Directory —
`web`, Framework — Other, Build Command и Install Command — пустые.
После изменения Python-кода или спрайтов пересоберите `web/` и сохраните
сборку вместе с исходниками. Проверка архивов в тестах обнаруживает устаревшую
сборку. BrowserFS 1.4.3 распространяется на условиях MIT; лицензия лежит рядом
с его браузерным файлом.

## Проверки

```sh
python -m pip install -r requirements-web.txt
python tools/build_web.py
python -m pytest -q
python -m ruff check winter_runner tests tools --exclude build
python -m ruff format --check winter_runner tests tools --exclude build
python -m compileall -q winter_runner tests tools
node --check tools/shell.js
```

Для проверки настоящего браузера запустите локальный сервер, затем:

```sh
python tools/verify_browser.py http://localhost:8877
```

По умолчанию скрипт использует Edge в Windows. Для другой системы установите
Chromium командой `python -m playwright install chromium` и передайте
`--browser chromium`. Скриншоты и отчёт сохраняются в `test-artifacts/`.

Проверки покрывают реальные изображения, прыжок и приземление, столкновения,
достижимость подарков, присед под роботами, паузу, смену фокуса, сохранение
рекорда, победу, рестарт и длительный прогон. Три автоматических прохождения
проверяют победу с обычными случайными появлениями объектов, без добавления
подарков вручную. Браузерная проверка отдельно использует клавиатуру, мышь,
сенсорные события, перезагрузку и обе ориентации экрана.
