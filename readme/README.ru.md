<p align="center"><img src="../assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Беспроводная трансляция экрана для Windows — на смарт-ТВ, Apple TV, Mac и Chromecast.</p>

<p align="center"><a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.fr.md">Français</a> | <a href="README.de.md">Deutsch</a> | <a href="README.es.md">Español</a> | <a href="README.pt.md">Português</a> | <a href="README.it.md">Italiano</a> | <b>Русский</b> | <a href="README.ms.md">Bahasa Melayu</a> | <a href="README.th.md">ไทย</a></p>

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

## Трансляция видео, ссылок и m3u8

Транслируйте локальные видео (mp4/mkv/avi…), веб-ссылки и потоки m3u8; приложение выбирает лучший формат для каждого устройства и перекодирует только при необходимости. Пауза, перемотка и громкость с ПК.

## Приём (телефон → ПК)

| Источник | Способ | Движок |
|---|---|---|
| Повтор экрана iPhone / iPad | Пункт управления → Повтор экрана | UxPlay |
| Приложения Android и iOS (Bilibili, iQiyi, YouTube…) | Значок трансляции в приложении (DLNA) | DLNA renderer + mpv |
| Зеркалирование экрана Android | Отладка по USB или Wi-Fi | scrcpy |
| Беспроводной дисплей Android | «Проецирование на этот компьютер» Windows | Miracast |

> Для повтора экрана iPhone нужен Apple Bonjour (ставится с iTunes или «Bonjour Print Services for Windows»). Приём Google Cast невозможен: Google не публикует протокол приёмника.

## Загрузка

Скачайте `WinShareCast-x.y.z-windows-x64.zip` в [Releases](https://github.com/liu294100/win-share-cast/releases), распакуйте и запустите `WinShareCast.exe`.

## Запуск из исходников

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
run.bat
```

## Командная строка

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast play "D:\Movies\film.mkv" -d "Living Room"
python -m winsharecast play https://example.com/live/index.m3u8
python -m winsharecast receive airplay -n "My PC"
python -m winsharecast receive dlna
python -m winsharecast receive android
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
├── application/       # use cases: DiscoveryService, CastService, MediaService, ReceiveService
├── infrastructure/
│   ├── discovery/     # SSDP (DLNA), mDNS (AirPlay, Google Cast)
│   ├── streaming/     # ffmpeg screen capture + HTTP stream server
│   ├── media/         # ffprobe, transcoding profiles, range-capable media server
│   ├── casters/       # dlna / airplay / chromecast / miracast
│   ├── receivers/     # UxPlay, DLNA renderer (mpv), scrcpy/adb, Miracast
│   └── settings.py    # %APPDATA%\WinShareCast\settings.json
├── i18n/locales/      # 12 JSON translation files
└── presentation/
    ├── cli.py
    └── gui/           # customtkinter: theme, widgets, app
```

## Сборка

Отправьте тег `vX.Y.Z` (совпадающий с `__version__`) — GitHub Actions соберёт и опубликует релиз для Windows. Локально: `release.bat`.

## Лицензия

[GPL-3.0](../LICENSE). Любые распространяемые изменения или производные работы, в том числе коммерческие, также должны публиковаться с открытым кодом под GPL-3.0. Встроенный ffmpeg распространяется под GPL.
