import os
import shutil
import tempfile
from pathlib import Path


def create_env():
    """
    Создает изолированное тестовое окружение с файлами и директориями

    Returns:
        dict: Словарь с информацией о тестовом окружении:
            - test_dir: временная директория
            - original_dir: оригинальная рабочая директория
    """
    # Сохраняем текущую директорию
    original_dir = os.getcwd()

    # Создаем временную директорию для тестов
    test_dir = tempfile.mkdtemp(prefix="minishell_test_")

    # Переходим в тестовую директорию
    os.chdir(test_dir)

    # Создаем структуру тестовых файлов и директорий
    # Файлы
    with open("test_file.txt", "w", encoding="utf-8") as f:
        f.write("Hello, World!\nThis is a test file.")

    with open("test_file2.txt", "w", encoding="utf-8") as f:
        f.write("Hi body!\nTesting is important.\n bebebebebebebe")

    with open("test_file_empty.txt", "w", encoding="utf-8") as f:
        pass  # Пустой файл

    with open("special_chars.txt", "w", encoding="utf-8") as f:
        f.write("пкккккк: !@#$%^&*()\nUnicode: Привет, кручу казиииииик\n")

    # Директории
    os.makedirs("test_dir", exist_ok=True)
    os.makedirs("nested/deep", exist_ok=True)

    # Файлы в директориях
    with open("test_dir/nested_file.txt", "w", encoding="utf-8") as f:
        f.write("Nested file content\nPattern here")

    with open("nested/deep/deep_file.txt", "w", encoding="utf-8") as f:
        f.write("Deep nested file\nAnother pattern")

    return {"test_dir": Path(test_dir), "original_dir": original_dir}


def cleanup_test_env(env):
    """
    Очищает тестовое окружение

    Args:
        env: Словарь с информацией о тестовом окружении из create_test_env
    """
    # Возвращаемся в оригинальную директорию
    try:
        os.chdir(env["original_dir"])
    except Exception:
        pass  # Игнорируем ошибки при смене директории

    # Удаляем временную директорию
    test_dir = env["test_dir"]
    if test_dir.exists():
        try:
            shutil.rmtree(str(test_dir))
        except Exception:
            pass  # Игнорируем ошибки удаления (файлы могут быть заблокированы)
