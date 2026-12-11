import logging
from pathlib import Path


def setup_logging(workflow: str, run_id: str, level: int = logging.INFO,) -> None:
    """Configure logging for a workflow run.

    Write to a log file named after `run_id` under `logs/<workflow>/`.

    Args:
        workflow: Workflow name used as the log directory name.
        run_id: Identifier used to name the log file.
        level: Minimum logging level.
    """

    log_path = Path.cwd() / "logs" / workflow
    log_path.mkdir(parents = True, exist_ok = True)
    log_file = log_path / f"{run_id}.log"

    formatter = logging.Formatter(
        fmt=(
            "%(asctime)s | %(levelname)-8s | "
            "%(name)-15s | %(message)s"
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


def get_raw_table_name(name):
    """Return the dataset-qualified name of a raw BigQuery table.

    Args:
        name: Unqualified table name, such as `channel`.

    Returns:
        The table name in `dataset.table` format, such as `raw.channel`.
    """
    
    factory =  {
        "music_chart": "raw.raw_music_chart",
        "channel": "raw.raw_channel",
        "init_video": "raw.raw_init_video",
        "video": "raw.raw_video",
        "comment": "raw.raw_comment"
    }
    return factory[name]