# Сторонние материалы

Набор собирает чужие открытые скиллы вместе со своим. Свои части — под MIT (файл `LICENSE` в корне репозитория).
Остальное остаётся под лицензиями авторов; лицензии и уведомления лежат рядом с кодом и менять их нельзя.

| Скилл | Откуда | Лицензия | Где лежит текст |
|---|---|---|---|
| `video-use` | github.com/browser-use/video-use (Copyright (c) 2026 Browser Use) | MIT | `skills/video-use/LICENSE` |
| `talking-head-recut` | HyperFrames; в основе vtake-skills (Copyright (c) 2026 leeoxiang) | MIT для оригинала vtake | `skills/talking-head-recut/NOTICE.md` |
| `media-use` | HyperFrames, github.com/heygen-com/hyperframes (Copyright 2026 HeyGen, Inc.) | Apache-2.0 | `LICENSES/Apache-2.0-HyperFrames.txt` |
| `embedded-captions` | HyperFrames (ставится командой `hyperframes skills`) | Apache-2.0, как весь пакет `hyperframes` | `LICENSES/Apache-2.0-HyperFrames.txt` |
| `groq-whisper` | своё | MIT | `LICENSE` в корне репозитория |

Изменения в сторонних скиллах не вносились: файлы скопированы как есть, кроме `video-use`, где оставлено только нужное для работы
(`SKILL.md`, `helpers/`, `install.md`, `pyproject.toml`, `skills/manim-video/`, `LICENSE`); README, постер и тесты не включены.

Если поправишь стороннее — отметь это в файле: Apache-2.0 требует указывать внесённые изменения.
