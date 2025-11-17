# Конфигурация оболочки
SHELL_CONFIG = {
    "history_file": ".minishell_history",
    "log_file": "shell.log",
    "max_history_size": 1000,
    "trash_dir": ".trash",  # Для команды undo
}

# Список известных команд для проверки unknown command
KNOWN_COMMANDS = {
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

# Требования к аргументам для каждой команды
COMMAND_REQUIREMENTS = {
    "cd": (1, "path"),
    "cat": (1, "file"),
    "cp": (2, "source destination"),
    "mv": (2, "source destination"),
    "rm": (1, "target"),
    "grep": (2, "pattern path"),
    "zip": (2, "source archive"),
    "unzip": (1, "archive"),
}
