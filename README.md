<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img src="assets/banner-light.svg" width="100%" alt="Vladimir: open-source для ИИ-агентов и проверок. MCP-серверы, agent skills и песочницы на Python, Rust и Node.js">
</picture>

### Привет, я Владимир

Делаю open-source для ИИ-агентов и проверяемых пайплайнов: MCP-серверы, agent skills и fail-closed песочницы. Пишу на Python, Rust и Node.js.

<sub>EN: Open-source MCP servers, agent skills, and fail-closed verification tools for AI agents. Python, Rust, Node.js.</sub>

## Проекты

### [ru-marketplace-mcp](https://github.com/Vladimir-Human/ru-marketplace-mcp)

[![stars](https://img.shields.io/github/stars/Vladimir-Human/ru-marketplace-mcp?style=flat&label=%E2%98%85)](https://github.com/Vladimir-Human/ru-marketplace-mcp/stargazers) [![CI](https://img.shields.io/github/actions/workflow/status/Vladimir-Human/ru-marketplace-mcp/ci.yml?branch=main&style=flat&label=CI)](https://github.com/Vladimir-Human/ru-marketplace-mcp/actions/workflows/ci.yml) [![PyPI](https://img.shields.io/pypi/v/ru-marketplace-mcp?style=flat)](https://pypi.org/project/ru-marketplace-mcp/)

Wildberries, Ozon, Яндекс Маркет, Авито, AliExpress, Циан и ещё 45 магазинов РФ и Китая (51 площадка) как MCP-серверы и agent skills. Только чтение, ключи API не нужны.

Сравнение цен одним вызовом ищет одну и ту же модель на разных площадках и отсеивает запчасти, аксессуары и подозрительно дешёвые копии.

```bash
uvx ru-marketplace-mcp setup
```

Команда сама находит установленные MCP-клиенты и подключает к ним сервер. Для Claude Desktop без терминала есть пакет `.mcpb` в [последнем релизе](https://github.com/Vladimir-Human/ru-marketplace-mcp/releases/latest), он проверен на Windows.

### [humanizer-ru](https://github.com/Vladimir-Human/humanizer-ru)

[![stars](https://img.shields.io/github/stars/Vladimir-Human/humanizer-ru?style=flat&label=%E2%98%85)](https://github.com/Vladimir-Human/humanizer-ru/stargazers) [![CI](https://img.shields.io/github/actions/workflow/status/Vladimir-Human/humanizer-ru/ci.yml?branch=main&style=flat&label=CI)](https://github.com/Vladimir-Human/humanizer-ru/actions/workflows/ci.yml) [![release](https://img.shields.io/github/v/release/Vladimir-Human/humanizer-ru?style=flat)](https://github.com/Vladimir-Human/humanizer-ru/releases)

Навык для Claude Code, Codex, Cursor и Gemini CLI: правит русский текст после нейросети и сверяет цифры, даты и имена. Помогает подготовить текст к проверке в «Антиплагиате» и ИИ-детекторах.

```bash
npx skills add Vladimir-Human/humanizer-ru
```

Без установки, прямо в браузере: [проверка стиля и скрытых символов](https://vladimir-human.github.io/humanizer-ru/check/) и [сверка фактов до и после правки](https://vladimir-human.github.io/humanizer-ru/sverka/). Страницы работают офлайн, текст не покидает вкладку.

### [spec-bank](https://github.com/Vladimir-Human/spec-bank)

[![stars](https://img.shields.io/github/stars/Vladimir-Human/spec-bank?style=flat&label=%E2%98%85)](https://github.com/Vladimir-Human/spec-bank/stargazers) [![CI](https://img.shields.io/github/actions/workflow/status/Vladimir-Human/spec-bank/ci.yml?branch=main&style=flat&label=CI)](https://github.com/Vladimir-Human/spec-bank/actions/workflows/ci.yml) [![release](https://img.shields.io/github/v/release/Vladimir-Human/spec-bank?style=flat)](https://github.com/Vladimir-Human/spec-bank/releases)

Песочница с двумя банками (`Bank A` и `Bank B`) на Rust и Wasmtime для автономных парсеров на C99 под WebAssembly. Кандидат проходит проверки `G0`–`G4` от статического аудита байткода и эталонных тестов до контроля после переключения, а при сбое активный банк остаётся прежним или откатывается сам.

Внутри есть C ABI (`specbank_ffi`) и SDK для Python и Node.js без внешних зависимостей.

```bash
./scripts/install.sh
```

Скрипт из репозитория ставит последний релиз на Linux x64 после проверки `SHA256SUMS.txt`. Для Windows есть `scripts/install.ps1` и готовые архивы в [последнем релизе](https://github.com/Vladimir-Human/spec-bank/releases/latest), а перед установкой можно пройти [короткий разбор про два банка](https://github.com/Vladimir-Human/spec-bank/blob/main/challenges/01-which-bank.md).

### [dot-harness](https://github.com/Vladimir-Human/dot-harness)

[![stars](https://img.shields.io/github/stars/Vladimir-Human/dot-harness?style=flat&label=%E2%98%85)](https://github.com/Vladimir-Human/dot-harness/stargazers) [![CI](https://img.shields.io/github/actions/workflow/status/Vladimir-Human/dot-harness/ci.yml?branch=main&style=flat&label=CI)](https://github.com/Vladimir-Human/dot-harness/actions/workflows/ci.yml) [![release](https://img.shields.io/github/v/release/Vladimir-Human/dot-harness?style=flat)](https://github.com/Vladimir-Human/dot-harness/releases)

Независимый неофициальный локальный CLI на Node.js ≥24.15.0 без внешних npm-зависимостей и навык агента для работы со **всеми моделями GPT через параллельных субагентов OpenAI Dots (`chatgpt.com/dots`)**, включая `GPT-6.3 Astra Max / Persistent` и `GPT-6.2`, а также с любыми другими ревьюерами. Сейчас параллельные субагенты Dots работают в отдельном пуле вне локальной 5-часовой и недельной квоты Codex CLI (ручная передача файлов; выбор модели и лимиты определяет OpenAI по текущим правилам и вашему тарифу). До записи на диск утилита проверяет имена файлов и типовые шаблоны ключей, режет код на компактные срезы, ведёт очередь передач в SQLite WAL и отслеживает папку отчётов.

В вернувшемся отчёте сверяет пути, диапазоны строк и хэши SHA-256 с упакованным снимком. С флагом `--root` дополнительно проверяет живое рабочее дерево, а с `--root --separate-drift` выделяет чистые локальные правки отдельным кодом `3`.

```bash
npx skills add Vladimir-Human/dot-harness
```

Команда выше ставит навык по сети. Чтобы офлайн без сети и ключей проверить три сценария сверки цитат, клонируйте репозиторий или распакуйте архив из [последнего релиза](https://github.com/Vladimir-Human/dot-harness/releases/latest) и запустите внутри `node examples/catch.mjs --ask`.

### [fifine-a6v-rgb-off](https://github.com/Vladimir-Human/fifine-a6v-rgb-off)

[![stars](https://img.shields.io/github/stars/Vladimir-Human/fifine-a6v-rgb-off?style=flat&label=%E2%98%85)](https://github.com/Vladimir-Human/fifine-a6v-rgb-off/stargazers) [![CI](https://img.shields.io/github/actions/workflow/status/Vladimir-Human/fifine-a6v-rgb-off/ci.yml?branch=main&style=flat&label=CI)](https://github.com/Vladimir-Human/fifine-a6v-rgb-off/actions/workflows/ci.yml) [![release](https://img.shields.io/github/v/release/Vladimir-Human/fifine-a6v-rgb-off?style=flat)](https://github.com/Vladimir-Human/fifine-a6v-rgb-off/releases)

Как погасить подсветку FIFINE AmpliGame A6V и не выключить микрофон. На моём экземпляре с чипом 3S (`0x8056 / 0x06`) камера показала тёмную решётку, а запись звука на 48 кГц продолжалась. В репозитории — скрипт для Windows и команда `Status`, которая проверяет ревизию до переключения подсветки; никаких записей в EEPROM и пайки. Тёмная решётка не означает, что микрофон заглушён.

## Свежие релизы

<!--RELEASES:START-->
- **ru-marketplace-mcp** [v3.1.1](https://github.com/Vladimir-Human/ru-marketplace-mcp/releases/tag/v3.1.1) · 21 декабря 2026
- **humanizer-ru** [v4.5.0](https://github.com/Vladimir-Human/humanizer-ru/releases/tag/v4.5.0) · 10 декабря 2026
- **spec-bank** [v0.2.1](https://github.com/Vladimir-Human/spec-bank/releases/tag/v0.2.1) · 18 декабря 2026
- **dot-harness** [v0.2.0](https://github.com/Vladimir-Human/dot-harness/releases/tag/v0.2.0) · 18 декабря 2026
<!--RELEASES:END-->

## Как я работаю

- Проверка важнее уверенности. Код пишу вместе с ИИ-ассистентами, а они ошибаются уверенно, поэтому проекты держатся на офлайн-тестах, проверках контрактов и сверке с живыми данными.
- Не выдумывать значение. Нет цены — это `null`, а не 0. Сменился формат или провалилась проверка — громкая ошибка и отказ, а не полуразобранные данные.
- Факты не трогать. Стиль можно править, цифры, даты, имена и оговорки должны остаться прежними, и скрипт это проверяет.

## Связаться

Баги и вопросы в issues: [ru-marketplace-mcp](https://github.com/Vladimir-Human/ru-marketplace-mcp/issues), [humanizer-ru](https://github.com/Vladimir-Human/humanizer-ru/issues), [spec-bank](https://github.com/Vladimir-Human/spec-bank/issues), [dot-harness](https://github.com/Vladimir-Human/dot-harness/issues), [fifine-a6v-rgb-off](https://github.com/Vladimir-Human/fifine-a6v-rgb-off/issues).

Идеи и обсуждения в Discussions: [ru-marketplace-mcp](https://github.com/Vladimir-Human/ru-marketplace-mcp/discussions), [humanizer-ru](https://github.com/Vladimir-Human/humanizer-ru/discussions), [spec-bank](https://github.com/Vladimir-Human/spec-bank/discussions), [dot-harness](https://github.com/Vladimir-Human/dot-harness/discussions), [fifine-a6v-rgb-off](https://github.com/Vladimir-Human/fifine-a6v-rgb-off/discussions).

Короткие технические разборы и заметки о релизах: [X (@Vladimir_Human)](https://x.com/Vladimir_Human).
