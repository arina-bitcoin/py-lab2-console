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
            "-v",
            "--tb=short",
            "--color=yes",
        ]
    )
