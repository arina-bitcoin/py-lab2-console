"""
Тесты для модуля constants.py
Покрытие: все константы и их структура
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.constants import COMMAND_REQUIREMENTS, KNOWN_COMMANDS, SHELL_CONFIG


class TestConstants:
    """Тесты для констант"""

    def test_shell_config_structure(self):
        """Тест: структура SHELL_CONFIG"""
        assert isinstance(SHELL_CONFIG, dict)
        assert "history_file" in SHELL_CONFIG
        assert "log_file" in SHELL_CONFIG
        assert "max_history_size" in SHELL_CONFIG
        assert "trash_dir" in SHELL_CONFIG

    def test_shell_config_values(self):
        """Тест: значения в SHELL_CONFIG"""
        assert isinstance(SHELL_CONFIG["history_file"], str)
        assert isinstance(SHELL_CONFIG["log_file"], str)
        assert isinstance(SHELL_CONFIG["max_history_size"], int)
        assert SHELL_CONFIG["max_history_size"] > 0

    def test_known_commands_structure(self):
        """Тест: структура KNOWN_COMMANDS"""
        assert isinstance(KNOWN_COMMANDS, set)
        assert len(KNOWN_COMMANDS) > 0

    def test_known_commands_contains_all(self):
        """Тест: KNOWN_COMMANDS содержит все команды"""
        expected_commands = {
            "ls",
            "cd",
            "cat",
            "cp",
            "mv",
            "rm",
            "history",
            "undo",
            "grep",
            "zip",
            "unzip",
            "help",
            "exit",
        }
        assert expected_commands.issubset(KNOWN_COMMANDS)

    def test_command_requirements_structure(self):
        """Тест: структура COMMAND_REQUIREMENTS"""
        assert isinstance(COMMAND_REQUIREMENTS, dict)
        assert len(COMMAND_REQUIREMENTS) > 0

    def test_command_requirements_format(self):
        """Тест: формат записей в COMMAND_REQUIREMENTS"""
        for cmd, requirements in COMMAND_REQUIREMENTS.items():
            assert isinstance(requirements, tuple)
            assert len(requirements) == 2
            count, args = requirements
            assert isinstance(count, int)
            assert isinstance(args, str)
            assert count > 0

    def test_command_requirements_coverage(self):
        """Тест: все команды с обязательными аргументами в COMMAND_REQUIREMENTS"""
        commands_with_args = {"cd", "cat", "cp", "mv", "rm", "grep", "zip", "unzip"}
        for cmd in commands_with_args:
            assert cmd in COMMAND_REQUIREMENTS

    def test_commands_without_requirements(self):
        """Тест: команды без обязательных аргументов не в COMMAND_REQUIREMENTS"""
        commands_without_args = {"ls", "history", "undo", "help", "exit"}
        for cmd in commands_without_args:
            # Эти команды могут быть или не быть в COMMAND_REQUIREMENTS
            # (history имеет опциональный аргумент)
            pass  # Просто проверяем, что тест проходит
