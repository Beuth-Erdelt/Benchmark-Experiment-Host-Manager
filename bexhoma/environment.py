"""
Generate ``environment.yml`` — a curated, machine-readable descriptor of the
concrete Kubernetes cluster a ``catalog.yaml``/``experiment.yml`` pair would
run against (see ``dev/Design-Catalog-Contract.md``).

This is the read-only half of that contract: nodes (with curated labels,
their static allocatable/capacity resources, and how much of that is
actually free right now, cluster-wide), storage classes, a
namespace/cluster resource-limit summary relevant to validating a resolved
experiment before it is run, and the cluster-wide hardware metrics that can
be monitored. It deliberately does not dump the raw
Kubernetes API response — only the subset of node/storage-class/limit data
that matters for placing and sizing a benchmarking experiment.

Nodes carrying any taint are excluded from ``nodes:`` entirely rather than
listed with a caveat: bexhoma's placement mechanism (``-rnn``/``-rnl``/
``-rnb``/``-rnp`` node pinning, ``-rct``/``-rgt`` label selectors — see
``bexhoma/cli_args.py``) is ``nodeSelector``-only, with no toleration
mechanism anywhere in the codebase, so a tainted node is not schedulable by
any bexhoma-managed pod today regardless of label match. Excluded nodes are
still surfaced, under ``excluded_nodes:``, so their absence from ``nodes:``
is auditable rather than silent.

The hardware-baseline step (running sysbench cpu/memory per node, fio
against each node's own container-local scratch space, and an optional
sockperf network test between nodes) is opt-in via ``-xhw`` on the CLI, or
:func:`bexhoma.benchmarks.hardware.baseline.run_hardware_baseline` directly. Unlike the
collectors above it is cluster-mutating (it deploys and tears down a short
benchmark sweep), so it stays off by default.

Free capacity is read from the cluster's Prometheus (kube-state-metrics)
when ``cluster.config`` names one, queried from inside the dashboard pod
since Prometheus is only reachable in-cluster; that needs no cluster-wide
pod RBAC. Otherwise it falls back to listing pods through the Kubernetes
API. Which source was used is recorded as ``occupancy_source``.

An existing file can be refreshed section by section
(:func:`refresh_environment`, ``--refresh`` on the CLI): sections that are not
named are carried over unchanged, with their own ``collected_at``. This keeps
a minutes-long hardware baseline across refreshes of the cheap sections.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import datetime
import json
import math
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass, field, fields
from typing import Any, Optional

import kubernetes.client as kubernetes_client
import kubernetes.config as kubernetes_config
import yaml
from kubernetes.client.rest import ApiException
from kubernetes.stream import stream as kubernetes_stream

from bexhoma import ceph_storage, console
from bexhoma.spec import metrics_source_sha256, parse_memory_quantity

#: Bump whenever environment.yml's top-level shape (nodes/occupancy_source/
#: excluded_nodes/storage_classes/resource_limits/monitoring) changes -- this is the file's own
#: source of truth, embedded directly at generation time, so unlike
#: contract_catalog.yml/contract_result.yml there is no separate contract
#: doc to drift out of sync with.
ENVIRONMENT_CONTRACT_VERSION = "1.6.0"

#: Sections of environment.yml, in collection order. Each has its own entry in
#: the top-level ``collected_at`` and can be refreshed on its own.
#: ``nodes`` covers ``nodes``/``excluded_nodes``; ``occupancy`` each node's
#: ``free``/``requested``/``limits_pct`` and ``occupancy_source``; ``limits``
#: is ``resource_limits``; ``current_load`` each node's ``current_load``;
#: ``baseline`` the ``-xhw`` sweep results.
SECTIONS = ("nodes", "occupancy", "storage_classes", "limits", "monitoring", "current_load", "baseline")

#: Sections a plain ``bexhoma environment create`` collects; ``current_load``
#: and ``baseline`` are only collected when asked for.
DEFAULT_SECTIONS = ("nodes", "occupancy", "storage_classes", "limits", "monitoring")

#: Sections derived from another one: ``resource_limits`` holds the node count
#: and the largest allocatable and free node, so it is refreshed with them.
_IMPLIED_SECTIONS = {"nodes": ("limits",), "occupancy": ("limits",)}

#: Values of ``monitoring.collector``: which collector serves the cluster-wide
#: metrics. bexhoma installs its own cAdvisor daemonset when the Prometheus at
#: ``service_monitoring`` does not answer (``cluster.components.start_monitoring_cluster()``).
COLLECTOR_CLUSTER = "cluster_prometheus"
COLLECTOR_BEXHOMA = "bexhoma_cadvisor"
COLLECTOR_UNKNOWN = "unknown"

#: Manifest of bexhoma's own cAdvisor daemonset, relative to the cluster's yamlfolder.
_OWN_COLLECTOR_MANIFEST = "daemonsettemplate-monitoring.yml"

#: Series each cAdvisor metric group (``--disable_metrics`` names) provides, by
#: name prefix (cAdvisor v0.47 ``metrics/prometheus.go``). ``diskIO``
#: (``container_fs_reads_bytes_total`` etc.) is a group of its own, apart from ``disk``.
_CADVISOR_GROUP_PREFIXES = {
    "disk": ("container_fs_usage_bytes", "container_fs_limit_bytes", "container_fs_inodes_"),
    "network": ("container_network_",),
    "tcp": ("container_network_tcp_usage_total", "container_network_tcp6_usage_total"),
    "advtcp": ("container_network_advance_tcp_stats_total",),
    "udp": ("container_network_udp_usage_total", "container_network_udp6_usage_total"),
    "sched": ("container_cpu_schedstat_",),
    "process": ("container_processes", "container_threads", "container_sockets",
                "container_file_descriptors", "container_ulimits_soft"),
    "hugetlb": ("container_hugetlb_",),
}

#: Window of the rate() in the current_load CPU query.
_CURRENT_LOAD_WINDOW = "5m"

#: node-exporter series joined to the node name through ``node_uname_info``.
_PROMQL_NODENAME = "max by (instance, nodename) (node_uname_info)"

#: RBAC users on a shared cluster are commonly granted node/storage-class
#: read but not cluster-scoped pod listing (that would reveal every other
#: user's workloads) — a 403 here is an expected permissions gap, not a
#: broken connection, so it degrades free-capacity accounting rather than
#: aborting the whole run.
_HTTP_FORBIDDEN = 403

#: Page size for the cluster-wide pod listing in collect_node_usage(). Keeps
#: each individual response small enough to survive an intermediate proxy
#: that has been observed to drop a single, unpaginated response of this kind
#: partway through on a cluster with many pods.
_PAGE_SIZE = 500

#: Values of ``occupancy_source``: where each node's free/requested/limits_pct came from.
OCCUPANCY_PROMETHEUS = "prometheus"
OCCUPANCY_KUBERNETES_API = "kubernetes_api"
OCCUPANCY_UNAVAILABLE = "unavailable"

#: Per-query cap for a Prometheus request issued from the dashboard pod.
_PROMETHEUS_TIMEOUT_SECONDS = 20

#: Pods that hold their resources: scheduled (Running) or about to start
#: (Pending). Deduplicated per pod, so an HA Prometheus pair or two
#: kube-state-metrics replicas do not count a pod twice.
_PROMQL_ACTIVE_PODS = 'max by (namespace, pod) (kube_pod_status_phase{phase=~"Pending|Running"} == 1)'

#: Hardware metrics bexhoma itself reads: the CPU/RAM summary table
#: (``experiments/base.py`` ``show_summary_monitoring_table``) and, for
#: ``total_cpu_util_s``, the result contract's ``monitoring_component_cpu_nonzero``
#: check. They must stay active whenever monitoring is on.
REQUIRED_HARDWARE_METRICS = frozenset({
    "total_cpu_util_s", "total_cpu_util", "total_cpu_memory", "total_cpu_memory_cached",
})

#: A series selector in a ``cluster.config`` query template: a name followed by
#: its (format-escaped) label block.
_SERIES_SELECTOR = re.compile(r"([A-Za-z_:][A-Za-z0-9_:]*)\s*\{")

__all__ = [
    "query_prometheus",
    "ENVIRONMENT_CONTRACT_VERSION",
    "EnvironmentError",
    "NodeInfo",
    "StorageClassInfo",
    "collect_nodes",
    "collect_node_usage",
    "collect_node_usage_prometheus",
    "collect_monitoring_metrics",
    "collect_current_load",
    "REQUIRED_HARDWARE_METRICS",
    "SECTIONS",
    "DEFAULT_SECTIONS",
    "COLLECTOR_CLUSTER",
    "COLLECTOR_BEXHOMA",
    "COLLECTOR_UNKNOWN",
    "collect_storage_classes",
    "apply_ceph_metrics_support",
    "collect_resource_limits",
    "parse_sections",
    "parse_baseline_parts",
    "build_environment",
    "refresh_environment",
    "apply_hardware_baseline",
    "load_environment_yml",
    "write_environment_yml",
    "main",
]

#: Node labels curated as benchmarking-relevant; every other label Kubernetes
#: attaches (bookkeeping, CNI, cloud-provider internals) is dropped. Includes
#: standard topology/arch labels plus the bexhoma-specific labels already
#: load-bearing for placement today: ``cpu``/``gpu`` (matched by
#: ``-rct``/``-rgt``, see ``configurations/lifecycle.py``'s ``nodeSelector``
#: construction) and ``type``/``alpha.eksctl.io/nodegroup-name`` (AWS
#: nodegroup selection, see ``clusters.py``'s ``AWS.get_nodes()``).
_RELEVANT_NODE_LABEL_KEYS = (
    "kubernetes.io/hostname",
    "kubernetes.io/arch",
    "node.kubernetes.io/instance-type",
    "topology.kubernetes.io/zone",
    "topology.kubernetes.io/region",
    "cpu",
    "gpu",
    "type",
    "alpha.eksctl.io/nodegroup-name",
)

#: Resource-quantity keys curated from node capacity/allocatable maps.
_RELEVANT_NODE_RESOURCE_PREFIXES = ("cpu", "memory", "ephemeral-storage", "hugepages-")
_EXTENDED_GPU_RESOURCE_SUFFIX = "gpu"


# shadows the built-in alias of OSError; a public name, so it is kept (see CONTRIBUTING, Code style)
class EnvironmentError(Exception):  # noqa: A001 - public name bexhoma.environment.EnvironmentError (kept, #960)
    """Raised when the live cluster cannot be inspected (e.g. unreachable)."""


@dataclass
class NodeInfo:
    """A single benchmarking-relevant node, curated from a ``V1Node``.

    :ivar name: Node name.
    :ivar labels: Curated label subset (see :data:`_RELEVANT_NODE_LABEL_KEYS`).
    :ivar capacity: Raw Kubernetes quantity strings from ``status.capacity``.
    :ivar allocatable: Raw Kubernetes quantity strings from ``status.allocatable``.
    :ivar os_image: ``status.node_info.os_image``.
    :ivar kernel_version: ``status.node_info.kernel_version``.
    :ivar container_runtime_version: ``status.node_info.container_runtime_version``.
    :ivar architecture: ``status.node_info.architecture``.
    :ivar free: ``allocatable`` minus the summed resource *requests* of every
        non-terminal pod currently scheduled on this node, cluster-wide (not
        just bexhoma's own pods) — populated by :func:`collect_node_usage`,
        empty until then. This is "room right now", distinct from
        ``allocatable``, which is a static per-node total that ignores
        whatever is already running.
    :ivar requested: Summed resource requests of those same pods, as
        Kubernetes quantity strings -- populated alongside ``free``.
    :ivar limits_pct: Summed resource limits of those pods as a percentage
        of ``allocatable`` (rounded); above 100 the node is overcommitted and
        a pod can be squeezed even when ``free`` leaves room.
    :ivar hardware_baseline: This node's own CPU/RAM (sysbench) and
        container-local disk I/O (fio) results, keyed ``"cpu_mem"``/``"fio"``
        — populated by the opt-in ``-xhw`` sweep
        (:func:`bexhoma.benchmarks.hardware.baseline.run_hardware_baseline`), empty
        otherwise. Node-to-node network results are not per-node; see the
        top-level ``network_matrix`` key :func:`build_environment` returns.
    :ivar current_load: What the node is actually doing, from node-exporter
        (``cpu_busy_pct``, ``memory_used``, ``collected_at``, ``source``,
        ``window``) -- populated by :func:`collect_current_load` only when
        asked for, empty (and left out of the file) otherwise. Unlike ``free``,
        which comes from requests, it shows load from pods that request little.
        A snapshot: it changes between collection and a run.
    """
    name: str
    labels: dict[str, str] = field(default_factory=dict)
    capacity: dict[str, str] = field(default_factory=dict)
    allocatable: dict[str, str] = field(default_factory=dict)
    os_image: str = ""
    kernel_version: str = ""
    container_runtime_version: str = ""
    architecture: str = ""
    free: dict[str, str] = field(default_factory=dict)
    requested: dict[str, str] = field(default_factory=dict)
    limits_pct: dict[str, int] = field(default_factory=dict)
    hardware_baseline: dict[str, Any] = field(default_factory=dict)
    current_load: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, entry: dict[str, Any]) -> "NodeInfo":
        """Rebuild a node from its ``environment.yml`` entry, ignoring unknown keys.

        :param entry: One item of ``environment.yml``'s ``nodes``.
        :return: The node.
        :rtype: NodeInfo
        """
        known = {item.name for item in fields(cls)}
        return cls(**{key: value for key, value in entry.items() if key in known})

    def to_dict(self) -> dict[str, Any]:
        """Return the node's ``environment.yml`` entry; an empty ``current_load`` is left out.

        :return: The entry.
        :rtype: dict[str, Any]
        """
        entry = dict(vars(self))
        if not entry["current_load"]:
            del entry["current_load"]
        return entry

    @classmethod
    def from_v1node(cls, node: Any) -> "NodeInfo":
        """Curate a ``kubernetes.client.V1Node`` into a :class:`NodeInfo`.

        Pure function — no Kubernetes API access — so it can be exercised
        against hand-built ``V1Node`` objects without a live cluster.

        :param node: A ``kubernetes.client.V1Node`` (or equivalent duck type).
        :return: The curated node.
        :rtype: NodeInfo
        """
        all_labels = node.metadata.labels or {}
        node_info = node.status.node_info
        return cls(
            name=node.metadata.name,
            labels={key: all_labels[key] for key in _RELEVANT_NODE_LABEL_KEYS if key in all_labels},
            capacity=_curate_resource_quantities(node.status.capacity or {}),
            allocatable=_curate_resource_quantities(node.status.allocatable or {}),
            os_image=node_info.os_image,
            kernel_version=node_info.kernel_version,
            container_runtime_version=node_info.container_runtime_version,
            architecture=node_info.architecture,
        )


@dataclass
class StorageClassInfo:
    """A Kubernetes ``StorageClass``, cross-referenced against a cluster's
    bexhoma-friendly storage-class aliases (``cluster.storage_classes``).

    :ivar name: Real Kubernetes ``StorageClass`` name.
    :ivar alias: The bexhoma-friendly alias (e.g. ``ssd``) mapping to this
        StorageClass, or ``None`` if it isn't one of the cluster's declared
        aliases.
    :ivar usable: Whether bexhoma may put a SUT volume on this class: only
        classes declared in the cluster config (``cluster.storage_classes``)
        pass ``-rst``. The cluster may list others that are legacy or not
        meant for benchmarking.
    :ivar provisioner: Volume provisioner.
    :ivar parameters: Provisioner-specific parameters.
    :ivar reclaim_policy: Reclaim policy (e.g. ``Delete``, ``Retain``).
    :ivar volume_binding_mode: Volume binding mode.
    :ivar ceph: For a Ceph CSI class, ``{pool, kind}`` (``kind`` is ``rbd`` or
        ``cephfs``), plus ``pool_metrics``/``volume_metrics`` once
        :func:`apply_ceph_metrics_support` could ask Prometheus: whether the
        Ceph monitoring metrics (``needs: ceph_pool``/``ceph_volume``) can be
        collected for a SUT volume on this class. ``None`` for other classes.
    """
    name: str
    alias: Optional[str] = None
    usable: bool = False
    provisioner: str = ""
    parameters: dict[str, str] = field(default_factory=dict)
    reclaim_policy: str = ""
    volume_binding_mode: str = ""
    ceph: Optional[dict[str, Any]] = None

    @classmethod
    def from_v1storageclass(cls, storage_class: Any, aliases: dict[str, str]) -> "StorageClassInfo":
        """Curate a ``kubernetes.client.V1StorageClass`` into a :class:`StorageClassInfo`.

        Pure function — no Kubernetes API access.

        :param storage_class: A ``kubernetes.client.V1StorageClass`` (or equivalent duck type).
        :param aliases: Mapping of real StorageClass name to bexhoma-friendly alias.
        :return: The curated storage class.
        :rtype: StorageClassInfo
        """
        name = storage_class.metadata.name
        pool, kind = ceph_storage.ceph_pool_of(storage_class.provisioner or "", storage_class.parameters)
        return cls(
            name=name,
            alias=aliases.get(name),
            usable=name in aliases,
            provisioner=storage_class.provisioner or "",
            parameters=storage_class.parameters or {},
            reclaim_policy=storage_class.reclaim_policy or "",
            volume_binding_mode=storage_class.volume_binding_mode or "",
            ceph={"pool": pool, "kind": kind} if pool else None,
        )


def _now() -> str:
    """Return the current UTC time as an ISO 8601 string, as ``collected_at`` stores it.

    :return: Timestamp.
    :rtype: str
    """
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _progress(step: str, message: str) -> None:
    """Print one progress line in bexhoma's ``{step:30s}: message`` console style.

    :param step: What is being collected, e.g. ``"Nodes"``.
    :param message: What is happening or was found.
    """
    console.info(f"{step:30s}: {message}")


def _curate_resource_quantities(quantities: dict[str, str]) -> dict[str, str]:
    """Keep only benchmarking-relevant resource-quantity keys, as raw strings.

    :param quantities: A node's ``status.capacity`` or ``status.allocatable`` map.
    :return: The curated subset, values left as the original Kubernetes quantity strings.
    :rtype: dict[str, str]
    """
    return {
        key: value
        for key, value in quantities.items()
        if key.startswith(_RELEVANT_NODE_RESOURCE_PREFIXES) or key.endswith(_EXTENDED_GPU_RESOURCE_SUFFIX)
    }


def _node_taints(node: Any) -> list[dict[str, str]]:
    """Return a node's taints as plain dicts.

    :param node: A ``kubernetes.client.V1Node``.
    :return: List of ``{key, value, effect}`` dicts.
    :rtype: list[dict[str, str]]
    """
    taints = node.spec.taints or []
    return [{"key": taint.key, "value": taint.value or "", "effect": taint.effect} for taint in taints]


def _cpu_quantity_to_millicores(value: str) -> int:
    """Parse a Kubernetes CPU quantity (``"16"``, ``"16000m"``) into millicores.

    :param value: A CPU quantity string.
    :return: Millicores.
    :rtype: int
    """
    text = str(value).strip()
    if text.endswith("m"):
        return int(text[:-1])
    return int(float(text) * 1000)


#: Resource-name suffixes/prefixes whose quantities are memory-shaped
#: (Ki/Mi/Gi/... or a bare byte count), parsed via ``parse_memory_quantity``
#: rather than as a bare float — covers ``memory``, ``ephemeral-storage``,
#: and the oddly-named ``hugepages-1Gi``/``hugepages-2Mi`` resources (whose
#: size is baked into the key name; the quantity itself is still bytes).
_MEMORY_SHAPED_RESOURCE_MARKERS = ("storage", "hugepages")


def _quantity_to_number(resource_name: str, quantity: str) -> float:
    """Parse a Kubernetes resource quantity into a comparable numeric value.

    ``cpu`` is expressed in millicores, memory-shaped resources in bytes
    (both via existing parsers); anything else (e.g. ``nvidia.com/gpu``) is
    a bare count.

    :param resource_name: Resource key, e.g. ``"cpu"``, ``"memory"``, ``"nvidia.com/gpu"``.
    :param quantity: The quantity's raw Kubernetes string value.
    :return: A comparable/summable numeric value.
    :rtype: float
    """
    if resource_name == "cpu":
        return float(_cpu_quantity_to_millicores(quantity))
    if resource_name == "memory" or any(marker in resource_name for marker in _MEMORY_SHAPED_RESOURCE_MARKERS):
        return float(parse_memory_quantity(quantity))
    try:
        return float(quantity)
    except ValueError:
        return float(parse_memory_quantity(quantity))


def _format_quantity(resource_name: str, amount: float) -> str:
    """Format a numeric resource amount back into a Kubernetes quantity string.

    :param resource_name: Resource key, as passed to :func:`_quantity_to_number`.
    :param amount: Numeric amount, in the same unit :func:`_quantity_to_number` returned.
    :return: A valid Kubernetes quantity string (``"27000m"`` for cpu, a bare
        integer otherwise — a bare number is itself a valid quantity, meaning bytes
        for memory-shaped resources or a plain count for extended resources).
    :rtype: str
    """
    if resource_name == "cpu":
        return f"{int(round(amount))}m"
    return str(int(round(amount)))


def collect_nodes(cluster: Any) -> tuple[list[NodeInfo], list[dict[str, Any]]]:
    """Collect and curate every node in the cluster, splitting out tainted nodes.

    Deliberately does **not** call ``cluster.get_nodes()`` — that method
    always applies a ``label_selector='app=<appname>'`` filter, meant for
    picking out an AWS-style dedicated nodegroup that was explicitly labeled
    for this app. On a plain/on-prem cluster (no such nodegroup labeling)
    that filter matches nothing, silently returning zero nodes — the wrong
    result for a descriptor whose whole purpose is "what does the concrete
    cluster look like". This calls ``list_node()`` directly, unfiltered.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :return: ``(nodes, excluded_nodes)`` — curated schedulable nodes, and
        ``{name, taints}`` dicts for nodes excluded due to taints.
    :rtype: tuple[list[NodeInfo], list[dict[str, Any]]]
    :raises EnvironmentError: When the Node API can't be reached.
    """
    try:
        api_response = cluster.v1core.list_node()
    except Exception as error:
        raise EnvironmentError(f"could not list nodes: {error}") from error
    nodes: list[NodeInfo] = []
    excluded_nodes: list[dict[str, Any]] = []
    for node in api_response.items or []:
        taints = _node_taints(node)
        if taints:
            excluded_nodes.append({"name": node.metadata.name, "taints": taints})
        else:
            nodes.append(NodeInfo.from_v1node(node))
    return nodes, excluded_nodes


#: Pod phases whose containers no longer hold requested resources.
_TERMINAL_POD_PHASES = ("Succeeded", "Failed")


def _accumulate_pod_requests(pod_items: list[Any], kind: str = "requests") -> dict[str, dict[str, float]]:
    """Sum resource requests (or limits) of non-terminal, scheduled pods, grouped by node.

    Pure function — no Kubernetes API access — operating on already-fetched
    ``V1Pod`` items, so it can be exercised without a live cluster.

    :param pod_items: ``V1Pod`` objects, e.g. from ``list_pod_for_all_namespaces().items``.
    :param kind: ``"requests"`` or ``"limits"`` -- which container resource map to sum.
    :return: Mapping of node name to summed amounts, keyed by resource name
        (values in the units :func:`_quantity_to_number` returns).
    :rtype: dict[str, dict[str, float]]
    """
    requests_by_node: dict[str, dict[str, float]] = {}
    for pod in pod_items:
        if pod.status.phase in _TERMINAL_POD_PHASES or not pod.spec.node_name:
            continue
        node_requests = requests_by_node.setdefault(pod.spec.node_name, {})
        for pod_container in pod.spec.containers or []:
            requests = (pod_container.resources and getattr(pod_container.resources, kind)) or {}
            for resource_name, quantity in requests.items():
                node_requests[resource_name] = (
                    node_requests.get(resource_name, 0.0) + _quantity_to_number(resource_name, quantity)
                )
    return requests_by_node


def _compute_free_resources(allocatable: dict[str, str], used: dict[str, float]) -> dict[str, str]:
    """Compute per-resource free amounts: allocatable minus in-use, floored at zero.

    Pure function, only over the already-curated ``allocatable`` keys — a
    node offers "free" only for the resources it reports at all.

    :param allocatable: A node's curated ``allocatable`` map (see :data:`_RELEVANT_NODE_RESOURCE_PREFIXES`).
    :param used: Summed in-use amounts for the same node, as returned by :func:`_accumulate_pod_requests`.
    :return: Free amount per resource, formatted back into Kubernetes quantity strings.
    :rtype: dict[str, str]
    """
    return {
        resource_name: _format_quantity(
            resource_name,
            max(_quantity_to_number(resource_name, allocatable_value) - used.get(resource_name, 0.0), 0.0),
        )
        for resource_name, allocatable_value in allocatable.items()
    }


def _compute_limits_pct(allocatable: dict[str, str], limits: dict[str, float]) -> dict[str, int]:
    """Express summed limits as a rounded percentage of each allocatable resource.

    Pure function. Resources with zero allocatable are left out (no meaningful ratio).

    :param allocatable: A node's curated ``allocatable`` map.
    :param limits: Summed limits for the same node, in :func:`_quantity_to_number` units.
    :return: Percentage per resource.
    :rtype: dict[str, int]
    """
    percentages = {}
    for resource_name, allocatable_value in allocatable.items():
        total = _quantity_to_number(resource_name, allocatable_value)
        if total > 0:
            percentages[resource_name] = int(round(100 * limits.get(resource_name, 0.0) / total))
    return percentages


def _apply_node_usage(
    nodes: list[NodeInfo],
    requests_by_node: dict[str, dict[str, float]],
    limits_by_node: dict[str, dict[str, float]],
) -> None:
    """Set ``free``, ``requested`` and ``limits_pct`` on every node from summed amounts.

    Pure function shared by both occupancy sources, so they produce the same shape.

    :param nodes: Curated nodes, mutated in place.
    :param requests_by_node: Summed requests per node, in :func:`_quantity_to_number` units.
    :param limits_by_node: Summed limits per node, same units.
    """
    for node in nodes:
        requested = requests_by_node.get(node.name, {})
        node.free = _compute_free_resources(node.allocatable, requested)
        node.requested = {
            resource_name: _format_quantity(resource_name, requested.get(resource_name, 0.0))
            for resource_name in node.allocatable
        }
        node.limits_pct = _compute_limits_pct(node.allocatable, limits_by_node.get(node.name, {}))


def _kube_state_metrics_label(resource_name: str) -> str:
    """Return the ``resource`` label kube-state-metrics uses for a Kubernetes resource name.

    kube-state-metrics sanitizes resource names into Prometheus label values
    (``nvidia.com/gpu`` -> ``nvidia_com_gpu``, ``ephemeral-storage`` ->
    ``ephemeral_storage``).

    :param resource_name: Kubernetes resource key, e.g. ``"nvidia.com/gpu"``.
    :return: The sanitized label value.
    :rtype: str
    """
    return re.sub(r"[^a-zA-Z0-9_]", "_", resource_name)


def _prometheus_amounts_by_node(
    result: list[dict[str, Any]], nodes: list[NodeInfo],
) -> dict[str, dict[str, float]]:
    """Map a ``sum by (node, resource)`` Prometheus result onto the nodes' allocatable keys.

    Pure function. Series for nodes outside ``nodes`` (tainted, or a Pending
    pod without a node yet) and for resources a node does not report as
    allocatable are dropped. CPU comes in cores and is converted to
    millicores; every other resource is already in bytes or a plain count.

    :param result: ``data.result`` of an instant query.
    :param nodes: Curated nodes whose ``allocatable`` keys define the vocabulary.
    :return: Summed amounts per node, in :func:`_quantity_to_number` units.
    :rtype: dict[str, dict[str, float]]
    """
    keys_by_node = {
        node.name: {_kube_state_metrics_label(key): key for key in node.allocatable}
        for node in nodes
    }
    amounts_by_node: dict[str, dict[str, float]] = {}
    for series in result:
        labels = series.get("metric", {})
        resource_name = keys_by_node.get(labels.get("node"), {}).get(labels.get("resource"))
        if resource_name is None:
            continue
        amount = float(series["value"][1])
        if math.isnan(amount):
            continue
        if resource_name == "cpu":
            amount *= 1000
        node_amounts = amounts_by_node.setdefault(labels["node"], {})
        node_amounts[resource_name] = node_amounts.get(resource_name, 0.0) + amount
    return amounts_by_node


def _prometheus_url(cluster: Any) -> Optional[str]:
    """Return the cluster's Prometheus API base URL from ``cluster.config``, or ``None``.

    Formatted the same way as ``cluster.components.is_monitoring_healthy()``.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance.
    :return: URL ending in ``/api/v1/``, or ``None`` when no Prometheus is configured.
    :rtype: Optional[str]
    """
    monitor = cluster.config.get("credentials", {}).get("k8s", {}).get("monitor", {})
    if "service_monitoring" not in monitor:
        return None
    return monitor["service_monitoring"].format(namespace=cluster.namespace, service="monitoring")


def _query_prometheus(cluster: Any, pod: str, url: str, query: str) -> list[dict[str, Any]]:
    """Run an instant PromQL query from inside the dashboard pod.

    Prometheus is only reachable in-cluster, so the request goes through
    ``curl`` in the dashboard container. The command is passed as an argument
    list over the exec API -- no shell -- so PromQL quoting survives on every
    client OS.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param pod: Dashboard pod name.
    :param url: Prometheus API base URL, ending in ``/api/v1/``.
    :param query: PromQL expression.
    :return: ``data.result`` of the response.
    :rtype: list[dict[str, Any]]
    :raises EnvironmentError: When the response is not a successful Prometheus answer.
    """
    command = [
        "curl", "-sS", "--max-time", str(_PROMETHEUS_TIMEOUT_SECONDS),
        "-G", f"{url}query", "--data-urlencode", f"query={query}",
    ]
    # Read the raw stdout channel: with preloaded content the client
    # deserializes JSON output and returns its Python repr instead.
    client = kubernetes_stream(
        cluster.v1core.connect_get_namespaced_pod_exec, pod, cluster.namespace,
        container="dashboard", command=command,
        stderr=True, stdin=False, stdout=True, tty=False, _preload_content=False,
    )
    try:
        client.run_forever(timeout=_PROMETHEUS_TIMEOUT_SECONDS + 10)
        output = client.read_stdout() or ""
        errors = client.read_stderr() or ""
    finally:
        client.close()
    try:
        response = json.loads(output)
    except ValueError as error:
        raise EnvironmentError(f"Prometheus did not answer with JSON: {(errors or output)[:200]!r}") from error
    if response.get("status") != "success":
        raise EnvironmentError(f"Prometheus query failed: {response.get('error', response)}")
    return response["data"]["result"]


def query_prometheus(cluster: Any, query: str) -> list[dict[str, Any]]:
    """Run an instant PromQL query against the cluster's Prometheus, from the dashboard pod.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param query: PromQL expression.
    :return: ``data.result`` of the response.
    :rtype: list[dict[str, Any]]
    :raises EnvironmentError: When no Prometheus is configured, no dashboard pod
        runs, or the response is not a successful Prometheus answer.
    """
    url = _prometheus_url(cluster)
    if not url:
        raise EnvironmentError("no Prometheus in cluster.config")
    pod = cluster.components.get_dashboard_pod_name()
    if not pod:
        raise EnvironmentError("no dashboard pod to reach Prometheus from")
    return _query_prometheus(cluster, pod, url, query)


def collect_node_usage_prometheus(cluster: Any, nodes: list[NodeInfo]) -> bool:
    """Populate node occupancy from the cluster's Prometheus (kube-state-metrics).

    Needs no cluster-wide pod RBAC, unlike :func:`collect_node_usage`'s pod
    listing. Gives up (returns ``False``, nodes untouched) when no Prometheus
    is configured, no dashboard pod is running, kube-state-metrics is not
    scraped, or any query fails -- the caller then falls back.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param nodes: Curated, schedulable nodes (mutated in place).
    :return: ``True`` when every node's occupancy was set from Prometheus.
    :rtype: bool
    """
    url = _prometheus_url(cluster)
    if not url:
        _progress("Occupancy", "no Prometheus in cluster.config")
        return False
    pod = cluster.components.get_dashboard_pod_name()
    if not pod:
        console.warning("WARN: no dashboard pod to reach Prometheus from - falling back to the pod listing")
        return False
    _progress("Occupancy", f"querying Prometheus {url} from pod {pod}")
    try:
        # An empty answer means kube-state-metrics is not scraped, which would
        # otherwise read as "nothing requested anywhere".
        if not _query_prometheus(cluster, pod, url, "count(kube_node_status_allocatable)"):
            console.warning("WARN: Prometheus has no kube-state-metrics - falling back to the pod listing")
            return False
        amounts = {}
        for kind in ("requests", "limits"):
            query = (
                "sum by (node, resource) ("
                f"(max by (namespace, pod, container, node, resource) (kube_pod_container_resource_{kind}))"
                f" and on (namespace, pod) {_PROMQL_ACTIVE_PODS})"
            )
            amounts[kind] = _prometheus_amounts_by_node(_query_prometheus(cluster, pod, url, query), nodes)
    except Exception as error:
        console.warning(f"WARN: could not read occupancy from Prometheus ({error}) - falling back to the pod listing")
        return False
    _apply_node_usage(nodes, amounts["requests"], amounts["limits"])
    return True


def _hardware_metric_definitions(cluster: Any) -> dict[str, dict[str, Any]]:
    """Return ``cluster.config``'s cluster-wide (hardware) metric definitions.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance.
    :return: ``monitor.metrics`` as configured, empty when there is none.
    :rtype: dict[str, dict[str, Any]]
    """
    monitor = cluster.config.get("credentials", {}).get("k8s", {}).get("monitor", {})
    return monitor.get("metrics", {})


def _metric_series_names(query: str) -> list[str]:
    """Extract the Prometheus series names a ``cluster.config`` metric query selects.

    Pure function. Only selectors with a label block count (``name{{...}}`` in
    the ``str.format`` template), which every hardware query uses; function
    names are followed by ``(`` and so never match.

    :param query: A metric's ``query`` template.
    :return: Distinct series names in order of appearance.
    :rtype: list[str]
    """
    return list(dict.fromkeys(_SERIES_SELECTOR.findall(query)))


def _available_series(cluster: Any, series_names: list[str]) -> tuple[Optional[set[str]], str]:
    """Return which of ``series_names`` the cluster's Prometheus holds right now, and the collector.

    One query for all names. ``None`` means it could not be checked (no
    Prometheus, no dashboard pod, or the query failed), which is different
    from "checked and absent". The collector follows bexhoma's own choice at
    run time: a Prometheus that answers is used as is, otherwise bexhoma
    installs its own cAdvisor. Without a dashboard pod that cannot be told.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param series_names: Series names to look up.
    :return: The names present (or ``None`` when unchecked), and a ``COLLECTOR_*`` value.
    :rtype: tuple[Optional[set[str]], str]
    """
    url = _prometheus_url(cluster)
    if not url:
        return None, COLLECTOR_BEXHOMA
    pod = cluster.components.get_dashboard_pod_name()
    if not pod:
        return None, COLLECTOR_UNKNOWN
    pattern = "|".join(re.escape(name) for name in series_names) or "up"
    try:
        result = _query_prometheus(cluster, pod, url, f'count by (__name__) ({{__name__=~"{pattern}"}})')
    except Exception as error:
        console.warning(f"WARN: could not check metric availability in Prometheus ({error})")
        return None, COLLECTOR_BEXHOMA
    if not series_names:
        return None, COLLECTOR_CLUSTER
    return {series.get("metric", {}).get("__name__") for series in result}, COLLECTOR_CLUSTER


def _own_collector_disabled_groups(cluster: Any) -> list[str]:
    """Return the cAdvisor metric groups bexhoma's own collector is started without.

    Read from the ``--disable_metrics`` argument in its daemonset manifest, so
    the file stays the only place that sets them.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance.
    :return: Group names as cAdvisor spells them, e.g. ``["disk", "network"]``;
        empty when the manifest cannot be read.
    :rtype: list[str]
    """
    path = os.path.join(getattr(cluster, "yamlfolder", "k8s/"), _OWN_COLLECTOR_MANIFEST)
    try:
        with open(path, encoding="utf-8") as manifest_file:
            documents = list(yaml.safe_load_all(manifest_file))
    except (OSError, yaml.YAMLError):
        return []
    return _disabled_groups_from_manifest(documents)


def _disabled_groups_from_manifest(documents: list[Any]) -> list[str]:
    """Extract the ``--disable_metrics`` groups of the cAdvisor container from manifest documents.

    Pure function.

    :param documents: Parsed YAML documents of the daemonset manifest.
    :return: Group names, empty when there is no such argument.
    :rtype: list[str]
    """
    for document in documents:
        if not isinstance(document, dict) or document.get("kind") != "DaemonSet":
            continue
        containers = document.get("spec", {}).get("template", {}).get("spec", {}).get("containers", [])
        for container in containers:
            args = [str(arg) for arg in container.get("args") or []]
            for index, arg in enumerate(args):
                if arg.startswith("--disable_metrics="):
                    value = arg.split("=", 1)[1]
                elif arg == "--disable_metrics" and index + 1 < len(args):
                    value = args[index + 1]
                else:
                    continue
                return [group.strip() for group in value.split(",") if group.strip()]
    return []


def _own_collector_gaps(series_names: list[str], disabled_groups: list[str]) -> list[str]:
    """Return the disabled cAdvisor groups that ``series_names`` depend on.

    Pure function. bexhoma's own collector is a cAdvisor and nothing else, so
    a series that is not a cAdvisor ``container_*`` series (node-exporter,
    DCGM, Ceph) is never served by it either; that gap is reported as ``"not_cadvisor"``.

    :param series_names: Series a metric's query reads.
    :param disabled_groups: Groups the own collector is started without.
    :return: Group names (or ``"not_cadvisor"``) in order, empty when the own collector serves every series.
    :rtype: list[str]
    """
    gaps = []
    for name in series_names:
        if not name.startswith("container_"):
            gaps.append("not_cadvisor")
            continue
        for group in disabled_groups:
            if name.startswith(_CADVISOR_GROUP_PREFIXES.get(group, ())):
                gaps.append(group)
    return list(dict.fromkeys(gaps))


def collect_monitoring_metrics(cluster: Any) -> dict[str, Any]:
    """Describe the cluster-wide hardware metrics bexhoma can collect on this cluster.

    Read from ``cluster.config``'s ``monitor.metrics``. Application metrics
    are not listed: they depend on a system's exporter, not on the cluster,
    and belong to the catalog. ``available`` says whether every series a
    metric's query reads exists in Prometheus at generation time; it is left
    out when that could not be checked. ``collector`` says who would serve the
    metrics at run time; with bexhoma's own cAdvisor, a metric that collector
    cannot serve is ``available: false`` with ``unavailable_reason`` naming
    the missing cAdvisor groups, even when Prometheus could not be asked.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :return: The ``monitoring`` section of ``environment.yml``.
    :rtype: dict[str, Any]
    """
    definitions = _hardware_metric_definitions(cluster)
    series_by_metric = {
        key: _metric_series_names(str(definition.get("query", "")))
        for key, definition in definitions.items()
    }
    available, collector = _available_series(
        cluster, list(dict.fromkeys(name for names in series_by_metric.values() for name in names))
    )
    disabled_groups = _own_collector_disabled_groups(cluster) if collector == COLLECTOR_BEXHOMA else []
    hardware = {}
    for key, definition in definitions.items():
        entry = {
            "title": definition.get("title", key),
            "kind": definition.get("metric", ""),
            "active": bool(definition.get("active", True)),
            "required": key in REQUIRED_HARDWARE_METRICS,
        }
        needs = definition.get("needs") or ceph_storage.metric_needs(str(definition.get("query", "")))
        if needs:
            entry["needs"] = needs
        if available is not None and series_by_metric[key]:
            entry["available"] = all(name in available for name in series_by_metric[key])
        if collector == COLLECTOR_BEXHOMA and series_by_metric[key]:
            gaps = _own_collector_gaps(series_by_metric[key], disabled_groups)
            if gaps:
                entry["available"] = False
                entry["unavailable_reason"] = f"bexhoma's own cAdvisor does not report: {', '.join(gaps)}"
        hardware[key] = entry
    return {
        "source_sha256": metrics_source_sha256(definitions),
        "availability_checked": available is not None,
        "collector": collector,
        "hardware": hardware,
    }


def _current_load_queries() -> dict[str, str]:
    """Return the node-exporter PromQL queries behind ``current_load``, by field.

    Each is joined to the node name through ``node_uname_info`` and
    deduplicated per node, so redundant Prometheus or node-exporter
    instances count once.

    :return: ``{"cpu_busy_pct": ..., "memory_used": ...}``.
    :rtype: dict[str, str]
    """
    cpu_idle = (
        f'avg by (nodename) (rate(node_cpu_seconds_total{{mode="idle"}}[{_CURRENT_LOAD_WINDOW}])'
        f" * on (instance) group_left (nodename) {_PROMQL_NODENAME})"
    )
    memory_used = (
        "max by (nodename) ((node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes)"
        f" * on (instance) group_left (nodename) {_PROMQL_NODENAME})"
    )
    return {"cpu_busy_pct": f"100 * (1 - {cpu_idle})", "memory_used": memory_used}


def _current_load_by_node(
    results: dict[str, list[dict[str, Any]]], nodes: list[NodeInfo], collected_at: str,
) -> dict[str, dict[str, Any]]:
    """Map node-exporter query results onto the nodes, as ``current_load`` entries.

    Pure function. A series matches a node by ``nodename`` against the node
    name or its ``kubernetes.io/hostname`` label. Nodes without any series
    are left out; NaN values are dropped.

    :param results: ``data.result`` per field of :func:`_current_load_queries`.
    :param nodes: Curated nodes.
    :param collected_at: ISO timestamp of the queries.
    :return: Node name to its ``current_load`` entry.
    :rtype: dict[str, dict[str, Any]]
    """
    name_by_host = {}
    for node in nodes:
        name_by_host[node.name] = node.name
        hostname = node.labels.get("kubernetes.io/hostname")
        if hostname:
            name_by_host.setdefault(hostname, node.name)
    values: dict[str, dict[str, float]] = {}
    for field_name, result in results.items():
        for series in result:
            node_name = name_by_host.get(series.get("metric", {}).get("nodename"))
            if node_name is None:
                continue
            amount = float(series["value"][1])
            if math.isnan(amount):
                continue
            values.setdefault(node_name, {})[field_name] = amount
    load = {}
    for node_name, node_values in values.items():
        entry: dict[str, Any] = {}
        if "cpu_busy_pct" in node_values:
            entry["cpu_busy_pct"] = round(node_values["cpu_busy_pct"], 1)
        if "memory_used" in node_values:
            entry["memory_used"] = _format_quantity("memory", node_values["memory_used"])
        entry.update({"collected_at": collected_at, "source": "prometheus", "window": _CURRENT_LOAD_WINDOW})
        load[node_name] = entry
    return load


def collect_current_load(cluster: Any, nodes: list[NodeInfo]) -> bool:
    """Populate each node's :attr:`NodeInfo.current_load` from node-exporter in the cluster's Prometheus.

    Takes the same route as the occupancy queries. Leaves the nodes untouched
    when Prometheus cannot be asked; a node node-exporter does not report
    gets no entry.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param nodes: Curated, schedulable nodes (mutated in place).
    :return: ``True`` when Prometheus answered.
    :rtype: bool
    """
    url = _prometheus_url(cluster)
    pod = cluster.components.get_dashboard_pod_name() if url else ""
    if not (url and pod):
        console.warning("WARN: current load needs the cluster's Prometheus and a dashboard pod - not collected")
        return False
    collected_at = _now()
    try:
        results = {
            field_name: _query_prometheus(cluster, pod, url, query)
            for field_name, query in _current_load_queries().items()
        }
    except Exception as error:
        console.warning(f"WARN: could not read the current load from Prometheus ({error})")
        return False
    load = _current_load_by_node(results, nodes, collected_at)
    for node in nodes:
        node.current_load = load.get(node.name, {})
    missing = [node.name for node in nodes if node.name not in load]
    if missing:
        console.warning(f"WARN: node-exporter reports no load for {', '.join(missing)}")
    return True


def collect_node_usage(cluster: Any, nodes: list[NodeInfo]) -> str:
    """Populate each node's :attr:`NodeInfo.free` — allocatable minus in-use, cluster-wide.

    Tries :func:`collect_node_usage_prometheus` first and only lists pods
    through the Kubernetes API when that is not possible.

    Cluster-wide, not scoped to bexhoma's own pods: "free right now" needs to
    account for every workload competing for the same nodes, not just ones
    this tool launched. This requires listing pods across every namespace,
    which most users on a shared cluster are deliberately *not* granted (it
    would reveal other users' workloads) — a 403 here is treated as "can't
    compute this", not a fatal error: it prints a warning and leaves every
    node's ``free`` at its dataclass default (``{}``), so the rest of
    ``environment.yml`` (nodes, storage classes, static resource ceilings)
    is still produced.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param nodes: Curated, schedulable nodes (mutated in place), as returned by :func:`collect_nodes`.
    :return: The ``occupancy_source`` that was used (``OCCUPANCY_*``).
    :rtype: str
    :raises EnvironmentError: When the Pod API can't be reached for a reason other than permissions.
    """
    if collect_node_usage_prometheus(cluster, nodes):
        return OCCUPANCY_PROMETHEUS
    _progress("Occupancy", "listing pods cluster-wide through the Kubernetes API")
    # Paginated rather than one list_pod_for_all_namespaces() call: on a large,
    # busy cluster that single response can run into the hundreds of MB, and an
    # intermediate proxy between here and the API server has been observed to
    # cut the connection partway through such a response (IncompleteRead) well
    # before any client-side timeout. Pages of _PAGE_SIZE stay well under
    # whatever that limit is, at the cost of one extra round trip per page.
    pod_items: list[Any] = []
    continue_token: str | None = None
    try:
        while True:
            page = cluster.v1core.list_pod_for_all_namespaces(
                limit=_PAGE_SIZE, _continue=continue_token
            )
            pod_items.extend(page.items or [])
            continue_token = page.metadata._continue if page.metadata else None
            if not continue_token:
                break
    except ApiException as error:
        if error.status == _HTTP_FORBIDDEN:
            console.warning(
                "WARN: no permission to list pods cluster-wide "
                "(need cluster-scoped 'pods' list access) - skipping free-capacity "
                "accounting; every node's 'free' will stay empty"
            )
            return OCCUPANCY_UNAVAILABLE
        raise EnvironmentError(f"could not list pods for resource-usage accounting: {error}") from error
    except Exception as error:
        raise EnvironmentError(f"could not list pods for resource-usage accounting: {error}") from error
    _apply_node_usage(
        nodes, _accumulate_pod_requests(pod_items), _accumulate_pod_requests(pod_items, "limits")
    )
    return OCCUPANCY_KUBERNETES_API


def collect_storage_classes(cluster: Any) -> list[StorageClassInfo]:
    """Collect all Kubernetes ``StorageClass`` objects, cross-referenced against
    ``cluster.storage_classes``.

    Constructs its own ``StorageV1Api`` client, following the same
    ``kubernetes_config.new_client_from_config(context=...)`` idiom
    ``Kubernetes.cluster_access()`` uses for its own API clients — there is
    no existing ``StorageV1Api`` client on ``cluster`` to reuse.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :return: Curated storage classes.
    :rtype: list[StorageClassInfo]
    :raises EnvironmentError: When the StorageClass API can't be reached.
    """
    # cluster.storage_classes (from the cluster config's credentials.k8s.context.
    # <name>.storage_classes, see clusters.py:135) already holds the real,
    # cluster-specific StorageClass names — the same string doubles as the
    # bexhoma-facing "-rst <name>" alias (get_available_storage_types()'s own
    # docstring: "actual Kubernetes StorageClass names differ from cluster to
    # cluster"), so alias and real name are identical here, not a separate mapping.
    aliases = {name: name for name in getattr(cluster, "storage_classes", [])}
    try:
        v1storage = kubernetes_client.StorageV1Api(
            api_client=kubernetes_config.new_client_from_config(context=cluster.context)
        )
        api_response = v1storage.list_storage_class()
    except Exception as error:
        raise EnvironmentError(f"could not list storage classes: {error}") from error
    return [StorageClassInfo.from_v1storageclass(item, aliases) for item in api_response.items]


def apply_ceph_metrics_support(cluster: Any, storage_classes: list[StorageClassInfo]) -> Optional[bool]:
    """Record per Ceph storage class whether its Ceph monitoring metrics have data.

    Two queries for all pools at once (see :mod:`bexhoma.ceph_storage`): the
    pools the Ceph exporter reports, and the pools with per-image RBD
    statistics. Sets ``ceph.pool_metrics`` and ``ceph.volume_metrics`` (only
    RBD classes can have the latter). Leaves them out when Prometheus could not
    be asked, so "unknown" is not mistaken for "absent".

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param storage_classes: Curated storage classes (mutated in place).
    :return: ``True`` when checked, ``False`` when it could not be checked,
        ``None`` when no class is backed by Ceph.
    :rtype: Optional[bool]
    """
    pools = sorted({storage_class.ceph["pool"] for storage_class in storage_classes if storage_class.ceph})
    if not pools:
        return None
    url = _prometheus_url(cluster)
    pod = cluster.components.get_dashboard_pod_name() if url else ""
    if not (url and pod):
        return False
    try:
        reported = {series.get("metric", {}).get("name")
                    for series in _query_prometheus(cluster, pod, url, ceph_storage.promql_pool_check(pools))}
        per_image = {series.get("metric", {}).get("pool")
                     for series in _query_prometheus(cluster, pod, url, ceph_storage.promql_volume_check(pools))}
    except Exception as error:
        console.warning(f"WARN: could not check Ceph metrics in Prometheus ({error})")
        return False
    for storage_class in storage_classes:
        if not storage_class.ceph:
            continue
        pool = storage_class.ceph["pool"]
        storage_class.ceph["pool_metrics"] = pool in reported
        storage_class.ceph["volume_metrics"] = (
            pool in reported and storage_class.ceph["kind"] == "rbd" and pool in per_image)
    return True


def _derive_resource_limits_from_nodes(nodes: list[NodeInfo]) -> dict[str, Any]:
    """Derive cluster-wide resource ceilings from already-collected nodes.

    Includes both the static ``allocatable`` ceiling and, when
    :func:`collect_node_usage` has already populated ``node.free``, the
    "room right now" ceiling — the single largest node by each measure may
    differ (the biggest node isn't necessarily the emptiest one).

    :param nodes: Curated, schedulable nodes (see :func:`collect_nodes`).
    :return: ``max_allocatable_cpu``/``max_allocatable_memory``/``max_free_cpu``/
        ``max_free_memory``/``node_count``.
    :rtype: dict[str, Any]
    """
    return {
        "max_allocatable_cpu": _max_resource_across_nodes(nodes, "cpu", "allocatable"),
        "max_allocatable_memory": _max_resource_across_nodes(nodes, "memory", "allocatable"),
        "max_free_cpu": _max_resource_across_nodes(nodes, "cpu", "free"),
        "max_free_memory": _max_resource_across_nodes(nodes, "memory", "free"),
        "node_count": len(nodes),
    }


def _max_resource_across_nodes(nodes: list[NodeInfo], resource_name: str, attribute_name: str) -> Optional[str]:
    """Find the largest raw quantity for one resource across a node attribute.

    :param nodes: Curated nodes to scan.
    :param resource_name: Resource key, e.g. ``"cpu"`` or ``"memory"``.
    :param attribute_name: Which per-node dict to read — ``"allocatable"`` or ``"free"``.
    :return: The winning node's raw quantity string, or ``None`` if no node reports the
        resource — distinct from a genuine ``"0"``, e.g. when :func:`collect_node_usage`
        was skipped for lack of permissions and no node has any ``free`` data at all.
    :rtype: Optional[str]
    """
    best_value, best_amount = None, -1.0
    for node in nodes:
        quantity = getattr(node, attribute_name).get(resource_name)
        if quantity is None:
            continue
        amount = _quantity_to_number(resource_name, quantity)
        if amount > best_amount:
            best_amount, best_value = amount, quantity
    return best_value


def collect_resource_limits(cluster: Any, nodes: list[NodeInfo]) -> dict[str, Any]:
    """Collect resource limits relevant to validating a resolved experiment.

    Combines a per-node capacity ceiling (derived from ``nodes``, no extra API
    call) with any namespace-scoped ``ResourceQuota``/``LimitRange`` objects
    (via the existing ``cluster.v1core`` client) — the two real Kubernetes
    concepts that actually gate whether a resolved ``resources.cpu.limit``/
    ``memory.limit`` could be scheduled and admitted at all.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param nodes: Curated, schedulable nodes (see :func:`collect_nodes`).
    :return: Resource-limit summary.
    :rtype: dict[str, Any]
    """
    limits = _derive_resource_limits_from_nodes(nodes)
    try:
        quotas = cluster.v1core.list_namespaced_resource_quota(cluster.namespace)
        limit_ranges = cluster.v1core.list_namespaced_limit_range(cluster.namespace)
    except Exception as error:
        raise EnvironmentError(f"could not list namespace resource quotas/limit ranges: {error}") from error
    limits["namespace_resource_quotas"] = [
        {"name": item.metadata.name, "hard": dict(item.spec.hard or {})} for item in quotas.items
    ]
    limits["namespace_limit_ranges"] = [
        {
            "name": item.metadata.name,
            "limits": [
                {
                    "type": limit_item.type,
                    "default": dict(limit_item.default or {}),
                    "default_request": dict(limit_item.default_request or {}),
                    "max": dict(limit_item.max or {}),
                    "min": dict(limit_item.min or {}),
                }
                for limit_item in (item.spec.limits or [])
            ],
        }
        for item in limit_ranges.items
    ]
    return limits


def _hardware_baseline() -> Any:
    """Import the hardware baseline sweep on first use; it pulls in the experiment machinery.

    :return: The baseline module of the hardware benchmark.
    :rtype: module
    """
    from bexhoma.benchmarks.hardware import baseline

    return baseline


def parse_sections(text: str) -> list[str]:
    """Parse a comma-separated ``--refresh`` value into section names, in :data:`SECTIONS` order.

    :param text: E.g. ``"nodes,monitoring"`` or ``"all"``.
    :return: The named sections.
    :rtype: list[str]
    :raises EnvironmentError: For an empty list or an unknown name.
    """
    names = [name.strip() for name in text.split(",") if name.strip()]
    if not names:
        raise EnvironmentError("--refresh needs at least one section")
    if "all" in names:
        return list(SECTIONS)
    unknown = [name for name in names if name not in SECTIONS]
    if unknown:
        raise EnvironmentError(
            f"unknown section(s) {', '.join(unknown)}; choose from {', '.join(SECTIONS)} or all")
    return [section for section in SECTIONS if section in names]


def parse_baseline_parts(text: Optional[str]) -> list[str]:
    """Parse a comma-separated ``--baseline-parts`` value, in :data:`BASELINE_PARTS` order.

    The parts are the sweep's own (see :func:`_hardware_baseline`).

    :param text: E.g. ``"network"``; ``None``, empty or ``"all"`` is every part.
    :return: The named parts.
    :rtype: list[str]
    :raises EnvironmentError: For an unknown name.
    """
    BASELINE_PARTS = _hardware_baseline().BASELINE_PARTS
    names = [name.strip() for name in (text or "").split(",") if name.strip()]
    if not names or "all" in names:
        return list(BASELINE_PARTS)
    unknown = [name for name in names if name not in BASELINE_PARTS]
    if unknown:
        raise EnvironmentError(
            f"unknown baseline part(s) {', '.join(unknown)}; choose from {', '.join(BASELINE_PARTS)} or all")
    return [part for part in BASELINE_PARTS if part in names]


def _expand_sections(sections: Iterable[str]) -> list[str]:
    """Add the sections derived from the named ones (see :data:`_IMPLIED_SECTIONS`).

    :param sections: Named sections.
    :return: Sections to collect, in :data:`SECTIONS` order.
    :rtype: list[str]
    """
    requested = set(sections)
    for section in list(requested):
        requested.update(_IMPLIED_SECTIONS.get(section, ()))
    return [section for section in SECTIONS if section in requested]


def _baseline_parts_present(previous: dict[str, Any]) -> list[str]:
    """Return the baseline parts a previous file holds results for.

    :param previous: A parsed ``environment.yml``.
    :return: Part names, in :data:`BASELINE_PARTS` order.
    :rtype: list[str]
    """
    return _hardware_baseline().parts_present(previous)


def _previous_collected_at(previous: dict[str, Any]) -> dict[str, Any]:
    """Return a previous file's per-section ``collected_at``.

    A file written before sections had their own timestamps only has
    ``cluster.collected_at``; each section it holds is dated with that.

    :param previous: A parsed ``environment.yml`` (may be empty).
    :return: Section name to timestamp; ``baseline`` maps part name to timestamp.
    :rtype: dict[str, Any]
    """
    stamps = dict(previous.get("collected_at") or {})
    if "baseline" in stamps:
        stamps["baseline"] = dict(stamps["baseline"] or {})
    fallback = (previous.get("cluster") or {}).get("collected_at")
    if not fallback:
        return stamps
    present = {
        "nodes": "nodes" in previous,
        "occupancy": "occupancy_source" in previous,
        "storage_classes": "storage_classes" in previous,
        "limits": "resource_limits" in previous,
        "monitoring": "monitoring" in previous,
        "current_load": any(node.get("current_load") for node in previous.get("nodes") or []),
    }
    for section, is_present in present.items():
        if is_present:
            stamps.setdefault(section, fallback)
    parts = _baseline_parts_present(previous)
    if parts and "baseline" not in stamps:
        stamps["baseline"] = {part: fallback for part in parts}
    return stamps


def _check_same_cluster(previous: dict[str, Any], cluster: Any, requested: list[str]) -> None:
    """Refuse a refresh that would carry sections over from another namespace.

    Context names are local labels (the in-cluster agent sees the same cluster
    under another one), so they are not compared; the nodes are, once listed
    (see :func:`_check_same_nodes`). ``resource_limits`` holds the namespace's
    quotas, so a namespace change needs ``limits`` refreshed.

    :param previous: A parsed ``environment.yml``.
    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance.
    :param requested: Sections being refreshed.
    :raises EnvironmentError: When the namespace differs and ``limits`` is kept.
    """
    recorded = (previous.get("cluster") or {}).get("namespace")
    if recorded and recorded != cluster.namespace and "limits" not in requested:
        raise EnvironmentError(
            f"environment.yml describes namespace {recorded!r}, not {cluster.namespace!r}; "
            "refresh limits too, or create a new file")


def _check_same_nodes(previous_nodes: list[dict[str, Any]], nodes: list[NodeInfo]) -> None:
    """Refuse to carry sections over when no node of the previous file is in the cluster.

    :param previous_nodes: The previous file's ``nodes``.
    :param nodes: Freshly listed nodes.
    :raises EnvironmentError: When both are non-empty and share no node.
    """
    previous_names = {entry.get("name") for entry in previous_nodes}
    if previous_names and nodes and not previous_names & {node.name for node in nodes}:
        raise EnvironmentError(
            "environment.yml shares no node with this cluster; carrying its sections over "
            "would mix two clusters - create a new file instead")


def _carry_node_fields(nodes: list[NodeInfo], previous_nodes: list[dict[str, Any]], requested: list[str]) -> None:
    """Copy per-node values of sections that are not refreshed onto freshly listed nodes, by name.

    The hardware baseline is always carried: a baseline refresh replaces only
    the parts it reruns. A node that is new has nothing to carry.

    :param nodes: Freshly listed nodes (mutated in place).
    :param previous_nodes: The previous file's ``nodes``.
    :param requested: Sections being refreshed.
    """
    by_name = {entry.get("name"): entry for entry in previous_nodes}
    for node in nodes:
        old = by_name.get(node.name)
        if not old:
            continue
        if "occupancy" not in requested:
            node.free = old.get("free") or {}
            node.requested = old.get("requested") or {}
            node.limits_pct = old.get("limits_pct") or {}
        if "current_load" not in requested:
            node.current_load = old.get("current_load") or {}
        node.hardware_baseline = old.get("hardware_baseline") or {}


def _collect_storage_class_section(cluster: Any, previous: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """List the storage classes, check their Ceph metrics, and carry their baseline over by name.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param previous: The previous file's ``storage_classes``.
    :return: The ``storage_classes`` section.
    :rtype: list[dict[str, Any]]
    """
    _progress("Storage classes", "listing")
    storage_classes = collect_storage_classes(cluster)
    _progress("Storage classes", f"{len(storage_classes)} found")
    ceph_checked = apply_ceph_metrics_support(cluster, storage_classes)
    if ceph_checked is not None:
        ceph_classes = [storage_class for storage_class in storage_classes if storage_class.ceph]
        if ceph_checked:
            with_metrics = sum(1 for storage_class in ceph_classes if (storage_class.ceph or {}).get("pool_metrics"))
            _progress("Storage classes", f"{len(ceph_classes)} on Ceph, {with_metrics} with Ceph metrics in Prometheus")
        else:
            _progress("Storage classes", f"{len(ceph_classes)} on Ceph, Ceph metrics not checked")
    baselines = {entry.get("name"): entry["hardware_baseline"]
                 for entry in previous if entry.get("hardware_baseline")}
    section = []
    for storage_class in storage_classes:
        entry = vars(storage_class)
        if storage_class.name in baselines:
            entry["hardware_baseline"] = baselines[storage_class.name]
        section.append(entry)
    return section


def _collect_monitoring_section(cluster: Any) -> dict[str, Any]:
    """Collect the ``monitoring`` section and report what was found.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :return: The ``monitoring`` section.
    :rtype: dict[str, Any]
    """
    _progress("Monitoring metrics", "reading cluster.config and checking Prometheus")
    monitoring = collect_monitoring_metrics(cluster)
    hardware = monitoring["hardware"]
    if monitoring["availability_checked"]:
        found = sum(1 for metric in hardware.values() if metric.get("available"))
        _progress("Monitoring metrics", f"{len(hardware)} hardware metrics, {found} with data in Prometheus")
    else:
        _progress("Monitoring metrics", f"{len(hardware)} hardware metrics, availability not checked")
    _progress("Monitoring metrics", f"collector: {monitoring.get('collector', COLLECTOR_UNKNOWN)}")
    return monitoring


#: Top-level keys the hardware baseline sweep writes, carried over unless it reruns.
_BASELINE_KEYS = ("network_matrix", "hardware_baseline_failed_nodes", "hardware_baseline_status")


def refresh_environment(
    cluster: Any,
    previous: Optional[dict[str, Any]] = None,
    sections: Iterable[str] = DEFAULT_SECTIONS,
    *,
    baseline_options: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Collect the named sections of ``environment.yml`` and carry every other one over from ``previous``.

    Shared by ``bexhoma environment create`` (with and without ``--refresh``)
    and the in-cluster agent start, so neither drops a hardware baseline it
    did not rerun. A section that is not collected keeps its content and its
    entry in ``collected_at``. ``limits`` is collected along with ``nodes``
    and ``occupancy``, since it is derived from them.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param previous: The parsed existing file, or ``None`` for a new one; a
        new one needs every section of :data:`DEFAULT_SECTIONS`.
    :param sections: Sections to collect (see :data:`SECTIONS`).
    :param baseline_options: Keyword arguments for :func:`apply_hardware_baseline`
        when ``baseline`` is named, including ``parts``.
    :return: The environment descriptor, ready for :func:`write_environment_yml`.
    :rtype: dict[str, Any]
    :raises EnvironmentError: When a new file lacks a default section, the
        previous file describes another cluster, or the cluster cannot be inspected.
    """
    named = list(sections)
    requested = _expand_sections(named)
    if previous:
        _check_same_cluster(previous, cluster, requested)
    else:
        missing = [section for section in DEFAULT_SECTIONS if section not in requested]
        if missing:
            raise EnvironmentError(
                f"no existing environment.yml to carry {', '.join(missing)} over from - create it first")
        previous = {}
    _progress("Cluster", f"context {cluster.context}, namespace {cluster.namespace}")
    if previous:
        implied = [section for section in requested if section not in named]
        carried = [section for section in SECTIONS if section not in requested]
        _progress("Sections", f"refreshing {', '.join(requested)}"
                  + (f" ({', '.join(implied)} implied)" if implied else ""))
        _progress("Sections", f"keeping {', '.join(carried) or 'nothing'}")
    collected_at = _previous_collected_at(previous)

    if "nodes" in requested:
        _progress("Nodes", "listing")
        nodes, excluded_nodes = collect_nodes(cluster)
        _check_same_nodes(previous.get("nodes") or [], nodes)
        _carry_node_fields(nodes, previous.get("nodes") or [], requested)
        _progress("Nodes", f"{len(nodes)} schedulable, {len(excluded_nodes)} excluded (tainted)")
        collected_at["nodes"] = _now()
    else:
        nodes = [NodeInfo.from_dict(entry) for entry in previous.get("nodes") or []]
        excluded_nodes = previous.get("excluded_nodes") or []

    if "occupancy" in requested:
        for node in nodes:
            node.free, node.requested, node.limits_pct = {}, {}, {}
        occupancy_source = collect_node_usage(cluster, nodes) or OCCUPANCY_UNAVAILABLE
        _progress("Occupancy", f"source: {occupancy_source}")
        collected_at["occupancy"] = _now()
    else:
        occupancy_source = previous.get("occupancy_source", OCCUPANCY_UNAVAILABLE)

    if "storage_classes" in requested:
        storage_classes = _collect_storage_class_section(cluster, previous.get("storage_classes") or [])
        collected_at["storage_classes"] = _now()
    else:
        storage_classes = previous.get("storage_classes") or []

    if "limits" in requested:
        _progress("Resource limits", "reading")
        resource_limits = collect_resource_limits(cluster, nodes)
        collected_at["limits"] = _now()
    else:
        resource_limits = previous.get("resource_limits") or {}

    if "monitoring" in requested:
        monitoring: dict[str, Any] | None = _collect_monitoring_section(cluster)
        collected_at["monitoring"] = _now()
    else:
        monitoring = previous.get("monitoring")

    if "current_load" in requested:
        _progress("Current load", "querying node-exporter in Prometheus")
        for node in nodes:
            node.current_load = {}
        if collect_current_load(cluster, nodes):
            collected_at["current_load"] = _now()
            _progress("Current load", f"{sum(1 for node in nodes if node.current_load)} of {len(nodes)} nodes")
        else:
            collected_at.pop("current_load", None)

    environment = {
        "environment_contract_version": ENVIRONMENT_CONTRACT_VERSION,
        "cluster": {
            "context": cluster.context,
            "namespace": cluster.namespace,
            "collected_at": _now(),
        },
        "collected_at": collected_at,
        "occupancy_source": occupancy_source,
        "nodes": [node.to_dict() for node in nodes],
        "excluded_nodes": excluded_nodes,
        "storage_classes": storage_classes,
        "resource_limits": resource_limits,
    }
    if monitoring is not None:
        environment["monitoring"] = monitoring
    for key in _BASELINE_KEYS:
        if key in previous:
            environment[key] = previous[key]

    if "baseline" in requested:
        options = dict(baseline_options or {})
        _progress("Hardware baseline", f"running sweep (up to {options.get('timeout_minutes', 10)} min)")
        ran = apply_hardware_baseline(cluster, environment, **options)
        if ran:
            stamp = _now()
            collected_at["baseline"] = {**(collected_at.get("baseline") or {}), **{part: stamp for part in ran}}
    environment["collected_at"] = {section: collected_at[section] for section in SECTIONS if section in collected_at}
    return environment


def build_environment(cluster: Any, *, current_load: bool = False) -> dict[str, Any]:
    """Build a new ``environment.yml`` content for ``cluster``: every default section.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param current_load: Also collect each node's ``current_load``.
    :return: The environment descriptor, ready for :func:`write_environment_yml`.
    :rtype: dict[str, Any]
    """
    sections = DEFAULT_SECTIONS + (("current_load",) if current_load else ())
    return refresh_environment(cluster, None, sections)


def apply_hardware_baseline(
    cluster: Any,
    environment: dict[str, Any],
    *,
    parts: Optional[Iterable[str]] = None,
    hardware_duration: int = 15,
    network_topology: str = "star",
    hub: Optional[str] = None,
    storage_classes: Optional[list[Optional[str]]] = None,
    timeout_minutes: int = 10,
) -> list[str]:
    """Run the opt-in hardware baseline sweep and merge its results into ``environment``.

    Mutates ``environment["nodes"]`` and ``environment["storage_classes"]``
    in place (setting each swept entry's ``"hardware_baseline"``) and sets
    the top-level ``"network_matrix"`` and ``"hardware_baseline_status"``
    keys. Only the parts that ran are replaced: a result of another part, or
    of a storage class not swept this time, stays as it was. A rerun part
    that produced no result for an entry removes the old one, and it is listed
    as missing. ``hardware_baseline_status.complete`` is false, with the
    missing results listed, when the sweep timed out or a round failed: the
    results present are then only part of what was scheduled. Only nodes
    already present in ``environment["nodes"]`` are swept — tainted nodes were
    already excluded by :func:`collect_nodes`.

    Deliberately does not raise on sweep failure: a broken hardware baseline
    must not prevent ``environment.yml`` from being written at all, matching
    the degrade-and-continue behaviour :func:`collect_node_usage` already
    follows for its own permissions gap.

    :param cluster: A ``bexhoma.clusters.Kubernetes`` instance (already connected).
    :param environment: Descriptor built by :func:`build_environment`; mutated in place.
    :param parts: Parts of the sweep to run (its ``BASELINE_PARTS``); ``None`` runs all.
    :param hardware_duration: Seconds each sysbench/fio/sockperf round runs for.
    :param network_topology: ``'none'``, ``'star'``, or ``'full'`` — see
        :func:`bexhoma.benchmarks.hardware.baseline.run_hardware_baseline`.
    :param hub: Hub node for ``network_topology='star'``; defaults to the first node.
    :param storage_classes: Extra StorageClasses to additionally run the fio
        round against, e.g. ``[None, 'cephcsi']`` — see
        :func:`bexhoma.benchmarks.hardware.baseline.run_hardware_baseline`. Each named
        class is only swept once, on a single node; its result goes to that
        class's ``storage_classes`` entry as ``hardware_baseline``, with
        ``measured_from`` naming the node.
    :param timeout_minutes: Wall-clock cap for the whole sweep.
    :return: The parts that ran; empty when the sweep was skipped.
    :rtype: list[str]
    """
    hardware_baseline = _hardware_baseline()
    parts = list(hardware_baseline.BASELINE_PARTS if parts is None else parts)
    named_classes = [name for name in (storage_classes or []) if name]
    ran = hardware_baseline.runnable_parts(parts, network_topology, named_classes)
    if not ran:
        console.warning("WARN: hardware baseline: nothing to run for these parts "
                        "(the network test needs -xhwnet star or full, named storage classes need -xhwsc)")
        return []
    node_names = [node["name"] for node in environment["nodes"]]
    try:
        result = hardware_baseline.run_hardware_baseline(
            cluster, node_names,
            hardware_duration=hardware_duration, network_topology=network_topology,
            hub=hub, storage_classes=storage_classes, timeout_minutes=timeout_minutes,
            parts=ran,
        )
    except hardware_baseline.HardwareBaselineError as error:
        console.warning(f"WARN: hardware baseline sweep skipped: {error}")
        return []
    per_node_parts = [part for part in ran if part in hardware_baseline.PER_NODE_PARTS]
    for node in environment["nodes"]:
        baseline = dict(node.get("hardware_baseline") or {})
        new = result.per_node.get(node["name"], {})
        for part in per_node_parts:
            if part in new:
                baseline[part] = new[part]
            else:
                baseline.pop(part, None)
        node["hardware_baseline"] = baseline
    for storage_class in environment.get("storage_classes", []):
        if storage_class["name"] in result.storage_classes:
            storage_class["hardware_baseline"] = result.storage_classes[storage_class["name"]]
        elif "storage_fio" in ran and storage_class["name"] in named_classes:
            storage_class.pop("hardware_baseline", None)
    if "network" in ran:
        environment["network_matrix"] = result.network_matrix
    if per_node_parts:
        if result.failed_nodes:
            environment["hardware_baseline_failed_nodes"] = result.failed_nodes
        else:
            environment.pop("hardware_baseline_failed_nodes", None)
    previous_missing = (environment.get("hardware_baseline_status") or {}).get("missing") or []
    missing = [path for path in previous_missing
               if hardware_baseline.part_of_missing(path) not in ran] + list(result.missing)
    environment["hardware_baseline_status"] = {
        "complete": not missing,
        "timeout_minutes": timeout_minutes,
        "missing": missing,
    }
    if result.missing:
        console.warning(f"WARN: hardware baseline incomplete: {len(result.missing)} scheduled results missing "
                        f"(sweep timed out or rounds failed); see hardware_baseline_status in environment.yml")
    return ran


def load_environment_yml(path: str) -> dict[str, Any]:
    """Read an existing ``environment.yml`` to refresh.

    :param path: File path.
    :return: The parsed descriptor.
    :rtype: dict[str, Any]
    :raises EnvironmentError: When the file is missing or not a YAML mapping.
    """
    try:
        with open(path, encoding="utf-8") as environment_file:
            previous = yaml.safe_load(environment_file)
    except (OSError, yaml.YAMLError) as error:
        raise EnvironmentError(f"cannot read {path} to refresh: {error}") from error
    if not isinstance(previous, dict):
        raise EnvironmentError(f"{path} is not an environment.yml")
    return previous


def write_environment_yml(environment: dict[str, Any], path: str) -> None:
    """Write an environment descriptor to a YAML file.

    :param environment: Descriptor built by :func:`build_environment`.
    :param path: Output file path.
    """
    with open(path, "w", encoding="utf-8") as environment_file:
        yaml.safe_dump(environment, environment_file, sort_keys=False)


def main(argv: Optional[list[str]] = None) -> None:
    """CLI entry point — parses args, builds or refreshes ``environment.yml``, writes it.

    Invoked both as ``python -m bexhoma.environment [args]`` and, in-process,
    as the ``bexhoma environment create`` subcommand (see
    ``bexhoma/scripts/cli.py``).

    :param argv: Argument list to parse in place of ``sys.argv[1:]`` — used
        by the ``bexhoma environment create`` dispatch; ``None`` parses the
        real process arguments.
    """
    import argparse

    import urllib3

    from bexhoma import clusters

    # Clusters using a self-signed/internal CA (e.g. an on-prem kubeconfig with
    # insecure-skip-tls-verify) make urllib3 print an InsecureRequestWarning on
    # every single API call — matches the existing convention in tpch.py/
    # hardware.py/example.py's own entry points. Scoped to the CLI path only
    # (not module import) since environment.py's collectors are also used as a
    # library, where silently muting warnings would be a surprising side effect.
    urllib3.disable_warnings()

    cli_parser = argparse.ArgumentParser(prog="bexhoma environment create", description=__doc__)
    cli_parser.add_argument("-cx", "--context", help="kubectl context to use (default: current context)", default=None)
    cli_parser.add_argument("-o", "--output", help="output path (default: environment.yml in the current directory)", default="environment.yml")
    cli_parser.add_argument(
        "-xhw", "--xhardware-baseline",
        help="also run a short-lived hardware baseline sweep (sysbench CPU/RAM, fio against "
             "container-local disk, optional inter-node network test) and merge it in; "
             "cluster-mutating, off by default",
        action="store_true", default=False, dest="hardware_baseline")
    cli_parser.add_argument(
        "-xhwd", "--xhardware-baseline-duration",
        help="seconds each sysbench/fio/sockperf round of the baseline sweep runs for",
        type=int, default=15, dest="hardware_baseline_duration")
    cli_parser.add_argument(
        "-xhwnet", "--xhardware-baseline-network",
        help="inter-node network test topology: 'none' (skip), 'star' (every node vs. one "
             "hub), or 'full' (round-robin all-pairs matrix)",
        choices=["none", "star", "full"], default="star", dest="hardware_baseline_network")
    cli_parser.add_argument(
        "-xhwt", "--xhardware-baseline-timeout",
        help="wall-clock cap in minutes for the whole baseline sweep",
        type=int, default=10, dest="hardware_baseline_timeout")
    cli_parser.add_argument(
        "-xhwsc", "--xhardware-baseline-storage-classes",
        help="comma-separated StorageClasses to additionally run the fio round against, "
             "each via its own throwaway PVC on a single node, not once per node "
             "(e.g. 'cephcsi,local-hdd'); an entry of 'none' "
             "(any case) is accepted as a no-op placeholder for the plain fio round against "
             "each node's own ephemeral storage, which always runs regardless of this flag",
        default=None, dest="hardware_baseline_storage_classes")
    BASELINE_PARTS = _hardware_baseline().BASELINE_PARTS
    cli_parser.add_argument(
        "--baseline-parts",
        help="comma-separated parts of the baseline sweep to run: "
             f"{', '.join(BASELINE_PARTS)} or all (default: all); with --refresh, "
             "only these parts are replaced and the others are kept",
        default=None, dest="baseline_parts")
    cli_parser.add_argument(
        "--current-load",
        help="also record each node's current CPU and memory use from node-exporter in the "
             "cluster's Prometheus (a snapshot; off by default)",
        action="store_true", default=False, dest="current_load")
    cli_parser.add_argument(
        "--refresh",
        help="refresh only these comma-separated sections of the existing output file and keep "
             f"the others unchanged: {', '.join(SECTIONS)} or all; nodes and occupancy also "
             "refresh limits",
        default=None, dest="refresh")
    cli_parser.add_argument(
        "-i", "--input",
        help="existing environment.yml to refresh (default: the output path)",
        default=None, dest="input")
    cli_args = cli_parser.parse_args(argv)
    try:
        if cli_args.refresh:
            sections = parse_sections(cli_args.refresh)
            if cli_args.current_load and "current_load" not in sections:
                sections.append("current_load")
            if cli_args.hardware_baseline and "baseline" not in sections:
                sections.append("baseline")
        else:
            sections = list(DEFAULT_SECTIONS)
            if cli_args.current_load:
                sections.append("current_load")
            if cli_args.hardware_baseline:
                sections.append("baseline")
        baseline_parts = parse_baseline_parts(cli_args.baseline_parts)
        previous = load_environment_yml(cli_args.input or cli_args.output) if cli_args.refresh else None
    except EnvironmentError as error:
        cli_parser.error(str(error))

    cli_storage_classes = None
    if cli_args.hardware_baseline_storage_classes:
        cli_storage_classes = [
            (None if name.strip().lower() in ("", "none") else name.strip())
            for name in cli_args.hardware_baseline_storage_classes.split(",")
        ]

    _progress("Cluster", "connecting")
    cli_cluster = clusters.Kubernetes(context=cli_args.context)
    cli_environment = refresh_environment(
        cli_cluster, previous, sections,
        baseline_options={
            "parts": baseline_parts,
            "hardware_duration": cli_args.hardware_baseline_duration,
            "network_topology": cli_args.hardware_baseline_network,
            "storage_classes": cli_storage_classes,
            "timeout_minutes": cli_args.hardware_baseline_timeout,
        },
    )
    write_environment_yml(cli_environment, cli_args.output)
    _progress("Environment", f"wrote {cli_args.output}")


if __name__ == "__main__":
    main()
