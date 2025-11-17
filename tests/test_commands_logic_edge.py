"""
Тесты для граничных случаев бизнес-логики (commands_logic.py)
Покрытие: edge cases, error paths
"""

import os
import sys
import tempfile
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.commands_logic import (
    cmd_cat,
    cmd_cd,
    cmd_cp,
    cmd_grep,
    cmd_history,
    cmd_ls,
    cmd_rm,
    cmd_undo,
    cmd_unzip,
    cmd_zip,
    resolve_path,
)


class TestCommandsLogicEdgeCases:
    """Тесты для граничных случаев бизнес-логики"""

    def test_cmd_ls_nonexistent_path(self):
        """Тест: cmd_ls с несуществующим путем"""
        with pytest.raises(FileNotFoundError):
            cmd_ls("/nonexistent/path/12345", False)

    def test_cmd_ls_file_instead_of_dir(self):
        """Тест: cmd_ls с файлом вместо директории"""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"test")
            temp_file = f.name

        try:
            with pytest.raises(OSError):  # NotADirectoryError наследуется от OSError
                cmd_ls(temp_file, False)
        finally:
            os.unlink(temp_file)

    def test_cmd_cd_nonexistent_path(self):
        """Тест: cmd_cd с несуществующим путем"""
        with pytest.raises(FileNotFoundError):
            cmd_cd("/nonexistent/path/12345")

    def test_cmd_cat_nonexistent_file(self):
        """Тест: cmd_cat с несуществующим файлом"""
        with pytest.raises(FileNotFoundError):
            cmd_cat("/nonexistent/file/12345.txt")

    def test_cmd_cat_directory(self):
        """Тест: cmd_cat с директорией"""
        with tempfile.TemporaryDirectory() as temp_dir:
            with pytest.raises(IsADirectoryError):
                cmd_cat(temp_dir)

    def test_cmd_cp_dir_without_recursive(self):
        """Тест: cmd_cp директории без -r"""
        with tempfile.TemporaryDirectory() as temp_dir:
            subdir = os.path.join(temp_dir, "subdir")
            os.makedirs(subdir)
            with pytest.raises(ValueError):
                cmd_cp(subdir, os.path.join(temp_dir, "dest"), False)

    def test_cmd_rm_dir_without_recursive(self):
        """Тест: cmd_rm директории без -r"""
        with tempfile.TemporaryDirectory() as temp_dir:
            subdir = os.path.join(temp_dir, "subdir")
            os.makedirs(subdir)
            with pytest.raises(ValueError):
                cmd_rm(subdir, False, False, None)

    def test_cmd_rm_protected_path(self):
        """Тест: cmd_rm защищенного пути"""
        home = os.path.expanduser("~")
        with pytest.raises(PermissionError):
            cmd_rm(home, True, True, None)

    def test_cmd_rm_cancellation(self):
        """Тест: cmd_rm с отменой через callback"""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"test")
            temp_file = f.name

        def cancel_callback(path, is_dir):
            return False  # Отмена

        try:
            with pytest.raises(ValueError):  # Операция отменена
                cmd_rm(temp_file, False, False, cancel_callback)
            # Файл не должен быть удален
            assert os.path.exists(temp_file)
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)

    def test_cmd_grep_invalid_regex(self):
        """Тест: cmd_grep с неверным регулярным выражением"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
            f.write("test content")
            temp_file = f.name

        try:
            import re

            with pytest.raises(re.error):
                cmd_grep("[", temp_file, False, False)
        finally:
            os.unlink(temp_file)

    def test_cmd_grep_nonexistent_path(self):
        """Тест: cmd_grep с несуществующим путем"""
        with pytest.raises(FileNotFoundError):
            cmd_grep("pattern", "/nonexistent/path/12345", False, False)

    def test_cmd_zip_nonexistent_source(self):
        """Тест: cmd_zip с несуществующим источником"""
        with pytest.raises(FileNotFoundError):
            cmd_zip("/nonexistent/source/12345", "/tmp/archive.zip")

    def test_cmd_unzip_nonexistent_archive(self):
        """Тест: cmd_unzip с несуществующим архивом"""
        with pytest.raises(FileNotFoundError):
            cmd_unzip("/nonexistent/archive/12345.zip", "/tmp")

    def test_cmd_unzip_bad_zip_file(self):
        """Тест: cmd_unzip с поврежденным архивом"""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as f:
            f.write(b"not a zip file")
            temp_zip = f.name

        try:
            with pytest.raises(zipfile.BadZipFile):
                cmd_unzip(temp_zip, "/tmp")
        finally:
            os.unlink(temp_zip)

    def test_cmd_history_empty_list(self):
        """Тест: cmd_history с пустым списком"""
        result = cmd_history([], 10)
        assert result == []

    def test_cmd_history_large_n(self):
        """Тест: cmd_history с большим n"""
        history = ["cmd1", "cmd2", "cmd3"]
        result = cmd_history(history, 100)
        assert len(result) == 3

    def test_cmd_undo_none(self):
        """Тест: cmd_undo с None"""
        result = cmd_undo(None)
        assert result is None

    def test_cmd_undo_with_command(self):
        """Тест: cmd_undo с командой"""
        result = cmd_undo("ls -l")
        assert result == "ls -l"

    def test_resolve_path_none(self):
        """Тест: resolve_path с None"""
        result = resolve_path(None)
        assert os.path.isabs(result)

    def test_resolve_path_empty_after_strip(self):
        """Тест: resolve_path с пустой строкой после strip"""
        result = resolve_path("   ")
        assert os.path.isabs(result)

    def test_cmd_rm_with_force_no_callback(self):
        """Тест: cmd_rm с force=True не требует callback"""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"test")
            temp_file = f.name

        try:
            # С force=True callback не нужен
            result = cmd_rm(temp_file, False, True, None)
            assert result == temp_file
            # Файл должен быть удален
            assert not os.path.exists(temp_file)
        except Exception:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
            raise

    def test_cmd_rm_dir_with_force(self):
        """Тест: cmd_rm директории с force=True"""
        with tempfile.TemporaryDirectory() as temp_dir:
            subdir = os.path.join(temp_dir, "subdir")
            os.makedirs(subdir)
            result = cmd_rm(subdir, True, True, None)
            assert result == subdir
            # Директория должна быть удалена
            assert not os.path.exists(subdir)

    def test_cmd_cp_file_to_existing_dir(self):
        """Тест: cmd_cp файла в существующую директорию"""
        with tempfile.TemporaryDirectory() as temp_dir:
            source_file = os.path.join(temp_dir, "source.txt")
            dest_dir = os.path.join(temp_dir, "dest")
            os.makedirs(dest_dir)

            with open(source_file, "w") as f:
                f.write("test")

            src, dst = cmd_cp(source_file, dest_dir, False)
            # Должен скопироваться в dest_dir/source.txt
            assert os.path.exists(os.path.join(dest_dir, "source.txt"))

    def test_cmd_grep_recursive(self):
        """Тест: cmd_grep с recursive=True"""
        with tempfile.TemporaryDirectory() as temp_dir:
            subdir = os.path.join(temp_dir, "subdir")
            os.makedirs(subdir)

            file1 = os.path.join(temp_dir, "file1.txt")
            file2 = os.path.join(subdir, "file2.txt")

            with open(file1, "w") as f:
                f.write("pattern")
            with open(file2, "w") as f:
                f.write("pattern")

            results = cmd_grep("pattern", temp_dir, True, False)
            # Должно найти в обоих файлах
            assert len(results) >= 2

    def test_cmd_grep_ignore_case(self):
        """Тест: cmd_grep с ignore_case=True"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
            f.write("PATTERN\npattern\nPattern")
            temp_file = f.name

        try:
            results = cmd_grep("pattern", temp_file, False, True)
            # Должно найти все варианты
            assert len(results) == 3
        finally:
            os.unlink(temp_file)

    def test_cmd_zip_directory(self):
        """Тест: cmd_zip директории"""
        with tempfile.TemporaryDirectory() as temp_dir:
            subdir = os.path.join(temp_dir, "subdir")
            os.makedirs(subdir)

            file1 = os.path.join(temp_dir, "file1.txt")
            file2 = os.path.join(subdir, "file2.txt")

            with open(file1, "w") as f:
                f.write("test1")
            with open(file2, "w") as f:
                f.write("test2")

            archive_path = os.path.join(temp_dir, "archive.zip")
            result = cmd_zip(temp_dir, archive_path)
            assert result == archive_path
            assert os.path.exists(archive_path)

    def test_cmd_unzip_to_specific_dir(self):
        """Тест: cmd_unzip в конкретную директорию"""
        import zipfile

        with tempfile.TemporaryDirectory() as temp_dir:
            # Создаем ZIP архив
            archive_path = os.path.join(temp_dir, "test.zip")
            with zipfile.ZipFile(archive_path, "w") as zf:
                zf.writestr("file.txt", "content")

            # Распаковываем в поддиректорию
            extract_dir = os.path.join(temp_dir, "extract")
            os.makedirs(extract_dir)

            arch, dest = cmd_unzip(archive_path, extract_dir)
            assert arch == archive_path
            assert dest == extract_dir
            assert os.path.exists(os.path.join(extract_dir, "file.txt"))

    def test_cmd_cat_unicode_content(self):
        """Тест: cmd_cat с Unicode содержимым"""
        with tempfile.NamedTemporaryFile(
            mode="w", delete=False, encoding="utf-8", suffix=".txt"
        ) as f:
            f.write("Тест\nПривет\nМир")
            temp_file = f.name

        try:
            content = cmd_cat(temp_file)
            assert "Тест" in content
            assert "Привет" in content
        finally:
            os.unlink(temp_file)

    def test_cmd_ls_long_format_empty_dir(self):
        """Тест: cmd_ls -l с пустой директорией"""
        with tempfile.TemporaryDirectory() as temp_dir:
            result = cmd_ls(temp_dir, True)
            assert result == []

    def test_cmd_history_single_command(self):
        """Тест: cmd_history с одной командой"""
        result = cmd_history(["ls"], 10)
        assert len(result) == 1
        assert result[0] == (1, "ls")

    def test_cmd_history_exact_n(self):
        """Тест: cmd_history с точным n"""
        history = [f"cmd_{i}" for i in range(5)]
        result = cmd_history(history, 3)
        assert len(result) == 3
        assert result[0][0] == 3  # Начинается с 3

    def test_cmd_grep_no_matches(self):
        """Тест: cmd_grep без совпадений"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
            f.write("no matches here")
            temp_file = f.name

        try:
            results = cmd_grep("pattern", temp_file, False, False)
            assert results == []
        finally:
            os.unlink(temp_file)

    def test_cmd_zip_single_file(self):
        """Тест: cmd_zip одного файла"""
        with tempfile.TemporaryDirectory() as temp_dir:
            source_file = os.path.join(temp_dir, "source.txt")
            with open(source_file, "w") as f:
                f.write("test")

            archive_path = os.path.join(temp_dir, "archive.zip")
            result = cmd_zip(source_file, archive_path)
            assert result == archive_path
            assert os.path.exists(archive_path)

    def test_cmd_ls_long_format_with_files(self):
        """Тест: cmd_ls -l с файлами в директории"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Создаем несколько файлов
            for i in range(3):
                test_file = os.path.join(temp_dir, f"file{i}.txt")
                with open(test_file, "w") as f:
                    f.write("test")

            result = cmd_ls(temp_dir, True)
            assert len(result) == 3
            assert all(isinstance(item, type(result[0])) for item in result)  # Все FileInfo
            assert all(item.name.startswith("file") for item in result)

    def test_cmd_grep_multiple_matches_in_file(self):
        """Тест: cmd_grep находит несколько совпадений в одном файле"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
            f.write("pattern\nno match\npattern again\npattern")
            temp_file = f.name

        try:
            results = cmd_grep("pattern", temp_file, False, False)
            assert len(results) == 3
            assert all(match.line_number in [1, 3, 4] for match in results)
        finally:
            os.unlink(temp_file)

    def test_cmd_grep_non_recursive_dir(self):
        """Тест: cmd_grep в директории без recursive"""
        with tempfile.TemporaryDirectory() as temp_dir:
            file1 = os.path.join(temp_dir, "file1.txt")
            subdir = os.path.join(temp_dir, "subdir")
            os.makedirs(subdir)
            file2 = os.path.join(subdir, "file2.txt")

            with open(file1, "w") as f:
                f.write("pattern")
            with open(file2, "w") as f:
                f.write("pattern")

            results = cmd_grep("pattern", temp_dir, False, False)
            # Должно найти только в корневой директории
            assert len(results) == 1
            assert "file1.txt" in results[0].file_path

    def test_cmd_cp_dir_with_recursive(self):
        """Тест: cmd_cp директории с recursive=True"""
        with tempfile.TemporaryDirectory() as temp_dir:
            source_dir = os.path.join(temp_dir, "source")
            os.makedirs(source_dir)
            source_file = os.path.join(source_dir, "file.txt")
            with open(source_file, "w") as f:
                f.write("test")

            dest_dir = os.path.join(temp_dir, "dest")
            src, dst = cmd_cp(source_dir, dest_dir, True)
            assert os.path.exists(dest_dir)
            assert os.path.exists(os.path.join(dest_dir, "file.txt"))
