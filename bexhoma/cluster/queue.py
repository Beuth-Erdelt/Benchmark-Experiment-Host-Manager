"""
Redis of a cluster object: chunk queues and pod counters of the experiments.

The jobs of an experiment synchronise through the message queue (Redis) of the
cluster: each parallel pod pops its chunk number from a list, per-pod
configurations are stored as JSON, and pod counters count down until all pods
of a round are ready. The message queue's deployment itself is started and
stopped by the components of the cluster object (``cluster.components.start_messagequeue()``).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import json
from typing import TYPE_CHECKING

from bexhoma import console

if TYPE_CHECKING:
    from ..clusters import Kubernetes

__all__ = ['ClusterQueue', 'MESSAGEQUEUE_FILL_MAX_ATTEMPTS', 'MESSAGEQUEUE_FILL_RETRY_SECONDS']

#: Attempts at filling a chunk-assignment queue before giving up. Each attempt
#: clears and refills the queue, so a retry is always safe; it covers a push
#: whose reply was lost, which leaves the queue one entry short or long.
MESSAGEQUEUE_FILL_MAX_ATTEMPTS = 3

#: Seconds to wait between queue-fill attempts, matching the pause
#: :meth:`~bexhoma.cluster.exec.ClusterExec.upload_file` uses between its retries.
MESSAGEQUEUE_FILL_RETRY_SECONDS = 10


class ClusterQueue:
    """Chunk queues, values and pod counters in the Redis of the cluster (``cluster.queue``).

    Runs ``redis-cli`` in the Redis pod through the :class:`~bexhoma.clusters.Kubernetes`
    object it belongs to.

    :param cluster: The cluster object.
    """

    def __init__(self, cluster: Kubernetes) -> None:
        self._cluster = cluster

    def _messagequeue_pod(self) -> str:
        """Name of the Redis (message queue) pod; empty if there is none."""
        pods_messagequeue = self._cluster.api.get_pods(component='messagequeue')
        pod_messagequeue = pods_messagequeue[0] if pods_messagequeue else ''
        self._cluster.logger.debug(f"I am using messagequeue {pod_messagequeue}")
        return pod_messagequeue

    def _run(self, command: str) -> str:
        """Run a command in the Redis pod.

        :param command: The command; it may be repeated, so it must be harmless twice.
        :return: Its standard output; empty if there is no Redis pod.
        """
        pod = self._messagequeue_pod()
        if not pod:
            return ''
        _, stdout, _ = self._cluster.exec.execute_command_in_pod_api(command=command, pod=pod)
        return str(stdout or '')

    def refill_messagequeue(self, queue: str, length: int):
        """
        Clear a Redis list and push ``1..length`` onto it, in one exec.

        ``RPUSH`` of all numbers at once is atomic, and the command as a whole
        always leaves the same list, so it is safe to repeat.

        :param queue: Redis key (queue name).
        :param length: Number of chunk numbers to push.
        :return: List length reported by ``RPUSH``, or ``None`` if unreadable.
        :rtype: int or None
        """
        numbers = ' '.join(str(i) for i in range(1, length + 1))
        mq_command = f'redis-cli del {queue} > /dev/null && redis-cli rpush {queue} {numbers}'
        try:
            return int(self._run(mq_command).strip().splitlines()[-1])
        except (ValueError, IndexError):
            return None

    def set_messagequeue_values(self, values: dict) -> None:
        """
        Set several Redis keys to string values in one exec (``MSET``).

        Values are single-quoted for the shell. If the
        reply is not ``OK``, every key is set on its own instead, as before.

        :param values: Redis key to value (str; a dict is stored as JSON).
        :raises RuntimeError: There is no Redis pod.
        """
        if not values:
            return
        values = {key: (json.dumps(value) if isinstance(value, dict) else str(value))
                  for key, value in values.items()}

        def quoted(value: str) -> str:
            return "'" + value.replace("'", "'\\''") + "'"

        pod_messagequeue = self._messagequeue_pod()
        if not pod_messagequeue:
            raise RuntimeError(f"No message queue pod to store {', '.join(values)} in")
        pairs = ' '.join(f"{key} {quoted(value)}" for key, value in values.items())
        _, stdout, _ = self._cluster.exec.execute_command_in_pod_api(command=f"redis-cli mset {pairs}", pod=pod_messagequeue)
        if str(stdout).strip() == 'OK':
            return
        console.warning(f"set_messagequeue_values: MSET of {len(values)} keys not confirmed ({str(stdout).strip()!r}), setting them one by one")
        for key, value in values.items():
            self._cluster.exec.execute_command_in_pod(command=f"redis-cli set {key} {quoted(value)}", pod=pod_messagequeue)

    def fill_messagequeue(self, queue: str, length: int) -> None:
        """
        Replace a message queue's contents with the chunk numbers ``1..length``.

        Each parallel job pod pops one number to learn which chunk it owns, so
        the queue must hold exactly ``length`` items. ``refill_messagequeue``
        clears and fills the queue in one exec and swallows a failed exec
        (reports ``None``), so a dropped cluster connection would otherwise
        leave the queue short and one pod without a chunk. A wrong final
        length is therefore retried from a cleared queue, up to
        :data:`MESSAGEQUEUE_FILL_MAX_ATTEMPTS` times.

        :param queue: Redis key (queue name).
        :param length: Number of chunk numbers to push.
        :raises RuntimeError: If the queue never reaches ``length`` items.
        """
        pushed_length = None
        for attempt in range(1, MESSAGEQUEUE_FILL_MAX_ATTEMPTS + 1):
            pushed_length = self.refill_messagequeue(queue=queue, length=length)
            if pushed_length == length:
                return
            if attempt < MESSAGEQUEUE_FILL_MAX_ATTEMPTS:
                console.warning(f"fill_messagequeue: queue {queue} has length {pushed_length} "
                                f"after pushing {length} entries (attempt "
                                f"{attempt}/{MESSAGEQUEUE_FILL_MAX_ATTEMPTS}), retrying in "
                                f"{MESSAGEQUEUE_FILL_RETRY_SECONDS}s ...")
                self._cluster.wait(MESSAGEQUEUE_FILL_RETRY_SECONDS)
        raise RuntimeError(
            f"Chunk-assignment queue {queue} has length {pushed_length} after "
            f"pushing {length} entries in {MESSAGEQUEUE_FILL_MAX_ATTEMPTS} attempts; "
            f"refusing to start its job, as its pods would race on a corrupted "
            f"chunk assignment."
        )

    def set_pod_counter(self, queue, value=0):
        """
        Set a Redis key to an integer value (used as a pod-count synchronisation counter).

        The pods of a job wait for this counter, so a write that is not
        confirmed is repeated, up to :data:`MESSAGEQUEUE_FILL_MAX_ATTEMPTS` times.

        :param queue: Redis key to set.
        :param value: Integer value to assign.  Defaults to ``0``.
        :raises RuntimeError: The write was never confirmed.
        """
        reply = ''
        for attempt in range(1, MESSAGEQUEUE_FILL_MAX_ATTEMPTS + 1):
            # setting the same value again is harmless, so the API path may repeat it
            reply = self._run(f'redis-cli set {queue} {value} ').strip()
            if reply == 'OK':
                return
            if attempt < MESSAGEQUEUE_FILL_MAX_ATTEMPTS:
                console.warning(f"set_pod_counter: {queue} not confirmed ({reply!r}, attempt {attempt}/"
                                f"{MESSAGEQUEUE_FILL_MAX_ATTEMPTS}), retrying in {MESSAGEQUEUE_FILL_RETRY_SECONDS}s ...")
                self._cluster.wait(MESSAGEQUEUE_FILL_RETRY_SECONDS)
        raise RuntimeError(
            f"Pod counter {queue} could not be set to {value} in {MESSAGEQUEUE_FILL_MAX_ATTEMPTS} attempts "
            f"({reply!r}); the pods would wait for it")

    def get_pod_counter(self, queue: str) -> int | None:
        """
        Read a pod-count synchronisation counter from Redis.

        :param queue: Redis key to read.
        :return: Current counter value, or ``None`` if the key is missing or
            the reply could not be read.
        :rtype: int or None
        """
        try:
            return int(self._run(f'redis-cli get {queue} ').strip())
        except ValueError:
            return None
