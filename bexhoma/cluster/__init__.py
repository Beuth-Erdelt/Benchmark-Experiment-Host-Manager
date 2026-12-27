"""
Components of the cluster object (:class:`bexhoma.clusters.Kubernetes`).

- :mod:`.api`: reads through the Kubernetes API, kubectl as fallback (``cluster.api``)
- :mod:`.archive`: descriptions, logs and manifests in the result folder (``cluster.archive``)
- :mod:`.queue`: chunk queues and pod counters in Redis (``cluster.queue``)
- :mod:`.jobs`: jobs of the experiments: status, pods, deletion (``cluster.jobs``)
- :mod:`.components`: dashboard, message queue, monitoring, directories, stopping
  the parts of an experiment (``cluster.components``)
- :mod:`.exec`: kubectl, commands in pods, uploads and downloads, descriptions,
  port forwards (``cluster.exec``)
- :mod:`.object_storage`: bucket claims, S3 operations in the dashboard pod
  (``cluster.object_storage``)
- :mod:`.process`: kubectl as a local process: start, timeouts, an unreachable cluster

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
