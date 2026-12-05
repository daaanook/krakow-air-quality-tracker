"""Day 21: one place for the logging format that all command line scripts use."""
import logging

FORMAT = "%(asctime)s %(levelname)s %(message)s"


def setup_logging(level=logging.INFO):
    """Print log messages with time and level. Call it once at the start of main()."""
    logging.basicConfig(level=level, format=FORMAT)
