# Сборка и дистрибуция exe (раздача на 2 линию)

## Сборка
- `py -3.11 -m pip install pyinstaller` (если нет).
- Из корня решения: `py -3.11 -m PyInstaller --onefile --name ConfluenceSync --distpath release --workpath scratch/build --specpath scratch sync.py`.

## Frozen-пути
- `confsync/config.py`: при `sys.frozen` SOLUTION_DIR = каталог exe — конфиг/state/лог читаются рядом с exe, а не из временной распаковки (_MEIPASS).
- `targets[].obsidian_folder` поддерживает `%USERPROFILE%` и `~/` (os.expandvars/expanduser) — один шаблон конфига на всех сотрудников без правки пути.

## Состав дистрибутива (release/)
- `ConfluenceSync.exe`.
- `config.json` — шаблон: `dry_run: true` (первый прогон только план), `transport: rest`, `token_store: локальное защищённое хранилище`, target `%USERPROFILE%\Documents\Obsidian-<company>\FAQ для первой линии СТП` → <page-id>.
- `create_token.ps1` + «Создать токен.cmd»: интерактивная выдача личного токена из локального защищённого хранилища.
- `README.txt` (установка, dry_run→false для публикации, правила: не трогать state, не править страницы руками).
- Всё → zip. Личные state/лог в zip НЕ класть.

## Проверки перед раздачей
- Скрипт выдачи токена: интерактивный ввод НЕ читается из piped stdin (висит до таймаута) — выдачу проверять на синтетическом значении, затем контрольное чтение записи хранилища тем же хелпером.
- exe: временный config.json с АБСОЛЮТНЫМ путём к конфигурации доступа + отдельные state_file/log рядом с exe → `ConfluenceSync.exe --dry-run` — план должен совпасть с py-прогоном; убедиться, что state/лог создались рядом с exe (frozen-пути работают).
- Личный токен действует только на машине владельца и не переносится — раздаётся скриптом выдачи, а не файлом.
