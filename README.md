# faizullin-editing — монтаж видео в Claude Code

> Кидаешь в папку сырую запись и говоришь Claude «смонтируй из этого ролик». Он расшифрует речь, вырежет паузы и дубли, добавит субтитры, графику и музыку.

Канал, где я показываю, как собрать из этих инструментов воронку: [t.me/faizullin_ai](https://t.me/faizullin_ai)

Набор из пяти скиллов (плюс моушен-студия `cupmotion` для вставок). Лицензия на свои части MIT, на чужие — свои, подробности в конце.

## Что внутри

| Скилл | Что делает |
|---|---|
| `video-use` | Монтаж разговором: расшифровка, нарезка по словам, цветокор, графика поверх, субтитры. Главный в наборе |
| `groq-whisper` | Расшифровка видео и аудио со временем каждого слова (Groq Whisper, ключ бесплатный). Даёт `video-use` транскрипт вместо платного ElevenLabs |
| `embedded-captions` | Субтитры на готовом видео, где говорит один человек: обычные или кинематографичные, в том числе за спиной человека |
| `talking-head-recut` | Графические карточки поверх записи: заголовки, плашки с именем, цифры, цитаты. Само видео не трогает |
| `media-use` | Музыка, звуки, картинки, иконки, логотипы, озвучка, цветокор и LUT, вырезание фона |
| `cupmotion` (отдельный плагин) | Моушен кодом: заставки, вставки-анимации, объяснялки. Ставится из своего репозитория, команды ниже |

## Что нужно заранее

| Что | Проверить | Поставить (Windows / macOS / Linux) |
|---|---|---|
| Node.js 18+ | `node -v` | `winget install OpenJS.NodeJS.LTS` / `brew install node` / [nodejs.org](https://nodejs.org) |
| ffmpeg | `ffmpeg -version` | `winget install Gyan.FFmpeg` / `brew install ffmpeg` / `sudo apt install ffmpeg` |
| Python 3.9+ | `python --version` | [python.org](https://www.python.org/downloads/) |
| Библиотеки Python | — | `pip install requests librosa matplotlib pillow numpy` |
| Ключ Groq (бесплатный) | — | console.groq.com → API Keys. Скилл `groq-whisper` подскажет, куда его положить |

Для `embedded-captions` нужен ещё `uv` (расшифровка идёт через `uvx`). Для каталога музыки и звуков `media-use` просит поставить HeyGen CLI и войти в него: порядок описан в его `references/setup-providers.md`.

Три скилла (`embedded-captions`, `talking-head-recut`, `media-use`) опираются на ядро HyperFrames. Поставь его один раз:

```bash
npx hyperframes skills
```

Проверить, что для рендера всё есть (ffmpeg, браузер, зависимости):

```bash
npx hyperframes doctor
```

## Установка

Четыре команды в терминале, потом перезапусти Claude Code:

```bash
claude plugin marketplace add yearofcodeking/faizullin-editing
```

```bash
claude plugin install faizullin-editing@faizullin-editing
```

```bash
claude plugin marketplace add yearofcodeking/cupmotion
```

```bash
claude plugin install cupmotion@cupmotion
```

Первые две команды ставят монтажные скиллы, вторые две — моушен-студию. Если моушен тебе не нужен, останови после второй.

Обновление: `claude plugin marketplace update faizullin-editing`. Удаление: `claude plugin uninstall faizullin-editing@faizullin-editing`.

## Как пользоваться

Открой Claude Code в папке с записью и проси своими словами:

- «расшифруй этот ролик со словами по времени»
- «смонтируй из этой записи ролик на минуту, вырежи паузы и оговорки»
- «добавь субтитры под моё видео»
- «поставь плашку с моим именем и заголовки по ходу рассказа»
- «подбери фоновую музыку и тихие звуки на акценты»
- «сделай заставку на 3 секунды в 3д»

**Связка работает так:**

```
запись → groq-whisper (слова и время) → video-use (нарезка, цветокор)
       → embedded-captions / talking-head-recut (субтитры, графика)
       → media-use (музыка, звуки) → cupmotion (заставка, вставки)
```

Как подключить расшифровку Groq к `video-use`: скажи Claude «расшифруй записи через groq-whisper для video-use». Он запустит `groq-whisper` с режимом `--edit-dir`,
и `video-use` возьмёт готовый транскрипт без ключа ElevenLabs.

## Как устроено

```
faizullin-editing/
├─ .claude-plugin/marketplace.json            каталог (чтобы ставилось одной командой)
└─ plugins/faizullin-editing/
   ├─ skills/
   │  ├─ video-use/                           нарезка и сборка по разговору
   │  ├─ groq-whisper/                        расшифровка (transcribe.py)
   │  ├─ embedded-captions/                   субтитры
   │  ├─ talking-head-recut/                  графика поверх записи
   │  └─ media-use/                           музыка, звуки, картинки, цветокор
   ├─ LICENSES/                               полный текст Apache-2.0
   └─ THIRD-PARTY-NOTICES.md                  откуда что взято и под какой лицензией
```

## Лицензия

Свои материалы (groq-whisper, манифесты, README) — MIT, файл `LICENSE`.
`video-use` — MIT (Browser Use), `media-use` и `embedded-captions` — Apache-2.0 (HyperFrames, HeyGen), `talking-head-recut` — на основе vtake-skills (MIT).
Полный список и тексты лицензий: `plugins/faizullin-editing/THIRD-PARTY-NOTICES.md` и `plugins/faizullin-editing/LICENSES/`.
