import logging
import sys


def setup_logging(verbosity: int = 0):
    """
    Configures logging with a simplified format.

    Verbosity levels:
    0: WARNING (default)
    1: INFO
    2: DEBUG
    """
    # Map verbosity to logging levels
    if verbosity == 0:
        level = logging.WARNING
    elif verbosity == 1:
        level = logging.INFO
    else:
        level = logging.DEBUG

    # Simplified format: [LEVEL] message
    log_format = "[%(levelname)s] %(message)s"

    logging.basicConfig(
        level=level,
        format=log_format,
        stream=sys.stdout
    )
