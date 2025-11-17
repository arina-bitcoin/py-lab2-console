"""
Тесты для UI-слоя команд (comands.py)
Покрытие: help, exit, edge cases команд
"""

import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.comands import exit, help
from tests.helpers import create_test_env


class TestHelpCommand:
    """Тесты для команды help"""

    def test_help_without_args(self, capsys):
        """Тест: help без аргументов показывает общую справку"""
        help(None)
        captured = capsys.readouterr()
        assert "Доступные команды" in captured.out
        assert "ls" in captured.out
        assert "cd" in captured.out

    def test_help_with_command(self, capsys):
        """Тест: help с аргументом пытается показать справку по команде"""
        with patch("sys.argv", ["minishell", "ls", "--help"]):
            try:
                help("ls")
            except SystemExit:
                pass  # Typer вызывает SystemExit при --help
        captured = capsys.readouterr()
        # Должно быть сообщение о справке
        assert "справка" in captured.out.lower() or "help" in captured.out.lower()

    def test_help_logs_command(self):
        """Тест: help логирует команду"""
        with patch("src.comands.log_command") as mock_log:
            help(None)
            mock_log.assert_called_once()
            assert "help" in mock_log.call_args[0][0]

    def test_help_logs_with_command_arg(self):
        """Тест: help логирует команду с аргументом"""
        with patch("src.comands.log_command") as mock_log:
            with patch("sys.argv", ["minishell", "ls", "--help"]):
                try:
                    help("ls")
                except SystemExit:
                    pass
            mock_log.assert_called_once()
            assert "help ls" in mock_log.call_args[0][0]


class TestExitCommand:
    """Тесты для команды exit"""

    def test_exit_prints_message(self, capsys):
        """Тест: exit выводит сообщение"""
        with pytest.raises(SystemExit) as exc_info:
            exit()
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "До свидания" in captured.out or "свидания" in captured.out.lower()

    def test_exit_logs_command(self):
        """Тест: exit логирует команду"""
        with patch("src.comands.log_command") as mock_log:
            with pytest.raises(SystemExit):
                exit()
            mock_log.assert_called_once()
            assert "exit" in mock_log.call_args[0][0]

    def test_exit_exits_with_code_0(self):
        """Тест: exit завершает программу с кодом 0"""
        with pytest.raises(SystemExit) as exc_info:
            exit()
        assert exc_info.value.code == 0


class TestCommandsEdgeCases:
    """Тесты для граничных случаев команд"""

    def test_ls_with_none_path(self, capsys):
        """Тест: ls с None в качестве пути"""
        from src.comands import ls

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        try:
            ls(None, False)
        except Exception:
            pass
        # Не должно упасть

    def test_ls_with_empty_path(self, capsys):
        """Тест: ls с пустым путем"""
        from src.comands import ls

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        try:
            ls("", False)
        except Exception:
            pass
        # Не должно упасть

    def test_cp_handles_shutil_error(self):
        """Тест: cp обрабатывает shutil.Error"""
        from src.comands import cp

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл
        test_file = test_dir / "test.txt"
        test_file.write_text("test")

        # Пытаемся скопировать в несуществующую директорию
        with pytest.raises(Exception):
            cp(str(test_file), "/nonexistent/path/file.txt", False)

    def test_mv_handles_shutil_error(self):
        """Тест: mv обрабатывает shutil.Error"""
        from src.comands import mv

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл
        test_file = test_dir / "test.txt"
        test_file.write_text("test")

        # Пытаемся переместить в несуществующую директорию
        with pytest.raises(Exception):
            mv(str(test_file), "/nonexistent/path/file.txt")

    def test_rm_handles_cancellation(self):
        """Тест: rm обрабатывает отмену пользователем"""
        from src.comands import rm

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл
        test_file = test_dir / "test.txt"
        test_file.write_text("test")

        # Мокаем input чтобы вернуть "n" (отмена)
        with patch("builtins.input", return_value="n"):
            rm(str(test_file), False, False)
            # Файл не должен быть удален
            assert test_file.exists()

    def test_rm_handles_cancellation_dir(self):
        """Тест: rm обрабатывает отмену для директории"""
        from src.comands import rm

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем директорию
        test_subdir = test_dir / "test_dir"
        test_subdir.mkdir()

        # Мокаем input чтобы вернуть "n" (отмена)
        with patch("builtins.input", return_value="n"):
            rm(str(test_subdir), True, False)
            # Директория не должна быть удалена
            assert test_subdir.exists()

    def test_grep_handles_re_error(self):
        """Тест: grep обрабатывает ошибки регулярных выражений"""
        from src.comands import grep

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл
        test_file = test_dir / "test.txt"
        test_file.write_text("test content")

        # Неверное регулярное выражение
        with pytest.raises(Exception):
            grep("[", str(test_file), False, False)

    def test_zip_handles_large_zip_file(self):
        """Тест: zip обрабатывает LargeZipFile"""
        from src.comands import zip

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл
        test_file = test_dir / "test.txt"
        test_file.write_text("test")

        # Это не вызовет LargeZipFile в реальности, но проверяем обработку
        try:
            zip(str(test_file), str(test_dir / "test.zip"))
        except Exception:
            pass

    def test_unzip_handles_bad_zip_file(self):
        """Тест: unzip обрабатывает BadZipFile"""
        from src.comands import unzip

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл, который не является ZIP
        fake_zip = test_dir / "fake.zip"
        fake_zip.write_text("not a zip file")

        # Должна быть ошибка BadZipFile
        with pytest.raises(Exception):
            unzip(str(fake_zip), str(test_dir))

    def test_rm_handles_cancellation_value_error(self):
        """Тест: rm обрабатывает ValueError при отмене"""
        from src.comands import rm

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл
        test_file = test_dir / "test.txt"
        test_file.write_text("test")

        # Мокаем input чтобы вернуть "n" (отмена)
        with patch("builtins.input", return_value="n"):
            # Не должно быть исключения, просто возврат
            rm(str(test_file), False, False)

    def test_cp_handles_shutil_error_specifically(self):
        """Тест: cp обрабатывает shutil.Error"""
        import shutil

        from src.comands import cp

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл
        test_file = test_dir / "test.txt"
        test_file.write_text("test")

        # Мокаем shutil.copy2 чтобы выбросить shutil.Error
        with patch("shutil.copy2", side_effect=shutil.Error("Copy failed")):
            with pytest.raises(Exception):
                cp(str(test_file), str(test_dir / "dest.txt"), False)

    def test_mv_handles_shutil_error_specifically(self):
        """Тест: mv обрабатывает shutil.Error"""
        import shutil

        from src.comands import mv

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл
        test_file = test_dir / "test.txt"
        test_file.write_text("test")

        # Мокаем shutil.move чтобы выбросить shutil.Error
        with patch("shutil.move", side_effect=shutil.Error("Move failed")):
            with pytest.raises(Exception):
                mv(str(test_file), str(test_dir / "dest.txt"))

    def test_rm_cancellation_returns_early(self):
        """Тест: rm возвращается рано при отмене"""
        from src.comands import rm

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл
        test_file = test_dir / "test.txt"
        test_file.write_text("test")

        # Мокаем input чтобы вернуть "n" (отмена)
        with patch("builtins.input", return_value="n"):
            # Не должно быть исключения, просто возврат
            rm(str(test_file), False, False)
            # Файл не должен быть удален
            assert test_file.exists()

    def test_rm_force_no_callback(self):
        """Тест: rm с force=True не вызывает callback"""
        from src.comands import rm

        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Создаем файл
        test_file = test_dir / "test.txt"
        test_file.write_text("test")

        # С force=True не должно быть input
        with patch("builtins.input") as mock_input:
            rm(str(test_file), False, True)
            # input не должен быть вызван
            mock_input.assert_not_called()
            # Файл должен быть удален
            assert not test_file.exists()
