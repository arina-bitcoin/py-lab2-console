import sys
from pathlib import Path

import pytest

# Добавляем родительскую директорию в путь
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    test_dir = Path(__file__).parent

    # Запускаем все тесты с отчетом о покрытии
    pytest.main(
        [
            str(test_dir / "test_utils.py"),
            str(test_dir / "test_command_functions.py"),
            str(test_dir / "test_state_and_runner.py"),
            str(test_dir / "test_error_handling.py"),  # Тесты обработки ошибок
            str(test_dir / "test_config.py"),  # Тесты config.py
            str(test_dir / "test_main_integration.py"),  # Интеграционные тесты main.py
            str(test_dir / "test_commands_ui.py"),  # Тесты UI-слоя
            str(test_dir / "test_commands_logic_edge.py"),  # Граничные случаи бизнес-логики
            str(test_dir / "test_constants.py"),  # Тесты constants.py
            "-v",
            "--tb=short",
            "--color=yes",
        ]
    )
