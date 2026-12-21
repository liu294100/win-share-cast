<p align="center"><img src="assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Беспроводная трансляция экрана для Windows — на смарт-ТВ, Apple TV, Mac и Chromecast.</p>

<p align="center">[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Español](README.es.md) | [Português](README.pt.md) | [Italiano](README.it.md) | **Русский** | [Bahasa Melayu](README.ms.md) | [ไทย](README.th.md)</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## Возможности

- Автоматический поиск приёмников в локальной сети (SSDP + mDNS)
- DLNA / AirPlay / Google Cast / Miracast в одном приложении
- Современный тёмный интерфейс, 12 языков
- Один портативный `.exe`, ffmpeg в комплекте

## Поддерживаемые протоколы

| Протокол | Приёмники | Задержка |
|---|---|---|
| DLNA / UPnP | Большинство смарт-ТВ | 1–3 s |
| AirPlay | Apple TV, приёмник AirPlay macOS 12+ | 2–5 s |
| Google Cast | Chromecast, Android TV | 2–5 s |
| Miracast | ТВ с повтором экрана (панель «Передать» Windows) | < 0.5 s |

## Загрузка

Скачайте `WinShareCast-x.y.z-windows-x64.zip` в [Releases](../../releases), распакуйте и запустите `WinShareCast.exe`.

## Запуск из исходников

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## Командная строка

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang ru
```

## Примечания

- Разрешите приложению доступ к **частным сетям** в брандмауэре Windows.
- Звук по умолчанию выключен; включите «Стерео микшер» или установите VB-Cable и укажите `--audio`.
- AirPlay — это потоковое видео, а не настоящее зеркалирование; для Mac / новых Apple TV один раз выполните `pair`.
- Для минимальной задержки используйте Miracast.

## Архитектура

```
winsharecast/
├── domain/            # models, ports (interfaces), errors — no I/O
├── application/       # use cases: DiscoveryService, CastService
├── infrastructure/
│   ├── discovery/     # SSDP (DLNA), mDNS (AirPlay, Google Cast)
│   ├── streaming/     # ffmpeg screen capture + HTTP stream server
│   ├── casters/       # dlna / airplay / chromecast / miracast
│   └── settings.py    # %APPDATA%\WinShareCast\settings.json
├── i18n/locales/      # 12 JSON translation files
└── presentation/
    ├── cli.py
    └── gui/           # customtkinter: theme, widgets, app
```

## Сборка

Отправьте тег `vX.Y.Z` (совпадающий с `__version__`) — GitHub Actions соберёт и опубликует релиз для Windows. Локально: `release.bat`.

## Лицензия

[GPL-3.0](LICENSE). Любые распространяемые изменения или производные работы, в том числе коммерческие, также должны публиковаться с открытым кодом под GPL-3.0. Встроенный ffmpeg распространяется под GPL.
