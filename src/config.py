import os
import sys
from pathlib import Path

from src.constants import SHELL_CONFIG


def get_project_root() -> Path:
    """Определить корневую директорию проекта"""
    # Ищм корень проекта относительно расположения этого файла
    # config.py находится в src/, значит корень на уровень выше
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent  # src -> корень проекта

    # Альтернативный способ: ищем файлы-маркеры проекта
    if (
        (project_root / "pyproject.toml").exists()
        or (project_root / "README.md").exists()
        or (project_root / "requirements.txt").exists()
    ):
        return project_root

    # Если не нашли маркеры, используем текущую рабочую директорию
    return Path.cwd()


def get_config_path(filename: str) -> Path:
    """Получить путь к файлу конфигурации в папке проекта"""
    project_root = get_project_root()
    # Сохраняем файлы конфигурации в корне проекта
    return project_root / filename


def load_history() -> list:
    """Загрузить историю команд"""
    history_file = get_config_path(SHELL_CONFIG["history_file"])
    if history_file.exists():
        with open(history_file, "r", encoding="utf-8") as f:
            return [line.strip() for line in f.readlines()]
    return []


def save_history(history: list):
    """Сохранить историю команд в .minishell_history"""
    if not history:
        return  # Не сохраняем пустую историю

    history_file = get_config_path(SHELL_CONFIG["history_file"])
    # Убеждаемся, что директория существует
    try:
        history_file.parent.mkdir(parents=True, exist_ok=True)
    except (OSError, PermissionError) as e:
        print(
            f"Ошибка: не удалось создать директорию {history_file.parent}: {e}",
            file=sys.stderr,
        )
        return

    try:
        # Фильтруем пустые команды перед сохранением
        commands_to_save = [
            str(cmd).strip()
            for cmd in history[-SHELL_CONFIG["max_history_size"] :]
            if cmd and str(cmd).strip()
        ]

        if not commands_to_save:
            return  # Нет команд для сохранения

        # Используем временный файл для атомарной записи
        temp_file = history_file.with_suffix(".tmp")

        with open(temp_file, "w", encoding="utf-8") as f:
            for command in commands_to_save:
                f.write(command + "\n")
            # Гарантируем, что данные записаны на диск до закрытия файла
            f.flush()
            if hasattr(f, "fileno"):
                try:
                    os.fsync(f.fileno())
                except (OSError, AttributeError):
                    pass  # fsync не поддерживается на некоторых системах

        # Атомарно заменяем старый файл новым
        try:
            if history_file.exists():
                history_file.unlink()
            temp_file.replace(history_file)
        except (OSError, PermissionError) as e:
            # Если не удалось заменить, пытаемся удалить временный файл
            try:
                temp_file.unlink()
            except Exception:
                pass
            raise e

    except (IOError, OSError, PermissionError) as e:
        # Выводим предупреждение, но не критично для работы оболочки
        print(
            f"Предупреждение: не удалось сохранить историю в {history_file}: {e}",
            file=sys.stderr,
        )
