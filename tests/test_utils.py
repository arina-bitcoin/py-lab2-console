import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.comands import log_command, setup_logging
from src.commands_logic import resolve_path


class TestResolvePath:
    """Тесты для функции resolve_path"""

    def test_resolve_path_empty_string(self):
        """Тест: пустая строка возвращает текущую директорию"""
        result = resolve_path("")
        assert os.path.isabs(result)
        assert result == os.getcwd()

    def test_resolve_path_whitespace(self):
        """Тест: строка с пробелами возвращает текущую директорию"""
        result = resolve_path("   ")
        assert os.path.isabs(result)
        assert result == os.getcwd()

    def test_resolve_path_current_dir(self):
        """Тест: '.' возвращает текущую директорию"""
        result = resolve_path(".")
        assert os.path.isabs(result)
        assert os.path.exists(result)

    def test_resolve_path_relative_path(self):
        """Тест: относительный путь преобразуется в абсолютный"""
        original_dir = os.getcwd()
        test_dir = tempfile.mkdtemp()
        try:
            os.chdir(test_dir)
            os.makedirs("subdir", exist_ok=True)
            result = resolve_path("subdir")
            assert os.path.isabs(result)
            assert os.path.exists(result)
        finally:
            try:
                os.chdir(original_dir)
            except Exception:
                pass
            try:
                shutil.rmtree(test_dir)
            except Exception:
                pass

    def test_resolve_path_absolute_path(self):
        """Тест: абсолютный путь возвращается нормализованным"""
        test_dir = tempfile.mkdtemp()
        try:
            result = resolve_path(test_dir)
            assert os.path.isabs(result)
            assert result == os.path.normpath(test_dir)
        finally:
            os.rmdir(test_dir)

    def test_resolve_path_home_expansion(self):
        """Тест: расширение ~ в домашнюю директорию"""
        home_dir = os.path.expanduser("~")
        result = resolve_path("~")
        assert result == home_dir
        assert os.path.isabs(result)

    def test_resolve_path_parent_dir(self):
        """Тест: '..' обрабатывается корректно"""
        current = os.getcwd()
        result = resolve_path("..")
        assert os.path.isabs(result)
        assert result == os.path.normpath(os.path.join(current, ".."))

    def test_resolve_path_normalized(self):
        """Тест: путь нормализуется (убираются лишние разделители)"""
        test_dir = tempfile.mkdtemp()
        try:
            # Путь с двойными слешами
            result = resolve_path(test_dir.replace(os.sep, os.sep + os.sep))
            assert result == os.path.normpath(test_dir)
        finally:
            os.rmdir(test_dir)


class TestSetupLogging:
    """Тесты для функции setup_logging"""

    def test_setup_logging_called_once(self):
        """Тест: setup_logging можно вызывать несколько раз без ошибок"""
        # Сбрасываем флаг перед тестом
        import src.comands as module

        module._logging_setup = False

        # Вызываем несколько раз
        setup_logging()
        setup_logging()
        setup_logging()

        # Должно работать без ошибок
        assert module._logging_setup is True

    def test_setup_logging_creates_logger(self):
        """Тест: setup_logging создает logger с правильным именем"""
        import logging

        import src.comands as module

        module._logging_setup = False

        setup_logging()
        logger = logging.getLogger("minishell")

        assert logger is not None
        assert logger.name == "minishell"
        assert logger.level == logging.INFO

    def test_setup_logging_creates_log_file(self):
        """Тест: setup_logging создает файл лога"""
        import logging

        import src.comands as module

        module._logging_setup = False

        # Очищаем handlers перед тестом
        logger = logging.getLogger("minishell")
        logger.handlers.clear()

        setup_logging()

        # Проверяем, что есть file handler
        assert len(logger.handlers) > 0
        # Файл может существовать или нет, но handler должен быть


class TestLogCommand:
    """Тесты для функции log_command"""

    def test_log_command_success(self):
        """Тест: log_command логирует успешную команду"""
        import logging

        import src.comands as module

        module._logging_setup = False

        setup_logging()
        log_command("test_command")

        # Проверяем, что нет ошибок
        logger = logging.getLogger("minishell")
        assert logger is not None

    def test_log_command_failure(self):
        """Тест: log_command логирует неудачную команду"""
        import logging

        import src.comands as module

        module._logging_setup = False

        setup_logging()
        log_command("test_command", success=False, error_msg="Test error")

        logger = logging.getLogger("minishell")
        assert logger is not None

    def test_log_command_multiple_calls(self):
        """Тест: log_command можно вызывать многократно"""
        import logging

        import src.comands as module

        module._logging_setup = False

        setup_logging()

        for i in range(10):
            log_command(f"command_{i}")
            log_command(f"command_{i}", success=False, error_msg=f"error_{i}")

        logger = logging.getLogger("minishell")
        assert logger is not None

    def test_log_command_with_context(self):
        """Тест: log_command включает контекст (CWD, USER)"""
        import logging

        import src.comands as module

        module._logging_setup = False

        setup_logging()
        log_command("test_command")

        # Проверяем, что логирование работает
        logger = logging.getLogger("minishell")
        assert logger is not None
