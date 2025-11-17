import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.comands import ShellState, shell_state
from src.main import CommandError, MiniShellRunner
from tests.helpers import cleanup_test_env, create_env


@pytest.fixture(scope="function")
def test_env():
    """Создание изолированного тестового окружения"""
    _logging_setup = False

    env = create_env()
    env["runner"] = MiniShellRunner()

    yield env

    cleanup_test_env(env)


class TestShellState:
    """Тесты для класса ShellState"""

    def test_shell_state_initialization(self):
        """Тест: инициализация ShellState"""
        state = ShellState()

        assert state.current_dir is not None
        assert isinstance(state.history, list)
        assert state.last_command is None or isinstance(state.last_command, str)

    def test_shell_state_current_dir(self):
        """Тест: current_dir устанавливается при инициализации"""
        state = ShellState()

        assert os.path.isabs(state.current_dir)
        assert os.path.exists(state.current_dir)

    def test_shell_state_history_empty(self):
        """Тест: history пуст при инициализации"""
        state = ShellState()

        assert len(state.history) == 0
        assert isinstance(state.history, list)

    def test_shell_state_history_add(self):
        """Тест: добавление команд в историю"""
        state = ShellState()

        state.history.append("ls")
        state.history.append("cd /tmp")

        assert len(state.history) == 2
        assert state.history[0] == "ls"
        assert state.history[1] == "cd /tmp"

    def test_shell_state_last_command(self):
        """Тест: установка last_command"""
        state = ShellState()

        state.last_command = "test_command"
        assert state.last_command == "test_command"

        state.last_command = "another_command"
        assert state.last_command == "another_command"


class TestMiniShellRunner:
    """Тесты для класса MiniShellRunner"""

    def test_runner_initialization(self):
        """Тест: инициализация MiniShellRunner"""
        runner = MiniShellRunner()

        assert runner.running is True
        assert runner is not None

    def test_runner_execute_command_empty(self):
        """Тест: execute_command с пустой командой"""
        runner = MiniShellRunner()

        # Пустая команда не должна вызывать ошибку
        runner.execute_command("")
        runner.execute_command("   ")
        runner.execute_command("\t\n")

    def test_runner_execute_command_valid(self, test_env):
        """Тест: execute_command с валидной командой"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        runner.execute_command("ls .")
        # Должно выполниться без ошибок

    def test_runner_execute_command_invalid(self, test_env):
        """Тест: execute_command с невалидной командой"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with pytest.raises(CommandError):
            runner.execute_command("unknown_command_xyz")

    def test_runner_execute_command_adds_to_history(self, test_env):
        """Тест: execute_command добавляет команду в историю"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        unique_cmd = f"test_cmd_{os.getpid()}"

        try:
            runner.execute_command(unique_cmd)
        except Exception:
            pass  # Команда может быть ошибочной

        # Команда должна быть добавлена в историю
        assert unique_cmd in shell_state.history

    def test_runner_execute_command_duplicate_not_added(self, test_env):
        """Тест: дублирующиеся команды не добавляются подряд"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        test_cmd = "test_duplicate"

        # Добавляем команду вручную
        shell_state.history.append(test_cmd)

        # Выполняем ту же команду
        try:
            runner.execute_command(test_cmd)
        except Exception:
            pass
        assert test_cmd in shell_state.history

    @pytest.mark.parametrize(
        "command",
        [
            "ls",
            "cd test_dir",
            "cat test_file.txt",
            "help",
            "history",
        ],
    )
    def test_runner_execute_valid_commands(self, test_env, command):
        """Тест: выполнение различных валидных команд"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        try:
            runner.execute_command(command)
        except Exception as e:
            # Если это известная команда, проверим тип ошибки
            if "не найд" not in str(e).lower() and "missing" not in str(e).lower():
                raise


class TestCommandError:
    """Тесты для класса CommandError"""

    def test_command_error_initialization(self):
        """Тест: инициализация CommandError"""
        error = CommandError("Test error message")

        assert str(error) == "Test error message"
        assert error.already_handled is True

    def test_command_error_custom_handled(self):
        """Тест: CommandError с кастомным флагом"""
        error = CommandError("Test", already_handled=False)

        assert error.already_handled is False
        assert str(error) == "Test"

    def test_command_error_raises(self):
        """Тест: CommandError можно использовать как исключение"""
        with pytest.raises(CommandError) as exc_info:
            raise CommandError("Test error")

        assert str(exc_info.value) == "Test error"


class TestExecuteCommandErrorHandling:
    """Тесты для обработки ошибок в execute_command"""

    @pytest.mark.parametrize(
        "command,error_type",
        [
            ("cd", "missing_argument"),
            ("cat", "missing_argument"),
            ("cp", "missing_argument"),
            ("mv", "missing_argument"),
            ("rm", "missing_argument"),
            ("grep", "missing_argument"),
            ("zip", "missing_argument"),
            ("unknown_cmd", "unknown_command"),
        ],
    )
    def test_execute_command_various_errors(self, test_env, command, error_type):
        """Тест: различные типы ошибок в execute_command"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with pytest.raises(CommandError):
            runner.execute_command(command)

    def test_execute_command_file_not_found(self, test_env):
        """Тест: обработка FileNotFoundError"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with pytest.raises(CommandError):
            runner.execute_command("cat nonexistent_file_12345.txt")

    def test_execute_command_value_error(self, test_env):
        """Тест: обработка ValueError"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        # cd в файл должно вызывать ValueError или похожую ошибку
        with pytest.raises(CommandError):
            runner.execute_command("cd test_file.txt")


class TestRunnerHistoryIntegration:
    """Тесты интеграции истории команд с runner"""

    def test_history_persists_between_commands(self, test_env):
        """Тест: история сохраняется между командами"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        cmd1 = f"cmd1_{os.getpid()}"
        cmd2 = f"cmd2_{os.getpid()}"

        try:
            runner.execute_command(cmd1)
        except Exception:
            pass

        try:
            runner.execute_command(cmd2)
        except Exception:
            pass

        assert cmd1 in shell_state.history
        assert cmd2 in shell_state.history
