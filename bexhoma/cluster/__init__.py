"""
Components of the cluster object (:class:`bexhoma.clusters.Kubernetes`).

- :mod:`.archive`: descriptions, logs and manifests in the result folder (``cluster.archive``)
- :mod:`.queue`: chunk queues and pod counters in Redis (``cluster.queue``)
- :mod:`.jobs`: jobs of the experiments: status, pods, deletion (``cluster.jobs``)
- :mod:`.components`: dashboard, message queue, monitoring, directories, stopping
  the parts of an experiment (``cluster.components``)

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
