"""
Progress messages of an experiment, as log records with a level.

The lines bexhoma shows while an experiment runs are the format that the logs in
``logs_tests/``, the documentation and the tests rely on. They go through the
logger ``bexhoma.console``, which writes the plain text to stdout, so the output
is the same as that of ``print()``. Because they are log records, they can be
filtered by level or collected::

    logging.getLogger('bexhoma.console').setLevel(logging.WARNING)      # only warnings and errors
    logging.getLogger('bexhoma.console').addHandler(logging.FileHandler('bexhoma.log'))

Messages do not reach the root logger, otherwise ``-db`` would show them twice.
Output a command is asked for (the summary, the tables of ``bexhoma status``) is
not a progress message and stays with ``print()``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import logging

__all__ = ['LOGGER_NAME', 'ConsoleHandler', 'info', 'warning', 'error']

#: Name of the logger of all progress messages.
LOGGER_NAME = 'bexhoma.console'


class ConsoleHandler(logging.Handler):
    """Writes the text of a record to the current stdout, without level or time."""

    def emit(self, record: logging.LogRecord) -> None:
        """Print a record; one with an ``end`` other than a line break is shown at once."""
        end = getattr(record, 'end', '\n')
        if end == '\n':
            print(record.getMessage())
        else:
            print(record.getMessage(), end=end, flush=True)


def _logger() -> logging.Logger:
    """The logger, with its handler attached on first use."""
    logger = logging.getLogger(LOGGER_NAME)
    if not any(isinstance(handler, ConsoleHandler) for handler in logger.handlers):
        logger.addHandler(ConsoleHandler())
        logger.propagate = False
        if logger.level == logging.NOTSET:
            logger.setLevel(logging.INFO)
    return logger


def _log(level: int, values: tuple, end: str) -> None:
    """Log the values joined by blanks, as ``print()`` shows them."""
    # no arguments for the record: a % in the text is not a placeholder
    _logger().log(level, ' '.join(str(value) for value in values), extra={'end': end}, stacklevel=3)


def info(*values: object, end: str = '\n') -> None:
    """Show progress.

    :param values: Joined by blanks, like the arguments of ``print()``.
    :param end: Written after the text; ``''`` when a later message ends the line.
    """
    _log(logging.INFO, values, end)


def warning(*values: object, end: str = '\n') -> None:
    """Show something the experiment goes on with, but the user should know; parameters as :func:`info`."""
    _log(logging.WARNING, values, end)


def error(*values: object, end: str = '\n') -> None:
    """Show a failure; parameters as :func:`info`."""
    _log(logging.ERROR, values, end)
