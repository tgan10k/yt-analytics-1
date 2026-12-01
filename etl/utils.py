import logging
from pathlib import Path


def setup_logging(workflow: str, run_id: str, level: int = logging.INFO,) -> None:
    log_path = Path.cwd() / "logs" / workflow
    log_path.mkdir(parents = True, exist_ok = True)
    log_file = log_path / f"{run_id}.log"

    formatter = logging.Formatter(
        fmt=(
            "%(asctime)s | %(levelname)-8s | "
            "%(name)s | %(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(
        filename = log_file,
        mode = "a",
        encoding = "utf-8"
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    
    logging.basicConfig(
        level = level,
        handlers = [file_handler, console_handler],
        force = True
    )
