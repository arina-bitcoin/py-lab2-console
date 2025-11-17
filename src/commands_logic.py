"""
Модуль с чистой бизнес-логикой команд.
Не зависит от UI (Typer, print, и т.д.)
"""

import os
import re
import shutil
import zipfile
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, List, Optional, Tuple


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


@dataclass
class FileInfo:
    """Информация о файле для ls -l"""

    name: str
    size: int
    modified: str
    mode: int


@dataclass
class GrepMatch:
    """Результат поиска grep"""

    file_path: str
    line_number: int
    line: str


# ==================== LS ====================


def cmd_ls(path: str = ".", long_format: bool = False) -> List[str] | List[FileInfo]:
    """
    Получить список файлов в каталоге.

    Args:
        path: Путь к каталогу
        long_format: Если True, возвращает детальную информацию

    Returns:
        Если long_format=False: список имен файлов
        Если long_format=True: список FileInfo

    Raises:
        FileNotFoundError: Каталог не существует
        NotADirectoryError: Путь не является каталогом
        PermissionError: Нет доступа к каталогу
        OSError: Системная ошибка
    """
    if not path:
        path = "."
    resolved_path = resolve_path(path)
    if not os.path.exists(resolved_path):
        raise FileNotFoundError(f"Каталог {resolved_path} не существует")
    if not os.path.isdir(resolved_path):
        raise NotADirectoryError(f"{resolved_path} не является каталогом")

    items = os.listdir(resolved_path)
    if not long_format:
        return items

    result = []
    for item in items:
        full_path = os.path.join(resolved_path, item)
        stat = os.stat(full_path)
        modified = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        result.append(FileInfo(name=item, size=stat.st_size, modified=modified, mode=stat.st_mode))
    return result


# ==================== CD ====================


def cmd_cd(path: str) -> str:
    """
    Перейти в указанный каталог.

    Args:
        path: Путь к каталогу

    Returns:
        Новый текущий путь

    Raises:
        FileNotFoundError: Каталог не существует
        NotADirectoryError: Путь не является каталогом
        PermissionError: Нет доступа к каталогу
        OSError: Системная ошибка
    """
    resolved_path = resolve_path(path)
    if not os.path.exists(resolved_path):
        raise FileNotFoundError(f"Каталог {resolved_path} не существует")
    if not os.path.isdir(resolved_path):
        raise NotADirectoryError(f"{resolved_path} не является каталогом")

    os.chdir(resolved_path)
    return os.getcwd()


# ==================== CAT ====================


def cmd_cat(file: str) -> str:
    """
    Прочитать содержимое файла.

    Args:
        file: Путь к файлу

    Returns:
        Содержимое файла

    Raises:
        FileNotFoundError: Файл не существует
        IsADirectoryError: Путь является каталогом
        PermissionError: Нет доступа к файлу
        UnicodeDecodeError: Ошибка декодирования
        OSError: Системная ошибка
    """
    resolved_file = resolve_path(file)
    if not os.path.exists(resolved_file):
        raise FileNotFoundError(f"Файл {resolved_file} не существует")
    if os.path.isdir(resolved_file):
        raise IsADirectoryError(f"{resolved_file} является каталогом")

    with open(resolved_file, "r", encoding="utf-8") as f:
        return f.read()


# ==================== CP ====================


def cmd_cp(source: str, destination: str, recursive: bool = False) -> Tuple[str, str]:
    """
    Копировать файл или каталог.

    Args:
        source: Путь к источнику
        destination: Путь к назначению
        recursive: Рекурсивное копирование для каталогов

    Returns:
        Кортеж (source, destination) с фактическими путями

    Raises:
        FileNotFoundError: Источник не существует
        ValueError: Каталог без флага -r
        PermissionError: Нет доступа
        shutil.Error: Ошибка копирования
        OSError: Системная ошибка
    """
    resolved_source = resolve_path(source)
    resolved_dest = resolve_path(destination)
    if not os.path.exists(resolved_source):
        raise FileNotFoundError(f"Источник {resolved_source} не существует")

    if os.path.isdir(resolved_source) and not recursive:
        raise ValueError(
            f"{resolved_source} является каталогом. " f"Используйте -r для рекурсивного копирования"
        )

    # Если источник - файл, а назначение - директория, добавляем имя файла к пути
    if os.path.isfile(resolved_source) and os.path.isdir(resolved_dest):
        resolved_dest = os.path.join(resolved_dest, os.path.basename(resolved_source))

    if os.path.isdir(resolved_source):
        shutil.copytree(resolved_source, resolved_dest)
    else:
        shutil.copy2(resolved_source, resolved_dest)

    return (source, destination)


# ==================== MV ====================


def cmd_mv(source: str, destination: str) -> Tuple[str, str]:
    """
    Переместить или переименовать файл/каталог.

    Args:
        source: Путь к источнику
        destination: Путь к назначению

    Returns:
        Кортеж (source, destination)

    Raises:
        FileNotFoundError: Источник не существует
        PermissionError: Нет доступа
        shutil.Error: Ошибка перемещения
        OSError: Системная ошибка
    """
    resolved_source = resolve_path(source)
    resolved_dest = resolve_path(destination)

    if not os.path.exists(resolved_source):
        raise FileNotFoundError(f"Источник {resolved_source} не существует")

    shutil.move(resolved_source, resolved_dest)
    return (source, destination)


# ==================== RM ====================


def cmd_rm(
    target: str,
    recursive: bool = False,
    force: bool = False,
    confirm_callback: Optional[Callable[[str, bool], bool]] = None,
) -> str:
    """
    Удалить файл или каталог.

    Args:
        target: Путь к цели
        recursive: Рекурсивное удаление для каталогов
        force: Принудительное удаление без подтверждения
        confirm_callback: Функция для подтверждения удаления.
                         Принимает (path, is_directory) -> bool

    Returns:
        Путь к удаленному объекту

    Raises:
        FileNotFoundError: Цель не существует
        ValueError: Каталог без флага -r
        PermissionError: Нет доступа или попытка удалить системный каталог
        OSError: Системная ошибка
    """
    resolved_target = resolve_path(target)

    # Защита от удаления системных каталогов
    protected_paths = ["/", os.path.expanduser("~")]
    if resolved_target in protected_paths or os.path.dirname(resolved_target) in protected_paths:
        raise PermissionError("Запрещено удалять системные каталоги")

    if not os.path.exists(resolved_target):
        raise FileNotFoundError(f"Цель {resolved_target} не существует")

    is_directory = os.path.isdir(resolved_target)
    if is_directory:
        if not recursive:
            raise ValueError(
                f"{resolved_target} является каталогом."
                f" Используйте -r для рекурсивного удаления"
            )

        if not force and confirm_callback:
            if not confirm_callback(resolved_target, True):
                raise ValueError("Операция отменена пользователем")

        shutil.rmtree(resolved_target)
    else:
        if not force and confirm_callback:
            if not confirm_callback(resolved_target, False):
                raise ValueError("Операция отменена пользователем")

        os.remove(resolved_target)

    return target


# ==================== HISTORY ====================


def cmd_history(history: List[str], n: int = 10) -> List[Tuple[int, str]]:
    """
    Получить историю команд.

    Args:
        history: Список команд из истории
        n: Количество последних команд

    Returns:
        Список кортежей (номер, команда)

    Raises:
        ValueError: Неверное значение параметра
        IndexError: Ошибка доступа к истории
        AttributeError: Ошибка доступа к истории
    """
    start_idx = max(0, len(history) - n)
    result = []
    for i, cmd in enumerate(history[start_idx:], start=start_idx + 1):
        result.append((i, cmd))
    return result


# ==================== UNDO ====================


def cmd_undo(last_command: Optional[str]) -> Optional[str]:
    """
    Получить последнюю команду для отмены.

    Args:
        last_command: Последняя выполненная команда

    Returns:
        Последняя команда или None, если нет команд

    Raises:
        AttributeError: Ошибка доступа к состоянию
        OSError: Системная ошибка
    """
    return last_command


# ==================== GREP ====================


def cmd_grep(
    pattern: str, path: str, recursive: bool = False, ignore_case: bool = False
) -> List[GrepMatch]:
    """
    Найти совпадения по содержимому файлов.

    Args:
        pattern: Регулярное выражение для поиска
        path: Путь для поиска
        recursive: Рекурсивный поиск в каталогах
        ignore_case: Игнорировать регистр

    Returns:
        Список совпадений GrepMatch

    Raises:
        FileNotFoundError: Путь не существует
        re.error: Неверное регулярное выражение
        PermissionError: Нет доступа
        OSError: Системная ошибка
    """
    resolved_path = resolve_path(path)
    flags = re.IGNORECASE if ignore_case else 0
    pattern_re = re.compile(pattern, flags)

    results = []

    def search_in_file(file_path: str):
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                for line_num, line in enumerate(f, 1):
                    if pattern_re.search(line):
                        results.append(
                            GrepMatch(file_path=file_path, line_number=line_num, line=line.strip())
                        )
        except (PermissionError, UnicodeDecodeError, OSError):
            pass  # Игнорируем ошибки чтения отдельных файлов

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

    return results


# ==================== ZIP ====================


def cmd_zip(source: str, archive: str) -> str:
    """
    Создать ZIP архив.

    Args:
        source: Путь к источнику
        archive: Путь к архиву

    Returns:
        Путь к созданному архиву

    Raises:
        FileNotFoundError: Источник не существует
        PermissionError: Нет доступа
        zipfile.BadZipFile: Ошибка формата
        zipfile.LargeZipFile: Архив слишком большой
        OSError: Системная ошибка
    """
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

    return archive


# ==================== UNZIP ====================


def cmd_unzip(archive: str, destination: str = ".") -> Tuple[str, str]:
    """
    Распаковать ZIP архив.

    Args:
        archive: Путь к архиву
        destination: Каталог для распаковки

    Returns:
        Кортеж (archive, destination)

    Raises:
        FileNotFoundError: Архив не существует
        PermissionError: Нет доступа
        zipfile.BadZipFile: Поврежденный архив
        OSError: Системная ошибка
    """
    resolved_archive = resolve_path(archive)
    resolved_dest = resolve_path(destination)

    if not os.path.exists(resolved_archive):
        raise FileNotFoundError(f"Архив {resolved_archive} не существует")

    with zipfile.ZipFile(resolved_archive, "r") as zipf:
        zipf.extractall(resolved_dest)

    return (archive, destination)
