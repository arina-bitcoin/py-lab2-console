import logging
import os
import shutil
import sys
from datetime import datetime

import typer

# Создаем экземпляр Typer
app = typer.Typer()


# Глобальное состояние оболочки
class ShellState:
    def __init__(self):
        self.current_dir = os.getcwd()
        self.history = []
        self.last_command = None


# Глобальный объект состояния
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
    from src.config import SHELL_CONFIG, get_project_root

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


def resolve_path(path: str) -> str:
    """
    Преобразует путь, расширяет ~, обрабатывает относительные пути.
    Если путь пустой — возвращает текущую директорию.
    Возвращает абсолютный нормализованный путь для работы с файловой системой.
    """
    if not path or path.strip() == "":
        return os.getcwd()
    # Расширяем домашнюю директорию
    path = os.path.expanduser(path)
    # Возвращаем абсолютный нормализованный путь
    return os.path.normpath(os.path.abspath(path))


@app.command()
def ls(
    path: str = typer.Argument(".", help="Путь к каталогу"),
    long: bool = typer.Option(False, "-l", "--long", help="Подробное отображение"),
):
    """Отображение списка файлов и каталогов"""
    try:
        # Если путь не передан явно (только опции), используем текущую директорию
        # Но проверяем, не является ли это попыткой запустить ls без аргументов
        if not path:
            path = "."
        resolved_path = resolve_path(path)
        if not os.path.exists(resolved_path):
            raise FileNotFoundError(f"Каталог {resolved_path} не существует")

        # Проверяем, что путь является директорией, а не файлом
        if not os.path.isdir(resolved_path):
            raise NotADirectoryError(f"{resolved_path} не является каталогом")

        items = os.listdir(resolved_path)
        if long:
            print(f"{'Name':<30} {'Size':<10} {'Modified':<20} {'Mode':<10}")
            print("-" * 70)
            for item in items:
                full_path = os.path.join(resolved_path, item)
                stat = os.stat(full_path)
                modified = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                print(f"{item:<30} {stat.st_size:<10} {modified:<20} {stat.st_mode:<10}")
        else:
            for item in items:
                print(item)

        log_command(f"ls {'-l ' if long else ''}{path}")

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"ls {'-l ' if long else ''}{path}", False, error_msg)
        raise  # Пробрасываем исключение для тестов


@app.command()
def cd(path: str = typer.Argument(..., help="Путь к каталогу")):
    """Переход в указанный каталог"""
    try:
        resolved_path = resolve_path(path)
        if not os.path.exists(resolved_path):
            raise FileNotFoundError(f"Каталог {resolved_path} не существует")
        if not os.path.isdir(resolved_path):
            raise NotADirectoryError(f"{resolved_path} не является каталогом")

        os.chdir(resolved_path)
        shell_state.current_dir = os.getcwd()
        print(f"Текущий каталог: {shell_state.current_dir}")
        log_command(f"cd {path}")

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"cd {path}", False, error_msg)
        raise  # Пробрасываем исключение для тестов


@app.command()
def cat(file: str = typer.Argument(..., help="Имя файла")):
    """Вывод содержимого файла"""
    try:
        resolved_file = resolve_path(file)
        if not os.path.exists(resolved_file):
            raise FileNotFoundError(f"Файл {resolved_file} не существует")
        if os.path.isdir(resolved_file):
            raise IsADirectoryError(f"{resolved_file} является каталогом")

        with open(resolved_file, "r", encoding="utf-8") as f:
            content = f.read()
            print(content)

        log_command(f"cat {file}")

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"cat {file}", False, error_msg)
        raise  # Пробрасываем исключение для тестов


@app.command()
def cp(
    source: str = typer.Argument(..., help="Источник"),
    destination: str = typer.Argument(..., help="Назначение"),
    recursive: bool = typer.Option(False, "-r", "--recursive", help="Рекурсивное копирование"),
):
    """Копирование файлов/каталогов"""
    try:
        resolved_source = resolve_path(source)
        resolved_dest = resolve_path(destination)
        if not os.path.exists(resolved_source):
            raise FileNotFoundError(f"Источник {resolved_source} не существует")

        if os.path.isdir(resolved_source) and not recursive:
            raise ValueError(
                f"{resolved_source} является каталогом. "
                f"Используйте -r для рекурсивного копирования"
            )
        # Если источник - файл, а назначение - директория, добавляем имя файла к пути
        if os.path.isfile(resolved_source) and os.path.isdir(resolved_dest):
            resolved_dest = os.path.join(resolved_dest, os.path.basename(resolved_source))

        if os.path.isdir(resolved_source):
            shutil.copytree(resolved_source, resolved_dest)
        else:
            shutil.copy2(resolved_source, resolved_dest)

        print(f"Скопировано: {source} -> {destination}")
        log_command(f"cp {'-r ' if recursive else ''}{source} {destination}")

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"cp {'-r ' if recursive else ''}{source} {destination}", False, error_msg)
        raise  # Пробрасываем исключение для тестов


@app.command()
def mv(
    source: str = typer.Argument(..., help="Источник"),
    destination: str = typer.Argument(..., help="Назначение"),
):
    """Перемещение/переименование файлов/каталогов"""
    try:
        resolved_source = resolve_path(source)
        resolved_dest = resolve_path(destination)

        if not os.path.exists(resolved_source):
            raise FileNotFoundError(f"Источник {resolved_source} не существует")

        shutil.move(resolved_source, resolved_dest)
        print(f"Перемещено: {source} -> {destination}")
        log_command(f"mv {source} {destination}")

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"mv {source} {destination}", False, error_msg)
        raise  # Пробрасываем исключение для тестов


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
        resolved_target = resolve_path(target)

        # Защита от удаления системных каталогов
        protected_paths = ["/", os.path.expanduser("~")]
        if (
            resolved_target in protected_paths
            or os.path.dirname(resolved_target) in protected_paths
        ):
            raise PermissionError("Запрещено удалять системные каталоги")

        if not os.path.exists(resolved_target):
            raise FileNotFoundError(f"Цель {resolved_target} не существует")

        if os.path.isdir(resolved_target):
            if not recursive:
                raise ValueError(
                    f"{resolved_target} является каталогом."
                    f" Используйте -r для рекурсивного удаления"
                )

            if not force:
                confirmation = input(
                    f"Удалить каталог {resolved_target} и всё его содержимое? (y/n): "
                )
                if confirmation.lower() != "y":
                    print("Отменено")
                    return

            shutil.rmtree(resolved_target)
        else:
            if not force:
                confirmation = input(f"Удалить файл {resolved_target}? (y/n): ")
                if confirmation.lower() != "y":
                    print("Отменено")
                    return

            os.remove(resolved_target)

        print(f"Удалено: {target}")
        log_command(f"rm {'-r ' if recursive else ''}{'-f ' if force else ''}{target}")

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(
            f"rm {'-r ' if recursive else ''}{'-f ' if force else ''}{target}",
            False,
            error_msg,
        )
        raise  # Пробрасываем исключение для тестов


@app.command()
def history(n: int = typer.Option(10, "-n", help="Количество команд для показа")):
    """История команд"""
    try:
        start_idx = max(0, len(shell_state.history) - n)
        for i, cmd in enumerate(shell_state.history[start_idx:], start=start_idx + 1):
            print(f"{i}: {cmd}")

        log_command(f"history -n {n}")

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"history -n {n}", False, error_msg)


@app.command()
def undo():
    """Отмена последней команды"""
    try:
        if not shell_state.last_command:
            print("Нет команд для отмены")
            return

        # Здесь можно реализовать логику отмены
        print(f"Отмена команды: {shell_state.last_command}")
        log_command("undo")

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command("undo", False, error_msg)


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

        resolved_path = resolve_path(path)
        flags = re.IGNORECASE if ignore_case else 0
        pattern_re = re.compile(pattern, flags)

        def search_in_file(file_path):
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    for line_num, line in enumerate(f, 1):
                        if pattern_re.search(line):
                            print(f"{file_path}:{line_num}: {line.strip()}")
            except Exception:
                pass  # Игнорируем ошибки чтения файлов

        if os.path.isfile(resolved_path):
            search_in_file(resolved_path)
        elif os.path.isdir(resolved_path):
            for root, dirs, files in os.walk(resolved_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    search_in_file(file_path)
                if not recursive:
                    break
        else:
            raise FileNotFoundError(f"Путь {resolved_path} не существует")

        log_command(
            f"grep {'-r ' if recursive else ''}{'-i ' if ignore_case else ''}{pattern} {path}"
        )

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(
            f"grep {'-r ' if recursive else ''}{'-i ' if ignore_case else ''}{pattern} {path}",
            False,
            error_msg,
        )
        raise  # Пробрасываем исключение для тестов


@app.command()
def zip(
    source: str = typer.Argument(..., help="Исходный каталог"),
    archive: str = typer.Argument(..., help="Имя архива"),
):
    """Создание ZIP архива"""
    try:
        import zipfile

        resolved_source = resolve_path(source)
        resolved_archive = resolve_path(archive)

        if not os.path.exists(resolved_source):
            raise FileNotFoundError(f"Источник {resolved_source} не существует")

        with zipfile.ZipFile(resolved_archive, "w", zipfile.ZIP_DEFLATED) as zipf:
            if os.path.isfile(resolved_source):
                zipf.write(resolved_source, os.path.basename(resolved_source))
            else:
                for root, dirs, files in os.walk(resolved_source):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, resolved_source)
                        zipf.write(file_path, arcname)

        print(f"Создан архив: {archive}")
        log_command(f"zip {source} {archive}")

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"zip {source} {archive}", False, error_msg)
        raise  # Пробрасываем исключение для тестов


@app.command()
def unzip(
    archive: str = typer.Argument(..., help="Имя архива"),
    destination: str = typer.Argument(".", help="Каталог для распаковки"),
):
    """Распаковка ZIP архива"""
    try:
        import zipfile

        resolved_archive = resolve_path(archive)
        resolved_dest = resolve_path(destination)

        if not os.path.exists(resolved_archive):
            raise FileNotFoundError(f"Архив {resolved_archive} не существует")

        with zipfile.ZipFile(resolved_archive, "r") as zipf:
            zipf.extractall(resolved_dest)

        print(f"Распакован архив: {archive} -> {destination}")
        log_command(f"unzip {archive} {destination}")

    except Exception as e:
        error_msg = str(e)
        print(f"Ошибка: {error_msg}")
        log_command(f"unzip {archive} {destination}", False, error_msg)
        raise  # Пробрасываем исключение для тестов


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
