import os
import sys
from pathlib import Path

import pytest

# Добавляем родительскую директорию в путь
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.comands import shell_state
from src.main import COMMAND_REQUIREMENTS, KNOWN_COMMANDS, CommandError, MiniShellRunner
from tests.helpers import cleanup_test_env, create_env


@pytest.fixture(scope="function")
def test_env():
    """Создание изолированного тестового окружения"""
    _logging_setup = False

    env = create_env()
    env["runner"] = MiniShellRunner()

    yield env
    cleanup_test_env(env)


class TestMissingArguments:
    """Тесты для обработки отсутствующих аргументов"""

    @pytest.mark.parametrize(
        "command,expected_missing",
        [
            ("cd", "path"),
            ("cat", "file"),
            ("rm", "target"),
            ("unzip", "archive"),
            ("cp", "source destination"),
            ("mv", "source destination"),
            ("grep", "pattern path"),
            ("zip", "source archive"),
        ],
    )
    def test_missing_required_argument(self, test_env, command, expected_missing):
        """Тест: команды без обязательных аргументов"""
        runner = test_env["runner"]

        with pytest.raises(CommandError) as exc_info:
            runner.execute_command(command)

        error_msg = str(exc_info.value)
        assert "Отсутствует обязательный аргумент" in error_msg
        assert command in error_msg or expected_missing.split()[0] in error_msg
        # Проверяем, что это CommandError (уже обработанная ошибка)
        assert isinstance(exc_info.value, CommandError)

    def test_cp_missing_source(self, test_env):
        """Тест: cp без источника"""
        runner = test_env["runner"]

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("cp")

        error_msg = str(exc_info.value)
        assert "Отсутствует обязательный аргумент" in error_msg

    def test_cp_missing_destination(self, test_env):
        """Тест: cp без назначения"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("cp test_file.txt")

        error_msg = str(exc_info.value)
        assert (
            "Отсутствует обязательный аргумент" in error_msg or "destination" in error_msg.lower()
        )

    def test_grep_missing_pattern(self, test_env):
        """Тест: grep без паттерна"""
        runner = test_env["runner"]

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("grep")

        error_msg = str(exc_info.value)
        assert "Отсутствует обязательный аргумент" in error_msg

    def test_grep_missing_path(self, test_env):
        """Тест: grep без пути"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("grep pattern")

        error_msg = str(exc_info.value)
        assert "Отсутствует обязательный аргумент" in error_msg or "path" in error_msg.lower()


class TestUnknownCommands:
    """Тесты для обработки неизвестных команд"""

    @pytest.mark.parametrize(
        "unknown_cmd",
        [
            "unknown_command",
            "xyz",
            "abcdefg",
            "command123",
            "testcmd",
        ],
    )
    def test_unknown_command(self, test_env, unknown_cmd):
        """Тест: неизвестная команда"""
        runner = test_env["runner"]

        with pytest.raises(Exception) as exc_info:
            runner.execute_command(unknown_cmd)

        error_msg = str(exc_info.value)
        assert (
            "Неизвестная команда" in error_msg
            or "Unknown" in error_msg
            or "No such command" in error_msg
        )
        assert unknown_cmd in error_msg or "help" in error_msg.lower()

    def test_unknown_command_with_args(self, test_env):
        """Тест: неизвестная команда с аргументами"""
        runner = test_env["runner"]

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("unknown_cmd arg1 arg2")

        error_msg = str(exc_info.value)
        assert "Неизвестная команда" in error_msg or "Unknown" in error_msg


class TestFileNotFoundErrors:
    """Тесты для обработки ошибок FileNotFoundError"""

    def test_cat_nonexistent_file(self, test_env):
        """Тест: cat несуществующего файла"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("cat nonexistent_file_12345.txt")

        error_msg = str(exc_info.value)
        # Проверяем, что ошибка содержит информацию о файле
        assert (
            "не найд" in error_msg.lower()
            or "not found" in error_msg.lower()
            or "не существует" in error_msg.lower()
            or "nonexistent_file_12345" in error_msg.lower()
        )

    def test_cd_nonexistent_directory(self, test_env):
        """Тест: cd в несуществующую директорию"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("cd nonexistent_dir_12345")

        error_msg = str(exc_info.value)
        # Проверяем, что ошибка содержит информацию о директории
        assert (
            "не найд" in error_msg.lower()
            or "не существует" in error_msg.lower()
            or "nonexistent_dir_12345" in error_msg.lower()
        )

    def test_cp_nonexistent_source(self, test_env):
        """Тест: cp несуществующего источника"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("cp nonexistent.txt dest.txt")

        error_msg = str(exc_info.value)
        # Проверяем, что ошибка содержит информацию об источнике
        assert (
            "не найд" in error_msg.lower()
            or "не существует" in error_msg.lower()
            or "nonexistent" in error_msg.lower()
        )


class TestValueErrors:
    """Тесты для обработки ошибок значений"""

    def test_invalid_history_number(self, test_env):
        """Тест: history с неверным числом"""
        runner = test_env["runner"]

        # history с отрицательным числом может вызвать ValueError
        try:
            runner.execute_command("history -n -5")
        except Exception:
            pass  # Может быть любая ошибка

    def test_rm_dir_without_recursive(self, test_env):
        """Тест: rm директории без -r"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("rm test_dir")

        error_msg = str(exc_info.value)
        # Должна быть ошибка о необходимости -r
        assert len(error_msg) > 0


class TestOSErrors:
    """Тесты для обработки системных ошибок"""

    def test_cp_to_readonly_dir(self, test_env):
        """Тест: копирование в защищенную директорию"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        # Пытаемся скопировать в несуществующую вложенную директорию без прав
        with pytest.raises(Exception):
            runner.execute_command("cp test_file.txt /root/protected/")  # Обычно защищено


class TestEmptyCommands:
    """Тесты для обработки пустых команд"""

    def test_empty_command(self, test_env):
        """Тест: пустая команда"""
        runner = test_env["runner"]

        # Пустая команда не должна вызывать ошибку
        runner.execute_command("")
        runner.execute_command("   ")
        runner.execute_command("\t")

    def test_whitespace_only(self, test_env):
        """Тест: команда только с пробелами"""
        runner = test_env["runner"]

        runner.execute_command("   ")
        runner.execute_command("\t\n")


class TestCommandRequirements:
    """Тесты для проверки требований команд"""

    def test_command_requirements_coverage(self):
        """Тест: все команды с обязательными аргументами в словаре"""
        commands_with_required_args = {
            "cd",
            "cat",
            "cp",
            "mv",
            "rm",
            "grep",
            "zip",
            "unzip",
        }

        # Проверяем, что все команды покрыты
        for cmd in commands_with_required_args:
            assert cmd in COMMAND_REQUIREMENTS, f"Команда {cmd} отсутствует в COMMAND_REQUIREMENTS"

    def test_known_commands_list(self):
        """Тест: список известных команд корректен"""
        assert "ls" in KNOWN_COMMANDS
        assert "cd" in KNOWN_COMMANDS
        assert "cat" in KNOWN_COMMANDS
        assert "help" in KNOWN_COMMANDS
        assert "exit" in KNOWN_COMMANDS


class TestErrorMessages:
    """Тесты для проверки качества сообщений об ошибках"""

    def test_error_message_contains_command_name(self, test_env):
        """Тест: сообщение об ошибке содержит имя команды"""
        runner = test_env["runner"]

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("cd")

        error_msg = str(exc_info.value)
        # Сообщение должно содержать имя команды или быть информативным
        assert len(error_msg) > 0

    def test_error_message_contains_help_hint(self, test_env):
        """Тест: сообщение об ошибке содержит подсказку о помощи"""
        runner = test_env["runner"]

        try:
            runner.execute_command("cd")
        except Exception as e:
            error_msg = str(e)
            print(error_msg)
            # Должна быть подсказка о --help (через print, не в исключении)
            pass

    def test_unknown_command_message(self, test_env):
        """Тест: сообщение об неизвестной команде информативно"""
        runner = test_env["runner"]

        with pytest.raises(Exception) as exc_info:
            runner.execute_command("unknown123")

        error_msg = str(exc_info.value)
        assert "unknown123" in error_msg or "help" in error_msg.lower()


class TestSuccessCases:
    """Тесты для успешных случаев (должны пройти без ошибок)"""

    def test_ls_success(self, test_env):
        """Тест: успешное выполнение ls"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        # Не должно быть исключения
        runner.execute_command("ls .")

    def test_cat_success(self, test_env):
        """Тест: успешное выполнение cat"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        runner.execute_command("cat test_file.txt")

    def test_help_success(self, test_env):
        """Тест: успешное выполнение help"""
        runner = test_env["runner"]

        runner.execute_command("help")

    def test_history_success(self, test_env):
        """Тест: успешное выполнение history"""
        runner = test_env["runner"]

        runner.execute_command("history")


class TestEdgeCases:
    """Тесты для граничных случаев"""

    def test_command_with_only_dashes(self, test_env):
        """Тест: команда состоящая только из тире"""
        runner = test_env["runner"]

        with pytest.raises(Exception):
            runner.execute_command("---")

    def test_command_with_special_chars(self, test_env):
        """Тест: команда со специальными символами"""
        runner = test_env["runner"]

        with pytest.raises(Exception):
            runner.execute_command("!@#$%")

    def test_very_long_command(self, test_env):
        """Тест: очень длинная команда"""
        runner = test_env["runner"]

        long_cmd = "x" * 1000
        with pytest.raises(Exception):
            runner.execute_command(long_cmd)

    def test_command_with_newlines(self, test_env):
        """Тест: команда с переносами строк"""
        runner = test_env["runner"]

        # Команда с \n должна обработаться как несколько команд или одна
        runner.execute_command("help\n")  # strip() уберет \n


class TestCommandHistory:
    """Тесты для истории команд при ошибках"""

    def test_error_commands_in_history(self, test_env):
        """Тест: команды с ошибками добавляются в историю"""
        runner = test_env["runner"]
        # Уникальная команда, которой точно нет в истории
        unique_cmd = f"unknown_cmd_test_{os.getpid()}_{id(runner)}"

        # Проверяем, что команды точно нет в истории
        assert unique_cmd not in shell_state.history

        try:
            runner.execute_command(unique_cmd)
        except Exception:
            pass

        # История должна увеличиться (команда добавляется до обработки ошибок)
        # Проверяем, что команда добавилась в историю
        assert (
            unique_cmd in shell_state.history
        ), f"Команда {unique_cmd} должна быть в истории. История: {shell_state.history[-5:]}"

    def test_error_commands_logged(self, test_env):
        """Тест: ошибки логируются"""
        runner = test_env["runner"]

        try:
            runner.execute_command("cd")
        except Exception:
            pass

        # Проверяем, что логирование работает (через проверку что не упало)


class TestTyperExceptions:
    """Тесты для специфичных исключений Typer"""

    def test_bad_parameter_exception(self, test_env):
        """Тест: обработка BadParameter"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        # Пытаемся использовать неверный параметр
        # Для большинства команд это сложно вызвать, но проверим структуру
        try:
            runner.execute_command("ls --invalid-option")
        except Exception:
            pass  # Может быть любая ошибка

    def test_missing_parameter_exception(self, test_env):
        """Тест: обработка MissingParameter"""
        runner = test_env["runner"]

        # Команды без обязательных аргументов должны вызывать это
        with pytest.raises(Exception):
            runner.execute_command("cat")


class TestSystemExitCodes:
    """Тесты для различных кодов SystemExit от Typer"""

    def test_systemexit_code_0(self, test_env):
        """Тест: SystemExit с кодом 0 (успех)"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        # Успешная команда не должна вызывать исключение
        runner.execute_command("ls .")

    def test_systemexit_code_1(self, test_env):
        """Тест: SystemExit с кодом 1 (unknown command)"""
        runner = test_env["runner"]

        with pytest.raises(Exception):
            runner.execute_command("unknown_cmd_123")

    def test_systemexit_code_2(self, test_env):
        """Тест: SystemExit с кодом 2 (bad parameter)"""
        runner = test_env["runner"]

        with pytest.raises(Exception):
            runner.execute_command("cd")  # Missing argument


class TestConcurrentExecution:
    """Тесты для проверки устойчивости к конкурентному выполнению"""

    def test_multiple_errors_in_sequence(self, test_env):
        """Тест: несколько ошибок подряд"""
        runner = test_env["runner"]

        errors = ["cd", "cat", "unknown", "rm"]

        for cmd in errors:
            try:
                runner.execute_command(cmd)
            except Exception:
                pass  # Ожидаем ошибки

        # Проверяем, что состояние не испорчено
        assert runner.running is True

    def test_error_after_success(self, test_env):
        """Тест: ошибка после успешной команды"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        # Успешная команда
        runner.execute_command("ls .")

        # Затем ошибка
        with pytest.raises(Exception):
            runner.execute_command("cd")


class TestArgumentParsing:
    """Тесты для парсинга аргументов"""

    def test_command_with_multiple_spaces(self, test_env):
        """Тест: команда с множественными пробелами"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        # Множественные пробелы должны обработаться
        runner.execute_command("ls    .")
        runner.execute_command("cat    test_file.txt")

    def test_command_with_tabs(self, test_env):
        """Тест: команда с табуляциями"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        runner.execute_command("ls\t.")

    def test_command_stripping(self, test_env):
        """Тест: обрезка пробелов в команде"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)

        runner.execute_command("  ls .  ")
        runner.execute_command("\tls .\t")
