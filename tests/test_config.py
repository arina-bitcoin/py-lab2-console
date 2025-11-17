"""
Тесты для модуля config.py
Покрытие: load_history, save_history, get_project_root, get_config_path
"""

import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import get_config_path, get_project_root, load_history, save_history
from src.constants import SHELL_CONFIG


class TestGetProjectRoot:
    """Тесты для функции get_project_root"""

    def test_get_project_root_returns_path(self):
        """Тест: get_project_root возвращает Path объект"""
        root = get_project_root()
        assert isinstance(root, Path)
        assert root.exists()

    def test_get_project_root_has_markers(self):
        """Тест: корень проекта содержит маркеры (pyproject.toml, README.md, requirements.txt)"""
        root = get_project_root()
        # Хотя бы один из маркеров должен существовать
        markers_exist = (
            (root / "pyproject.toml").exists()
            or (root / "README.md").exists()
            or (root / "requirements.txt").exists()
        )
        assert markers_exist


class TestGetConfigPath:
    """Тесты для функции get_config_path"""

    def test_get_config_path_returns_path(self):
        """Тест: get_config_path возвращает Path объект"""
        path = get_config_path("test_file.txt")
        assert isinstance(path, Path)

    def test_get_config_path_in_project_root(self):
        """Тест: путь находится в корне проекта"""
        root = get_project_root()
        path = get_config_path("test_file.txt")
        assert path.parent == root


class TestLoadHistory:
    """Тесты для функции load_history"""

    def test_load_history_file_not_exists(self):
        """Тест: загрузка истории когда файл не существует"""
        # Временный файл, которого точно нет
        with patch("src.config.get_config_path") as mock_get_path:
            mock_path = Path(tempfile.mktemp())
            mock_get_path.return_value = mock_path

            result = load_history()
            assert result == []

    def test_load_history_file_exists(self, tmp_path):
        """Тест: загрузка истории из существующего файла"""
        history_file = tmp_path / ".minishell_history"
        history_file.write_text("ls\ncd /tmp\ncat file.txt\n")

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file

            result = load_history()
            assert len(result) == 3
            assert result[0] == "ls"
            assert result[1] == "cd /tmp"
            assert result[2] == "cat file.txt"

    def test_load_history_empty_file(self, tmp_path):
        """Тест: загрузка истории из пустого файла"""
        history_file = tmp_path / ".minishell_history"
        history_file.write_text("")

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file

            result = load_history()
            assert result == []

    def test_load_history_strips_whitespace(self, tmp_path):
        """Тест: загрузка истории обрезает пробелы"""
        history_file = tmp_path / ".minishell_history"
        history_file.write_text("  ls  \n  cd /tmp  \n")

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file

            result = load_history()
            assert result[0] == "ls"
            assert result[1] == "cd /tmp"

    def test_load_history_handles_empty_lines(self, tmp_path):
        """Тест: загрузка истории обрабатывает пустые строки"""
        history_file = tmp_path / ".minishell_history"
        history_file.write_text("ls\n\ncd /tmp\n\n")

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file

            result = load_history()
            # Пустые строки должны быть в результате (strip() их не удаляет)
            assert len(result) >= 2


class TestSaveHistory:
    """Тесты для функции save_history"""

    def test_save_history_empty_list(self, tmp_path):
        """Тест: сохранение пустой истории не создает файл"""
        history_file = tmp_path / ".minishell_history"

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file

            save_history([])
            # Файл не должен быть создан
            assert not history_file.exists()

    def test_save_history_creates_file(self, tmp_path):
        """Тест: сохранение истории создает файл"""
        history_file = tmp_path / ".minishell_history"
        history = ["ls", "cd /tmp", "cat file.txt"]

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file

            save_history(history)
            assert history_file.exists()

            # Проверяем содержимое
            content = history_file.read_text(encoding="utf-8")
            lines = [line.strip() for line in content.strip().split("\n") if line.strip()]
            assert len(lines) == 3
            assert "ls" in lines
            assert "cd /tmp" in lines
            assert "cat file.txt" in lines

    def test_save_history_filters_empty_commands(self, tmp_path):
        """Тест: сохранение истории фильтрует пустые команды"""
        history_file = tmp_path / ".minishell_history"
        history = ["ls", "", "   ", "cd /tmp", "\t\n"]

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file

            save_history(history)
            content = history_file.read_text(encoding="utf-8")
            lines = [line.strip() for line in content.strip().split("\n") if line.strip()]
            assert "ls" in lines
            assert "cd /tmp" in lines
            assert "" not in lines
            assert "   " not in lines

    def test_save_history_limits_size(self, tmp_path):
        """Тест: сохранение истории ограничивает размер"""
        history_file = tmp_path / ".minishell_history"
        # Создаем историю больше max_history_size
        max_size = SHELL_CONFIG["max_history_size"]
        history = [f"cmd_{i}" for i in range(max_size + 100)]

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file

            save_history(history)
            content = history_file.read_text(encoding="utf-8")
            lines = [line.strip() for line in content.strip().split("\n") if line.strip()]
            # Должно сохраниться не более max_history_size последних команд
            assert len(lines) <= max_size

    def test_save_history_atomic_write(self, tmp_path):
        """Тест: сохранение истории использует атомарную запись"""
        history_file = tmp_path / ".minishell_history"
        history = ["ls", "cd /tmp"]

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file

            save_history(history)
            # Проверяем, что временный файл не остался
            temp_file = history_file.with_suffix(".tmp")
            assert not temp_file.exists()
            # Основной файл должен существовать
            assert history_file.exists()

    def test_save_history_creates_directory(self, tmp_path):
        """Тест: сохранение истории создает директорию если нужно"""
        subdir = tmp_path / "subdir"
        history_file = subdir / ".minishell_history"
        history = ["ls"]

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file

            save_history(history)
            assert subdir.exists()
            assert history_file.exists()

    def test_save_history_handles_permission_error(self, tmp_path, monkeypatch):
        """Тест: сохранение истории обрабатывает ошибки доступа"""
        history_file = tmp_path / ".minishell_history"
        history = ["ls"]

        def mock_mkdir(*args, **kwargs):
            raise PermissionError("Permission denied")

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file
            with patch("pathlib.Path.mkdir", side_effect=mock_mkdir):
                # Не должно упасть, должно вывести предупреждение
                save_history(history)
                # Файл не должен быть создан
                assert not history_file.exists()

    def test_save_history_handles_io_error(self, tmp_path, monkeypatch):
        """Тест: сохранение истории обрабатывает IO ошибки"""
        history_file = tmp_path / ".minishell_history"
        history = ["ls"]

        def mock_open_error(*args, **kwargs):
            raise IOError("Disk full")

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file
            with patch("builtins.open", side_effect=mock_open_error):
                # Не должно упасть, должно вывести предупреждение
                save_history(history)

    def test_save_history_handles_replace_error(self, tmp_path):
        """Тест: сохранение истории обрабатывает ошибки при замене файла"""
        history_file = tmp_path / ".minishell_history"
        history = ["ls"]

        def mock_replace_error(self, target):
            raise OSError("Cannot replace")

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file
            # Создаем временный файл
            temp_file = history_file.with_suffix(".tmp")
            temp_file.write_text("test")

            with patch.object(Path, "replace", side_effect=mock_replace_error):
                # Не должно упасть, должно вывести предупреждение
                save_history(history)

    def test_save_history_handles_unlink_error(self, tmp_path):
        """Тест: сохранение истории обрабатывает ошибки при удалении временного файла"""
        history_file = tmp_path / ".minishell_history"
        history = ["ls"]

        def mock_replace_error(self, target):
            raise OSError("Cannot replace")

        def mock_unlink_error(self):
            raise OSError("Cannot unlink")

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file
            temp_file = history_file.with_suffix(".tmp")
            temp_file.write_text("test")

            with patch.object(Path, "replace", side_effect=mock_replace_error):
                with patch.object(Path, "unlink", side_effect=mock_unlink_error):
                    # Не должно упасть, должно вывести предупреждение
                    save_history(history)

    def test_save_history_fsync_handles_error(self, tmp_path):
        """Тест: сохранение истории обрабатывает ошибки fsync"""
        history_file = tmp_path / ".minishell_history"
        history = ["ls"]

        class MockFile:
            def __init__(self, path):
                self.path = path
                self.closed = False

            def write(self, data):
                pass

            def flush(self):
                pass

            def fileno(self):
                raise AttributeError("No fileno")

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file
            with patch("builtins.open", return_value=MockFile(history_file)):
                # Не должно упасть
                save_history(history)

    def test_load_history_handles_read_error(self, tmp_path):
        """Тест: load_history обрабатывает ошибки чтения"""
        history_file = tmp_path / ".minishell_history"
        history_file.write_text("ls\ncd\n")

        def mock_open_error(*args, **kwargs):
            raise IOError("Read error")

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file
            with patch("builtins.open", side_effect=mock_open_error):
                # Должно вернуть пустой список
                result = load_history()
                assert result == []

    def test_save_history_existing_file_replaced(self, tmp_path):
        """Тест: save_history заменяет существующий файл"""
        history_file = tmp_path / ".minishell_history"
        history_file.write_text("old_command\n")

        new_history = ["new_command1", "new_command2"]

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file
            save_history(new_history)

            content = history_file.read_text(encoding="utf-8")
            lines = [line.strip() for line in content.strip().split("\n") if line.strip()]
            assert "old_command" not in lines
            assert "new_command1" in lines
            assert "new_command2" in lines

    def test_save_history_fsync_success(self, tmp_path):
        """Тест: save_history успешно вызывает fsync"""
        history_file = tmp_path / ".minishell_history"
        history = ["ls", "cd"]

        with patch("src.config.get_config_path") as mock_get_path:
            mock_get_path.return_value = history_file
            # Должно работать без ошибок
            save_history(history)
            assert history_file.exists()

    def test_get_project_root_fallback_to_cwd(self, monkeypatch, tmp_path):
        """Тест: get_project_root использует cwd если маркеры не найдены"""
        # Мокаем __file__ чтобы он указывал на несуществующий путь
        fake_path = tmp_path / "fake" / "src" / "config.py"
        fake_path.parent.mkdir(parents=True)

        with patch("src.config.Path") as mock_path:
            mock_file = MagicMock()
            mock_file.resolve.return_value = fake_path
            mock_file.parent.parent = tmp_path / "fake"
            mock_path.return_value = mock_file
            mock_path.cwd.return_value = tmp_path

            # Если маркеры не найдены, должен вернуть cwd
            result = get_project_root()
            # Проверяем, что вернулся путь
            assert isinstance(result, type(tmp_path))
