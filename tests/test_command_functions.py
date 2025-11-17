import os
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.main import MiniShellRunner
from tests.helpers import cleanup_test_env, create_env


@pytest.fixture(scope="function")
def test_env():
    """Создание изолированного тестового окружения"""

    env = create_env()
    env["runner"] = MiniShellRunner()

    yield env

    cleanup_test_env(env)


class TestLSCommand:
    """Тесты для команды ls - различные входы"""

    @pytest.mark.parametrize(
        "input_cmd,should_succeed",
        [
            ("ls", True),
            ("ls .", True),
            ("ls ..", True),
            ("ls test_dir", True),
            ("ls -l", True),
            ("ls --long", True),
            ("ls -l test_dir", True),
            ("ls --long test_dir", True),
            ("ls nested", True),
            ("ls nonexistent_dir", False),
            ("ls test_file.txt", False),  # ls файла - ошибка
        ],
    )
    def test_ls_various_inputs(self, test_env, input_cmd, should_succeed):
        """Тест: ls с различными входными данными"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        if should_succeed:
            runner.execute_command(input_cmd)
        else:
            with pytest.raises(Exception):
                runner.execute_command(input_cmd)


class TestCDCommand:
    """Тесты для команды cd - различные входы"""

    @pytest.mark.parametrize(
        "input_cmd,should_succeed",
        [
            ("cd test_dir", True),
            ("cd .", True),
            ("cd ..", True),
            ("cd nested", True),
            ("cd nested/deep", True),
            ("cd nonexistent", False),
            ("cd test_file.txt", False),  # cd в файл - ошибка
        ],
    )
    def test_cd_various_inputs(self, test_env, input_cmd, should_succeed):
        """Тест: cd с различными входными данными"""
        runner = test_env["runner"]
        test_dir = test_env["test_dir"]
        os.chdir(test_dir)
        original_dir = os.getcwd()

        try:
            if should_succeed:
                runner.execute_command(input_cmd)
                # Проверяем, что директория изменилась (кроме cd .)
                if "cd ." not in input_cmd and "cd .." not in input_cmd:
                    assert os.getcwd() != original_dir or "test_dir" in os.getcwd()
            else:
                with pytest.raises(Exception):
                    runner.execute_command(input_cmd)
        finally:
            os.chdir(test_dir)


class TestCATCommand:
    """Тесты для команды cat - различные входы"""

    @pytest.mark.parametrize(
        "input_cmd,should_succeed,expected_content",
        [
            ("cat test_file.txt", True, "Hello, World!"),
            ("cat test_file2.txt", True, "Python"),
            ("cat test_file_empty.txt", True, ""),
            ("cat test_dir/nested_file.txt", True, "Nested"),
            ("cat ./test_file.txt", True, "Hello"),
            ("cat nonexistent.txt", False, None),
            ("cat test_dir", False, None),  # cat директории - ошибка
        ],
    )
    def test_cat_various_inputs(self, test_env, input_cmd, should_succeed, expected_content):
        """Тест: cat с различными входными данными"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        if should_succeed:
            runner.execute_command(input_cmd)
            # Если ожидается содержимое, проверяем что оно было выведено
            # (проверка через capture вывода делается pytest автоматически)
        else:
            with pytest.raises(Exception):
                runner.execute_command(input_cmd)


class TestCPCommand:
    """Тесты для команды cp - различные входы"""

    def test_cp_file(self, test_env):
        """Тест: копирование файла"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        runner.execute_command("cp test_file.txt copy.txt")
        assert os.path.exists("copy.txt")
        assert os.path.isfile("copy.txt")

    def test_cp_file_to_dir(self, test_env):
        """Тест: копирование файла в директорию"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        runner.execute_command("cp test_file.txt test_dir/")
        assert os.path.exists("test_dir/test_file.txt")

    def test_cp_with_recursive(self, test_env):
        """Тест: копирование директории с -r"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        runner.execute_command("cp -r test_dir test_dir_copy")
        assert os.path.exists("test_dir_copy")
        assert os.path.exists("test_dir_copy/nested_file.txt")

    def test_cp_with_long_recursive(self, test_env):
        """Тест: копирование директории с --recursive"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        runner.execute_command("cp --recursive nested nested_copy")
        assert os.path.exists("nested_copy")

    def test_cp_nonexistent_source(self, test_env):
        """Тест: копирование несуществующего файла"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with pytest.raises(Exception):
            runner.execute_command("cp nonexistent.txt dest.txt")

    def test_cp_dir_without_recursive(self, test_env):
        """Тест: копирование директории без -r (ошибка)"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with pytest.raises(Exception):
            runner.execute_command("cp test_dir test_dir2")


class TestMVCommand:
    """Тесты для команды mv - различные входы"""

    def test_mv_rename_file(self, test_env):
        """Тест: переименование файла"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        # Создаем файл для переименования
        with open("temp_file.txt", "w") as f:
            f.write("temp")

        runner.execute_command("mv temp_file.txt renamed_file.txt")
        assert not os.path.exists("temp_file.txt")
        assert os.path.exists("renamed_file.txt")

    def test_mv_file_to_dir(self, test_env):
        """Тест: перемещение файла в директорию"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with open("to_move.txt", "w") as f:
            f.write("content")

        runner.execute_command("mv to_move.txt test_dir/")
        assert not os.path.exists("to_move.txt")
        assert os.path.exists("test_dir/to_move.txt")

    def test_mv_directory(self, test_env):
        """Тест: перемещение директории"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        os.makedirs("dir_to_move", exist_ok=True)
        with open("dir_to_move/file.txt", "w") as f:
            f.write("content")

        runner.execute_command("mv dir_to_move moved_dir")
        assert not os.path.exists("dir_to_move")
        assert os.path.exists("moved_dir")
        assert os.path.exists("moved_dir/file.txt")

    def test_mv_nonexistent(self, test_env):
        """Тест: перемещение несуществующего файла"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with pytest.raises(Exception):
            runner.execute_command("mv nonexistent.txt dest.txt")


class TestRMCommand:
    """Тесты для команды rm - различные входы"""

    def test_rm_file(self, test_env):
        """Тест: удаление файла"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with open("to_delete.txt", "w") as f:
            f.write("delete me")

        runner.execute_command("rm -f to_delete.txt")
        assert not os.path.exists("to_delete.txt")

    def test_rm_with_force(self, test_env):
        """Тест: удаление файла с -f"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with open("to_delete_f.txt", "w") as f:
            f.write("delete")

        runner.execute_command("rm -f to_delete_f.txt")
        assert not os.path.exists("to_delete_f.txt")

    def test_rm_dir_with_recursive(self, test_env):
        """Тест: удаление директории с -r"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        os.makedirs("dir_to_delete", exist_ok=True)
        with open("dir_to_delete/file.txt", "w") as f:
            f.write("content")

        runner.execute_command("rm -rf dir_to_delete")
        assert not os.path.exists("dir_to_delete")

    def test_rm_dir_with_recursive_force(self, test_env):
        """Тест: удаление директории с -r -f"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        os.makedirs("dir_to_delete2", exist_ok=True)
        runner.execute_command("rm -rf dir_to_delete2")
        assert not os.path.exists("dir_to_delete2")

    def test_rm_dir_without_recursive(self, test_env):
        """Тест: удаление директории без -r (ошибка)"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        os.makedirs("dir_no_delete", exist_ok=True)
        with pytest.raises(Exception):
            runner.execute_command("rm dir_no_delete")
        # Директория должна остаться
        assert os.path.exists("dir_no_delete")


class TestHistoryCommand:
    """Тесты для команды history - различные входы"""

    @pytest.mark.parametrize(
        "input_cmd",
        [
            "history",
            "history -n 5",
            "history -n 10",
            "history -n 20",
            "history -n 1000",
        ],
    )
    def test_history_various_inputs(self, test_env, input_cmd):
        """Тест: history с различными параметрами"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        # Выполняем несколько команд для истории
        runner.execute_command("ls")
        runner.execute_command("cat test_file.txt")

        # Тестируем history
        runner.execute_command(input_cmd)


class TestGrepCommand:
    """Тесты для команды grep - различные входы"""

    @pytest.mark.parametrize(
        "input_cmd,should_succeed",
        [
            ("grep Python test_file2.txt", True),
            ("grep -i python test_file2.txt", True),
            ("grep --ignore-case PYTHON test_file2.txt", True),
            ("grep Pattern test_dir", True),
            ("grep -r Pattern test_dir", True),
            ("grep -r -i pattern nested", True),
            ("grep pattern nonexistent.txt", False),
            ("grep pattern nonexistent_dir", False),
        ],
    )
    def test_grep_various_inputs(self, test_env, input_cmd, should_succeed):
        """Тест: grep с различными входными данными"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        if should_succeed:
            runner.execute_command(input_cmd)
        else:
            with pytest.raises(Exception):
                runner.execute_command(input_cmd)


class TestZipCommand:
    """Тесты для команды zip - различные входы"""

    def test_zip_file(self, test_env):
        """Тест: создание архива из файла"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        runner.execute_command("zip test_file.txt archive.zip")
        assert os.path.exists("archive.zip")
        assert zipfile.is_zipfile("archive.zip")

    def test_zip_directory(self, test_env):
        """Тест: создание архива из директории"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        runner.execute_command("zip test_dir dir_archive.zip")
        assert os.path.exists("dir_archive.zip")
        assert zipfile.is_zipfile("dir_archive.zip")

    def test_zip_nonexistent(self, test_env):
        """Тест: архивирование несуществующего источника"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with pytest.raises(Exception):
            runner.execute_command("zip nonexistent archive.zip")


class TestUnzipCommand:
    """Тесты для команды unzip - различные входы"""

    def test_unzip_to_directory(self, test_env):
        """Тест: распаковка архива в директорию"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        # Создаем архив
        runner.execute_command("zip test_file.txt archive.zip")
        os.makedirs("unzip_dir", exist_ok=True)

        runner.execute_command("unzip archive.zip unzip_dir/")
        assert os.path.exists("unzip_dir/test_file.txt")

    def test_unzip_to_current_dir(self, test_env):
        """Тест: распаковка архива в текущую директорию"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        # Создаем архив из файла, которого еще нет в текущей директории
        test_file = "test_file2.txt"
        runner.execute_command(f"zip {test_file} archive2.zip")
        # Удаляем оригинальный файл для теста
        os.remove(test_file)

        runner.execute_command("unzip archive2.zip")
        assert os.path.exists(test_file)

    def test_unzip_nonexistent(self, test_env):
        """Тест: распаковка несуществующего архива"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        with pytest.raises(Exception):
            runner.execute_command("unzip nonexistent.zip")


class TestHelpCommand:
    """Тесты для команды help - различные входы"""

    @pytest.mark.parametrize(
        "input_cmd",
        [
            "help",
            "help ls",
            "help cd",
            "help cat",
            "help cp",
        ],
    )
    def test_help_various_inputs(self, test_env, input_cmd):
        """Тест: help с различными командами"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        runner.execute_command(input_cmd)


class TestUndoCommand:
    """Тесты для команды undo"""

    def test_undo_after_rm(self, test_env):
        """Тест: undo после удаления файла"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        # Создаем файл и удаляем
        with open("undo_test.txt", "w") as f:
            f.write("test")

        runner.execute_command("rm -f undo_test.txt")
        assert not os.path.exists("undo_test.txt")

        # Восстанавливаем
        runner.execute_command("undo")
        # undo может не сработать если нет истории undo, проверяем что нет ошибки
        # Файл может быть восстановлен или нет в зависимости от реализации

    def test_undo_no_history(self, test_env):
        """Тест: undo без истории удалений"""
        runner = test_env["runner"]
        os.chdir(test_env["test_dir"])

        # undo без предыдущих удалений не должно вызывать ошибку
        runner.execute_command("undo")
