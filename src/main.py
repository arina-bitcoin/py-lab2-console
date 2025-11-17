import os
import sys

import typer

from src.comands import ShellState, app, log_command, setup_logging
from src.config import load_history, save_history
from src.constants import COMMAND_REQUIREMENTS, KNOWN_COMMANDS

# Глобальный объект состояния
shell_state = ShellState()


class CommandError(Exception):
    """Исключение для уже обработанных ошибок команд"""

    def __init__(self, message: str, already_handled: bool = True):
        super().__init__(message)
        self.already_handled = already_handled


class MiniShellRunner:
    def __init__(self, history, logger):
        self.running = True
        self.logger = logger
        # Загружаем историю из .minishell_history
        if history:
            shell_state.history.extend(history)

    def validate_args(self, cmd, args, user_input):
        if cmd in COMMAND_REQUIREMENTS:
            required_count, required_args = COMMAND_REQUIREMENTS[cmd]
            provided_count = len(args)

            if provided_count < required_count:
                missing = required_args.split()[provided_count:]
                error_msg = f"Отсутствует обязательный аргумент для команды '{cmd}'."
                f"Необходимо: {' '.join(missing)}"
                print(f"Ошибка: {error_msg}")
                print(f"Используйте: {cmd} --help для справки")
                log_command(user_input, False, error_msg)
                raise CommandError(error_msg)

    def execute_command(self, user_input: str):
        """
        Выполнить команду через Typer с полной обработкой ошибок

        Args:
            user_input: Строка с командой и аргументами

        Raises:
            Exception: При любой ошибке выполнения команды
        """
        # Пропускаем пустые команды
        if not user_input or not user_input.strip():
            return

        # Парсим команду и аргументы
        command_parts = user_input.strip().split()
        cmd = command_parts[0] if command_parts else None
        args = command_parts[1:] if len(command_parts) > 1 else []

        # Добавляем в историю ПЕРЕД проверкой команды
        # (чтобы все команды сохранялись, даже ошибочные)
        if not shell_state.history or shell_state.history[-1] != user_input:
            shell_state.history.append(user_input)
            shell_state.last_command = user_input

        # Проверяем, является ли команда известной (до вызова Typer)
        if cmd and cmd not in KNOWN_COMMANDS:
            error_msg = f"Неизвестная команда: '{cmd}'. Используйте 'help' для списка команд."
            print(f"Ошибка: {error_msg}")
            log_command(user_input, False, error_msg)
            raise CommandError(error_msg)

        # Сохраняем оригинальные аргументы
        original_argv = sys.argv

        try:
            # Подменяем аргументы для Typer
            sys.argv = ["minishell"] + command_parts

            # Перехватываем stderr для подавления сообщений Typer (Rich выводит в stderr)
            original_stderr = sys.stderr
            devnull_stderr = open(os.devnull, "w", encoding="utf-8")

            try:
                # Перенаправляем stderr чтобы скрыть сообщения Typer об ошибках
                sys.stderr = devnull_stderr

                # Запускаем Typer - он автоматически вызовет нужную функцию
                app()

            finally:
                # Всегда восстанавливаем stderr
                sys.stderr = original_stderr
                devnull_stderr.close()

        except SystemExit as e:
            # Typer всегда завершается с SystemExit
            if e.code != 0:  # Если мы дошли сюда, команда известна, но есть ошибка выполнения
                # Если команда известна, проверяем тип ошибки по коду
                if e.code == 2:
                    # Ошибка параметров (Missing/Bad parameter)
                    self.validate_args(cmd, args, user_input)
                    error_msg = f"Неверный аргумент для команды '{cmd}'"
                    print(f"Ошибка: {error_msg}")
                    print(f"Используйте: {cmd} --help для справки")
                    log_command(user_input, False, error_msg)
                    raise CommandError(error_msg)

                elif e.code == 1:
                    # Общая ошибка выполнения известной команды
                    error_msg = f"Ошибка выполнения команды '{cmd}'"
                    print(f"Ошибка: {error_msg}")
                    log_command(user_input, False, error_msg)
                    raise CommandError(error_msg)

                else:
                    # Неизвестный код ошибки
                    error_msg = f"Ошибка выполнения команды '{cmd}' (код: {e.code})"
                    print(f"Ошибка: {error_msg}")
                    log_command(user_input, False, error_msg)
                    raise CommandError(error_msg)

        except typer.BadParameter as e:
            # Ошибка валидации параметра
            error_msg = f"Неверный параметр для команды '{cmd}': {str(e)}"
            print(f"Ошибка: {error_msg}")
            print(f"Используйте: {cmd} --help для справки")
            log_command(user_input, False, error_msg)
            raise CommandError(error_msg)

        except FileNotFoundError as e:
            # Файл или директория не найдены
            error_msg = f"Файл или директория не найдены: {str(e)}"
            print(f"Ошибка: {error_msg}")
            log_command(user_input, False, error_msg)
            raise CommandError(error_msg)

        except PermissionError as e:
            # Ошибка доступа
            error_msg = f"Доступ запрещен: {str(e)}"
            print(f"Ошибка: {error_msg}")
            log_command(user_input, False, error_msg)
            raise CommandError(error_msg)

        except OSError as e:
            # Системная ошибка
            error_msg = f"Системная ошибка: {str(e)}"
            print(f"Ошибка: {error_msg}")
            log_command(user_input, False, error_msg)
            raise CommandError(error_msg)

        except ValueError as e:
            # Ошибка значения
            error_msg = f"Неверное значение: {str(e)}"
            print(f"Ошибка: {error_msg}")
            log_command(user_input, False, error_msg)
            raise CommandError(error_msg)

        except KeyboardInterrupt:
            # Пользователь прервал выполнение
            raise

        except CommandError:
            # Уже обработанная ошибка - просто пробрасываем
            raise

        except Exception as e:
            # Все остальные ошибки
            error_msg = str(e)

            # Формируем понятное сообщение
            print(f"Ошибка выполнения команды '{cmd}': {error_msg}")

            # Добавляем подсказку
            if cmd:
                print(f"Для справки используйте: {cmd} --help или help {cmd}")

            log_command(user_input, False, error_msg)
            raise CommandError(error_msg)

        finally:
            # Восстанавливаем оригинальные аргументы
            sys.argv = original_argv
            # Сохраняем историю после выполнения команды
            save_history(shell_state.history)

    def run_interactive(self):
        """Запуск интерактивной оболочки"""
        print("Мини-оболочка на Typer. Введите 'help' для справки, 'exit' для выхода.")

        while self.running:
            try:
                # Показываем текущий каталог в промпте
                prompt = f"{os.path.basename(shell_state.current_dir)} $ "
                user_input = input(prompt)

                if user_input.lower() == "exit":
                    # Добавляем команду exit в историю перед выходом
                    if not shell_state.history or shell_state.history[-1] != user_input:
                        shell_state.history.append(user_input)
                    # Сохраняем историю перед выходом
                    save_history(shell_state.history)
                    self.running = False
                else:
                    self.execute_command(user_input)

            except KeyboardInterrupt:
                print("\nДля выхода введите 'exit'")
                # Сохраняем историю при прерывании
                save_history(shell_state.history)
            except EOFError:
                print("\nВыход")
                # Сохраняем историю перед выходом
                save_history(shell_state.history)
            except CommandError:
                # Ошибка уже обработана и выведена - не показываем "Неожиданная ошибка"
                # Сохраняем историю
                save_history(shell_state.history)
            except Exception as e:
                # Только для действительно неожиданных ошибок
                error_msg = str(e)
                if not isinstance(e, CommandError) and "Ошибка:" not in error_msg:
                    print(f"Неожиданная ошибка: {error_msg}")
                # Сохраняем историю даже при ошибке
                save_history(shell_state.history)


def main():
    """Основная функция запуска"""
    try:
        # Если переданы аргументы командной строки
        if len(sys.argv) > 1:
            # Объединяем все аргументы в одну строку
            command = " ".join(sys.argv[1:])
            runner = MiniShellRunner(load_history(), setup_logging())
            try:
                runner.execute_command(command)
            except CommandError:
                # Ошибка уже обработана и выведена
                sys.exit(1)
            # История сохраняется внутри execute_command
        else:
            # Интерактивный режим
            runner = MiniShellRunner(load_history(), setup_logging())
            runner.run_interactive()
    finally:
        # Финальное сохранение истории перед выходом
        save_history(shell_state.history)


if __name__ == "__main__":
    main()
