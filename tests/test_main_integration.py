"""
Интеграционные тесты для main.py
Покрытие: main(), run_interactive(), edge cases
"""

import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.comands import setup_logging
from src.main import CommandError, MiniShellRunner, main, shell_state
from tests.helpers import create_test_env


class TestMainFunction:
    """Тесты для функции main()"""

    def test_main_with_command_line_args(self, monkeypatch):
        """Тест: main() с аргументами командной строки"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        # Мокаем sys.argv
        with patch("sys.argv", ["minishell", "ls", "."]):
            with patch("src.main.load_history", return_value=[]):
                with patch("src.main.setup_logging", return_value=None):
                    try:
                        main()
                    except SystemExit:
                        pass  # Ожидаем SystemExit от Typer

    def test_main_interactive_mode(self, monkeypatch):
        """Тест: main() в интерактивном режиме"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        with patch("sys.argv", ["minishell"]):
            with patch("src.main.load_history", return_value=[]):
                with patch("src.main.setup_logging", return_value=None):
                    with patch("src.main.MiniShellRunner.run_interactive") as mock_run:
                        main()
                        mock_run.assert_called_once()

    def test_main_saves_history_on_exit(self, monkeypatch):
        """Тест: main() сохраняет историю при выходе"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        with patch("sys.argv", ["minishell"]):
            with patch("src.main.load_history", return_value=[]):
                with patch("src.main.setup_logging", return_value=None):
                    with patch("src.main.save_history") as mock_save:
                        with patch("src.main.MiniShellRunner.run_interactive"):
                            main()
                            # История должна сохраниться в finally блоке
                            assert mock_save.called


class TestRunInteractive:
    """Тесты для метода run_interactive()"""

    def test_run_interactive_exit_command(self, monkeypatch):
        """Тест: run_interactive() обрабатывает команду exit"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())

        # Мокаем input чтобы вернуть "exit"
        with patch("builtins.input", return_value="exit"):
            with patch("src.main.save_history") as mock_save:
                runner.run_interactive()
                # История должна сохраниться
                assert mock_save.called
                # Runner должен остановиться
                assert runner.running is False

    def test_run_interactive_keyboard_interrupt(self, monkeypatch):
        """Тест: run_interactive() обрабатывает KeyboardInterrupt"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())

        # Мокаем input чтобы выбросить KeyboardInterrupt
        with patch("builtins.input", side_effect=KeyboardInterrupt()):
            with patch("src.main.save_history") as mock_save:
                with patch("builtins.print"):  # Подавляем вывод
                    runner.run_interactive()
                    # История должна сохраниться
                    assert mock_save.called
                    # Runner должен продолжить работу
                    assert runner.running is True

    def test_run_interactive_eof_error(self, monkeypatch):
        """Тест: run_interactive() обрабатывает EOFError"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())

        # Мокаем input чтобы выбросить EOFError
        with patch("builtins.input", side_effect=EOFError()):
            with patch("src.main.save_history") as mock_save:
                with patch("builtins.print"):  # Подавляем вывод
                    runner.run_interactive()
                    # История должна сохраниться
                    assert mock_save.called

    def test_run_interactive_command_error(self, monkeypatch):
        """Тест: run_interactive() обрабатывает CommandError"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())

        # Мокаем execute_command чтобы выбросить CommandError
        with patch.object(runner, "execute_command", side_effect=CommandError("Test error")):
            with patch("builtins.input", side_effect=["test_cmd", "exit"]):
                with patch("src.main.save_history") as mock_save:
                    runner.run_interactive()
                    # История должна сохраниться
                    assert mock_save.called

    def test_run_interactive_unexpected_error(self, monkeypatch):
        """Тест: run_interactive() обрабатывает неожиданные ошибки"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())

        # Мокаем execute_command чтобы выбросить неожиданную ошибку
        with patch.object(runner, "execute_command", side_effect=ValueError("Unexpected")):
            with patch("builtins.input", side_effect=["test_cmd", "exit"]):
                with patch("src.main.save_history") as mock_save:
                    with patch("builtins.print"):  # Подавляем вывод
                        runner.run_interactive()
                        # История должна сохраниться
                        assert mock_save.called


class TestMiniShellRunnerEdgeCases:
    """Тесты для граничных случаев MiniShellRunner"""

    def test_runner_init_with_history(self):
        """Тест: инициализация runner'а с историей"""
        history = ["ls", "cd /tmp"]
        runner = MiniShellRunner(history, setup_logging())
        assert runner.running is True
        assert len(shell_state.history) >= 2

    def test_runner_init_with_empty_history(self):
        """Тест: инициализация runner'а с пустой историей"""
        runner = MiniShellRunner([], setup_logging())
        assert runner.running is True

    def test_execute_command_empty_string(self):
        """Тест: execute_command с пустой строкой"""
        runner = MiniShellRunner([], setup_logging())
        # Не должно быть ошибки
        runner.execute_command("")
        runner.execute_command("   ")

    def test_execute_command_only_whitespace(self):
        """Тест: execute_command только с пробелами"""
        runner = MiniShellRunner([], setup_logging())
        runner.execute_command("   ")
        runner.execute_command("\t\n")

    def test_execute_command_systemexit_code_0(self):
        """Тест: execute_command обрабатывает SystemExit с кодом 0"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())
        # Успешная команда не должна вызывать исключение
        runner.execute_command("ls .")

    def test_execute_command_unknown_command(self):
        """Тест: execute_command обрабатывает неизвестную команду"""
        runner = MiniShellRunner([], setup_logging())
        # Неизвестная команда должна вызвать CommandError
        with pytest.raises(CommandError):
            runner.execute_command("unknown_cmd_12345")

    def test_execute_command_systemexit_code_2(self):
        """Тест: execute_command обрабатывает SystemExit с кодом 2"""
        runner = MiniShellRunner([], setup_logging())
        # Команда без аргументов должна вызвать CommandError
        with pytest.raises(CommandError):
            runner.execute_command("cd")

    def test_execute_command_restores_argv(self):
        """Тест: execute_command восстанавливает sys.argv"""
        original_argv = sys.argv.copy()
        runner = MiniShellRunner([], setup_logging())

        try:
            runner.execute_command("ls .")
        except Exception:
            pass

        # sys.argv должен быть восстановлен
        assert sys.argv == original_argv

    def test_execute_command_restores_stderr(self):
        """Тест: execute_command восстанавливает sys.stderr"""
        original_stderr = sys.stderr
        runner = MiniShellRunner([], setup_logging())

        try:
            runner.execute_command("ls .")
        except Exception:
            pass

        # sys.stderr должен быть восстановлен
        assert sys.stderr == original_stderr

    def test_execute_command_saves_history_in_finally(self):
        """Тест: execute_command сохраняет историю в finally блоке"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.save_history") as mock_save:
            runner.execute_command("ls .")
            # История должна сохраниться
            assert mock_save.called

    def test_execute_command_saves_history_on_error(self):
        """Тест: execute_command сохраняет историю даже при ошибке"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.save_history") as mock_save:
            try:
                runner.execute_command("unknown_cmd")
            except CommandError:
                pass
            # История должна сохраниться даже при ошибке
            assert mock_save.called

    def test_execute_command_systemexit_code_2_validation(self):
        """Тест: execute_command вызывает validate_args при SystemExit code 2"""
        runner = MiniShellRunner([], setup_logging())

        with patch.object(runner, "validate_args") as mock_validate:
            with patch("src.main.app", side_effect=SystemExit(2)):
                try:
                    runner.execute_command("cd")
                except CommandError:
                    pass
                # validate_args должен быть вызван
                mock_validate.assert_called_once()

    def test_execute_command_systemexit_code_1(self):
        """Тест: execute_command обрабатывает SystemExit code 1"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=SystemExit(1)):
            with pytest.raises(CommandError):
                runner.execute_command("ls")

    def test_execute_command_systemexit_unknown_code(self):
        """Тест: execute_command обрабатывает SystemExit с неизвестным кодом"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=SystemExit(99)):
            with pytest.raises(CommandError) as exc_info:
                runner.execute_command("ls")
            assert "код: 99" in str(exc_info.value)

    def test_execute_command_typer_bad_parameter(self):
        """Тест: execute_command обрабатывает typer.BadParameter"""
        import typer

        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=typer.BadParameter("Invalid")):
            with pytest.raises(CommandError) as exc_info:
                runner.execute_command("ls")
            assert "Неверный параметр" in str(exc_info.value)

    def test_execute_command_file_not_found(self):
        """Тест: execute_command обрабатывает FileNotFoundError"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=FileNotFoundError("File not found")):
            with pytest.raises(CommandError) as exc_info:
                runner.execute_command("cat nonexistent.txt")
            assert "не найдены" in str(exc_info.value).lower()

    def test_execute_command_permission_error(self):
        """Тест: execute_command обрабатывает PermissionError"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=PermissionError("Permission denied")):
            with pytest.raises(CommandError) as exc_info:
                runner.execute_command("ls /root")
            assert (
                "запрещен" in str(exc_info.value).lower() or "доступ" in str(exc_info.value).lower()
            )

    def test_execute_command_os_error(self):
        """Тест: execute_command обрабатывает OSError"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=OSError("OS error")):
            with pytest.raises(CommandError) as exc_info:
                runner.execute_command("ls")
            assert "Системная ошибка" in str(exc_info.value)

    def test_execute_command_value_error(self):
        """Тест: execute_command обрабатывает ValueError"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=ValueError("Invalid value")):
            with pytest.raises(CommandError) as exc_info:
                runner.execute_command("rm dir")
            assert "Неверное значение" in str(exc_info.value)

    def test_execute_command_keyboard_interrupt_propagates(self):
        """Тест: execute_command пробрасывает KeyboardInterrupt"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=KeyboardInterrupt()):
            with pytest.raises(KeyboardInterrupt):
                runner.execute_command("ls")

    def test_execute_command_general_exception(self):
        """Тест: execute_command обрабатывает общие исключения"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=RuntimeError("Unexpected error")):
            with pytest.raises(CommandError) as exc_info:
                runner.execute_command("ls")
            assert "Unexpected error" in str(exc_info.value)

    def test_execute_command_with_cmd_none(self):
        """Тест: execute_command с cmd=None (пустая команда после парсинга)"""
        runner = MiniShellRunner([], setup_logging())
        # Пустая команда не должна вызывать ошибку
        runner.execute_command("   ")

    def test_validate_args_with_sufficient_args(self):
        """Тест: validate_args не выбрасывает ошибку при достаточном количестве аргументов"""
        runner = MiniShellRunner([], setup_logging())
        # Не должно быть ошибки
        runner.validate_args("cd", ["/tmp"], "cd /tmp")

    def test_validate_args_with_insufficient_args(self):
        """Тест: validate_args выбрасывает CommandError при недостаточном количестве аргументов"""
        runner = MiniShellRunner([], setup_logging())
        with pytest.raises(CommandError):
            runner.validate_args("cd", [], "cd")

    def test_validate_args_cp_missing_destination(self):
        """Тест: validate_args для cp с отсутствующим destination"""
        runner = MiniShellRunner([], setup_logging())
        with pytest.raises(CommandError):
            runner.validate_args("cp", ["source"], "cp source")

    def test_validate_args_grep_missing_path(self):
        """Тест: validate_args для grep с отсутствующим path"""
        runner = MiniShellRunner([], setup_logging())
        with pytest.raises(CommandError):
            runner.validate_args("grep", ["pattern"], "grep pattern")

    def test_validate_args_error_message_format(self):
        """Тест: validate_args формирует правильное сообщение об ошибке"""
        runner = MiniShellRunner([], setup_logging())
        with pytest.raises(CommandError) as exc_info:
            runner.validate_args("cp", ["source"], "cp source")
        error_msg = str(exc_info.value)
        assert "cp" in error_msg or "destination" in error_msg.lower()

    def test_run_interactive_exit_case_insensitive(self):
        """Тест: run_interactive() обрабатывает EXIT в любом регистре"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())

        with patch("builtins.input", return_value="EXIT"):
            with patch("src.main.save_history") as mock_save:
                runner.run_interactive()
                assert mock_save.called
                assert runner.running is False

    def test_run_interactive_exit_with_whitespace(self):
        """Тест: run_interactive() обрабатывает exit с пробелами"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())

        with patch("builtins.input", return_value="  exit  "):
            with patch("src.main.save_history") as mock_save:
                runner.run_interactive()
                assert mock_save.called
                assert runner.running is False

    def test_run_interactive_unexpected_error_with_message(self):
        """Тест: run_interactive() обрабатывает неожиданные ошибки с сообщением"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())

        # Ошибка без "Ошибка:" в сообщении
        with patch.object(runner, "execute_command", side_effect=RuntimeError("Unexpected")):
            with patch("builtins.input", side_effect=["test_cmd", "exit"]):
                with patch("src.main.save_history") as mock_save:
                    with patch("builtins.print") as mock_print:
                        runner.run_interactive()
                        # Должно вывести "Неожиданная ошибка"
                        assert any(
                            "Неожиданная ошибка" in str(call) for call in mock_print.call_args_list
                        )
                        assert mock_save.called

    def test_run_interactive_unexpected_error_without_message(self):
        """Тест: run_interactive() не выводит сообщение если уже есть 'Ошибка:'"""
        test_dir = create_test_env()["test_dir"]
        os.chdir(test_dir)

        runner = MiniShellRunner([], setup_logging())

        # Ошибка с "Ошибка:" в сообщении
        with patch.object(runner, "execute_command", side_effect=RuntimeError("Ошибка: Test")):
            with patch("builtins.input", side_effect=["test_cmd", "exit"]):
                with patch("src.main.save_history") as mock_save:
                    with patch("builtins.print"):
                        runner.run_interactive()
                        # Не должно вывести дополнительное "Неожиданная ошибка"
                        assert mock_save.called

    def test_execute_command_general_exception_with_cmd(self):
        """Тест: execute_command обрабатывает общие исключения с cmd"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=RuntimeError("Unexpected error")):
            with patch("src.main.KNOWN_COMMANDS", {"ls"}):  # Мокаем чтобы команда была известна
                with pytest.raises(CommandError) as exc_info:
                    runner.execute_command("ls")
                error_msg = str(exc_info.value)
                assert "Unexpected error" in error_msg

    def test_execute_command_general_exception_without_cmd(self):
        """Тест: execute_command обрабатывает общие исключения без cmd"""
        runner = MiniShellRunner([], setup_logging())

        with patch("src.main.app", side_effect=RuntimeError("Unexpected error")):
            # Пустая команда после парсинга
            with patch("builtins.print"):  # Подавляем вывод
                # Не должно упасть
                runner.execute_command("   ")
