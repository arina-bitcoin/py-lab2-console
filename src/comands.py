"""
UI слой для команд (Typer обертки).
Бизнес-логика находится в src/commands_logic.py
"""

import logging
import os
import sys

import typer

from src.commands_logic import (
    cmd_cat,
    cmd_cd,
    cmd_cp,
    cmd_grep,
    cmd_history,
    cmd_ls,
    cmd_mv,
    cmd_rm,
    cmd_undo,
    cmd_unzip,
    cmd_zip,
)
from src.config import SHELL_CONFIG, get_project_root

# Создаем экземпляр Typer
app = typer.Typer()


# Глобальное состояние оболочки
class ShellState:
    def __init__(self):
        self.current_dir = os.getcwd()
        self.history = []
        self.last_command = None


# Глобальный экземпляр состояния (будет переопределен в main.py)
shell_state = ShellState()

# Настройка логирования
_logging_setup = False


def setup_logging():
    """Настройка логирования (вызывается только один раз)"""
    global _logging_setup
    if _logging_setup:
        return  # Уже настроено
    logger = logging.getLogger("minishell")
    logger.setLevel(logging.INFO)
    # Удаляем существующие обработчики, если есть
    logger.handlers.clear()
    # Получаем путь к файлу лога в корне проекта

    project_root = get_project_root()
    log_file = project_root / SHELL_CONFIG["log_file"]
    # Один обработчик на файл
    file_handler = logging.FileHandler(str(log_file), mode="a", encoding="utf-8")
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    # Отключаем propagate чтобы избежать дублирования
    logger.propagate = False
    _logging_setup = True


def log_command(command: str, success: bool = True, error_msg: str = ""):
    """Логирование команды с контекстом"""
    logger = logging.getLogger("minishell")
    # Убеждаемся, что логирование настроено
    if not logger.handlers:
        setup_logging()
        logger = logging.getLogger("minishell")

    # Получаем имя пользователя (работает в Windows и Unix)
    username = os.getenv("USER") or os.getenv("USERNAME") or "unknown"

    # Добавляем больше контекста
    context = f"[CWD: {os.getcwd()}] [USER: {username}]"

    if success:
        logger.info(f"{context} {command} - SUCCESS")
    else:
        logger.error(f"{context} {command} - ERROR: {error_msg}")


@app.command()
def ls(
    path: str = typer.Argument(".", help="Путь к каталогу"),
    long: bool = typer.Option(False, "-l", "--long", help="Подробное отображение"),
):
    """Отображение списка файлов и каталогов"""
    try:
        result = cmd_ls(path, long)
        if long:
            print(f"{'Name':<30} {'Size':<10} {'Modified':<20} {'Mode':<10}")
            print("-" * 70)
            for item in result:
                print(f"{item.name:<30} {item.size:<10} {item.modified:<20} {item.mode:<10}")
        else:
            for item in result:
                print(item)
        log_command(f"ls {'-l ' if long else ''}{path}")
    except (FileNotFoundError, NotADirectoryError) as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"ls {'-l ' if long else ''}{path}", False, error_msg)
        raise
    except PermissionError as e:
        error_msg = f"Нет доступа к каталогу: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"ls {'-l ' if long else ''}{path}", False, error_msg)
        raise
    except OSError as e:
        error_msg = f"Системная ошибка при чтении каталога: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"ls {'-l ' if long else ''}{path}", False, error_msg)
        raise


@app.command()
def cd(path: str = typer.Argument(..., help="Путь к каталогу")):
    """Переход в указанный каталог"""
    try:
        new_path = cmd_cd(path)
        shell_state.current_dir = new_path
        print(f"Текущий каталог: {shell_state.current_dir}")
        log_command(f"cd {path}")
    except (FileNotFoundError, NotADirectoryError) as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"cd {path}", False, error_msg)
        raise
    except PermissionError as e:
        error_msg = f"Нет доступа к каталогу: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"cd {path}", False, error_msg)
        raise
    except OSError as e:
        error_msg = f"Системная ошибка при переходе в каталог: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"cd {path}", False, error_msg)
        raise


@app.command()
def cat(file: str = typer.Argument(..., help="Имя файла")):
    """Вывод содержимого файла"""
    try:
        content = cmd_cat(file)
        print(content)
        log_command(f"cat {file}")
    except FileNotFoundError as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"cat {file}", False, error_msg)
        raise
    except IsADirectoryError as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"cat {file}", False, error_msg)
        raise
    except PermissionError as e:
        error_msg = f"Нет доступа к файлу: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"cat {file}", False, error_msg)
        raise
    except UnicodeDecodeError as e:
        error_msg = f"Ошибка декодирования файла (неверная кодировка): {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"cat {file}", False, error_msg)
        raise
    except OSError as e:
        error_msg = f"Системная ошибка при чтении файла: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"cat {file}", False, error_msg)
        raise


@app.command()
def cp(
    source: str = typer.Argument(..., help="Источник"),
    destination: str = typer.Argument(..., help="Назначение"),
    recursive: bool = typer.Option(False, "-r", "--recursive", help="Рекурсивное копирование"),
):
    """Копирование файлов/каталогов"""
    try:
        src, dst = cmd_cp(source, destination, recursive)
        print(f"Скопировано: {src} -> {dst}")
        log_command(f"cp {'-r ' if recursive else ''}{source} {destination}")
    except FileNotFoundError as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"cp {'-r ' if recursive else ''}{source} {destination}", False, error_msg)
        raise
    except ValueError as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"cp {'-r ' if recursive else ''}{source} {destination}", False, error_msg)
        raise
    except PermissionError as e:
        error_msg = f"Нет доступа для копирования: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"cp {'-r ' if recursive else ''}{source} {destination}", False, error_msg)
        raise
    except Exception as e:
        error_msg = f"Ошибка при копировании: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"cp {'-r ' if recursive else ''}{source} {destination}", False, error_msg)
        raise


@app.command()
def mv(
    source: str = typer.Argument(..., help="Источник"),
    destination: str = typer.Argument(..., help="Назначение"),
):
    """Перемещение/переименование файлов/каталогов"""
    try:
        src, dst = cmd_mv(source, destination)
        print(f"Перемещено: {src} -> {dst}")
        log_command(f"mv {source} {destination}")
    except FileNotFoundError as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"mv {source} {destination}", False, error_msg)
        raise
    except PermissionError as e:
        error_msg = f"Нет доступа для перемещения: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"mv {source} {destination}", False, error_msg)
        raise
    except Exception as e:
        error_msg = f"Ошибка при перемещении: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"mv {source} {destination}", False, error_msg)
        raise


@app.command()
def rm(
    target: str = typer.Argument(..., help="Цель для удаления"),
    recursive: bool = typer.Option(False, "-r", "--recursive", help="Рекурсивное удаление"),
    force: bool = typer.Option(
        False, "-f", "--force", help="Принудительное удаление без подтверждения"
    ),
):
    """Удаление файлов/каталогов"""
    try:

        def confirm_callback(path: str, is_directory: bool) -> bool:
            if is_directory:
                confirmation = input(f"Удалить каталог {path} и всё его содержимое? (y/n): ")
            else:
                confirmation = input(f"Удалить файл {path}? (y/n): ")
            if confirmation.lower() != "y":
                print("Отменено")
                return False
            return True

        deleted = cmd_rm(target, recursive, force, None if force else confirm_callback)
        print(f"Удалено: {deleted}")
        log_command(f"rm {'-r ' if recursive else ''}{'-f ' if force else ''}{target}")
    except ValueError as e:
        error_msg = str(e)
        if "отменена" in error_msg.lower() or "отменено" in error_msg.lower():
            # Пользователь отменил операцию - не логируем как ошибку
            return
        print(f"Ошибка: {error_msg}")
        log_command(
            f"rm {'-r ' if recursive else ''}{'-f ' if force else ''}{target}",
            False,
            error_msg,
        )
        raise
    except FileNotFoundError as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(
            f"rm {'-r ' if recursive else ''}{'-f ' if force else ''}{target}",
            False,
            error_msg,
        )
        raise
    except PermissionError as e:
        error_msg = f"Нет доступа для удаления: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(
            f"rm {'-r ' if recursive else ''}{'-f ' if force else ''}{target}",
            False,
            error_msg,
        )
        raise
    except OSError as e:
        error_msg = f"Системная ошибка при удалении: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(
            f"rm {'-r ' if recursive else ''}{'-f ' if force else ''}{target}",
            False,
            error_msg,
        )
        raise


@app.command()
def history(n: int = typer.Option(10, "-n", help="Количество команд для показа")):
    """История команд"""
    try:
        result = cmd_history(shell_state.history, n)
        for num, cmd in result:
            print(f"{num}: {cmd}")
        log_command(f"history -n {n}")
    except ValueError as e:
        error_msg = f"Неверное значение параметра: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"history -n {n}", False, error_msg)
        raise
    except (IndexError, AttributeError) as e:
        error_msg = f"Ошибка доступа к истории: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"history -n {n}", False, error_msg)
        raise


@app.command()
def undo():
    """Отмена последней команды"""
    try:
        last_cmd = cmd_undo(shell_state.last_command)
        if not last_cmd:
            print("Нет команд для отмены")
            return
        print(f"Отмена команды: {last_cmd}")
        log_command("undo")
    except (AttributeError, OSError) as e:
        error_msg = f"Ошибка при отмене команды: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command("undo", False, error_msg)
        raise


@app.command()
def grep(
    pattern: str = typer.Argument(..., help="Шаблон для поиска"),
    path: str = typer.Argument(..., help="Путь для поиска"),
    recursive: bool = typer.Option(False, "-r", "--recursive", help="Рекурсивный поиск"),
    ignore_case: bool = typer.Option(False, "-i", "--ignore-case", help="Игнорировать регистр"),
):
    """Поиск файлов по содержимому"""
    try:
        import re

        results = cmd_grep(pattern, path, recursive, ignore_case)
        for match in results:
            print(f"{match.file_path}:{match.line_number}: {match.line}")
        log_command(
            f"grep {'-r ' if recursive else ''}{'-i ' if ignore_case else ''}{pattern} {path}"
        )
    except FileNotFoundError as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(
            f"grep {'-r ' if recursive else ''}{'-i ' if ignore_case else ''}{pattern} {path}",
            False,
            error_msg,
        )
        raise
    except re.error as e:
        error_msg = f"Неверный регулярный выражение: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(
            f"grep {'-r ' if recursive else ''}{'-i ' if ignore_case else ''}{pattern} {path}",
            False,
            error_msg,
        )
        raise
    except PermissionError as e:
        error_msg = f"Нет доступа для поиска: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(
            f"grep {'-r ' if recursive else ''}{'-i ' if ignore_case else ''}{pattern} {path}",
            False,
            error_msg,
        )
        raise
    except OSError as e:
        error_msg = f"Системная ошибка при поиске: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(
            f"grep {'-r ' if recursive else ''}{'-i ' if ignore_case else ''}{pattern} {path}",
            False,
            error_msg,
        )
        raise


@app.command()
def zip(
    source: str = typer.Argument(..., help="Исходный каталог"),
    archive: str = typer.Argument(..., help="Имя архива"),
):
    """Создание ZIP архива"""
    try:
        import zipfile

        archive_path = cmd_zip(source, archive)
        print(f"Создан архив: {archive_path}")
        log_command(f"zip {source} {archive}")
    except FileNotFoundError as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"zip {source} {archive}", False, error_msg)
        raise
    except PermissionError as e:
        error_msg = f"Нет доступа для создания архива: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"zip {source} {archive}", False, error_msg)
        raise
    except zipfile.BadZipFile as e:
        error_msg = f"Ошибка формата архива: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"zip {source} {archive}", False, error_msg)
        raise
    except zipfile.LargeZipFile as e:
        error_msg = f"Архив слишком большой: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"zip {source} {archive}", False, error_msg)
        raise
    except OSError as e:
        error_msg = f"Системная ошибка при создании архива: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"zip {source} {archive}", False, error_msg)
        raise


@app.command()
def unzip(
    archive: str = typer.Argument(..., help="Имя архива"),
    destination: str = typer.Argument(".", help="Каталог для распаковки"),
):
    """Распаковка ZIP архива"""
    try:
        import zipfile

        arch, dest = cmd_unzip(archive, destination)
        print(f"Распакован архив: {arch} -> {dest}")
        log_command(f"unzip {archive} {destination}")
    except FileNotFoundError as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"unzip {archive} {destination}", False, error_msg)
        raise
    except PermissionError as e:
        error_msg = f"Нет доступа для распаковки архива: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"unzip {archive} {destination}", False, error_msg)
        raise
    except zipfile.BadZipFile as e:
        error_msg = f"Поврежденный или неверный формат архива: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"unzip {archive} {destination}", False, error_msg)
        raise
    except OSError as e:
        error_msg = f"Системная ошибка при распаковке архива: {str(e)}"
        print(f"Ошибка: {error_msg}")
        log_command(f"unzip {archive} {destination}", False, error_msg)
        raise


@app.command()
def help(cmd: str = typer.Argument(None, help="Команда для подробной справки")):
    """
    Показать справку по командам

    Без аргументов - показывает список всех команд.
    С аргументом - показывает подробную справку по указанной команде.
    """
    if cmd:
        # Показываем справку для конкретной команды через Typer
        print(f"\nПодробная справка для команды '{cmd}':\n")
        print(f"Используйте: {cmd} --help\n")
        # Пытаемся вызвать встроенную справку Typer
        import sys

        original_argv = sys.argv
        try:
            sys.argv = ["minishell", cmd, "--help"]
            app()
        except SystemExit:
            pass  # Typer вызывает SystemExit при --help
        finally:
            sys.argv = original_argv
    else:
        # Показываем общую справку
        help_text = """
    Доступные команды:

    Основные команды (Easy):
    ls [path] [-l]          - список файлов и каталогов
    cd <path>               - переход в каталог
    cat <file>              - вывод содержимого файла
    cp <source> <dest> [-r] - копирование
    mv <source> <dest>      - перемещение/переименование
    rm <target> [-r] [-f]   - удаление
    history [-n]            - история команд
    undo                    - отмена последней команды

    Дополнительные команды (Medium):
    grep <pattern> <path> [-r] [-i] - поиск по содержимому
    zip <source> <archive>          - создание ZIP архива
    unzip <archive> [dest]          - распаковка ZIP

    Справка и выход:
      help [команда]         - эта справка (или справка по команде)
      exit                    - выход из оболочки

    💡 Для подробной справки используйте:
       - help <команда>     - например: help ls
       - <команда> --help   - например: ls --help
    """
        print(help_text)
    log_command("help" + (f" {cmd}" if cmd else ""))


@app.command()
def exit():
    """Выход из оболочки"""
    print("До свидания!")
    log_command("exit")
    sys.exit(0)
