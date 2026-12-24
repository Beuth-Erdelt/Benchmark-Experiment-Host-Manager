"""Kubernetes manifest builders for bexhoma jobs and deployments."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from io import StringIO
from typing import TYPE_CHECKING, List, Optional, Tuple

import hiyapyco
import yaml

from ..spec import SpecError, parse_memory_quantity
from ..object_storage import apply_object_storage
from ..ssh import apply_ssh_volume
from ..tls import TLS_ENV, TLS_VOLUME, apply_tls_volume

if TYPE_CHECKING:
    from .base import SutConfiguration

__all__ = [
    'JobSpec', 'ManifestBuilder', 'find_workloads', 'ensure_arg_pairs', 'ensure_arg_flags', 'ensure_env',
    'detect_arg_style', 'patch_container', 'find_volume', 'patch_volume', 'memory_volume_exceeds_limit',
    'ARG_STYLE_ANNOTATION', 'ARG_STYLE_PG', 'ARG_STYLE_FLAG',
    'ENV_PARAM_PREFIX', 'TCP_KEEPALIVE_SYSCTLS', 'apply_tcp_keepalive',
]

@dataclass(frozen=True)
class JobSpec:
    """Which job of a configuration this is, and how many pods it has.

    Shared by :meth:`BenchmarkRunner.run_pod() <bexhoma.configurations.benchmarking.BenchmarkRunner.run_pod>`
    and :meth:`ManifestBuilder.create_manifest_job` (and its wrappers for
    benchmarking and loading): the fields name the job and fill its labels
    and pod counts.

    :param component: Component label, e.g. ``'benchmarker'`` or ``'loading'``.
    :param configuration: DBMS configuration name.
    :param connection: Connection name (label ``connection``).
    :param client: Sequential client round, 1-based.
    :param parallelism: Pods running at the same time (``spec.parallelism``).
    :param num_pods: Pods that must complete (``spec.completions``).
    :param benchmark_run: Parallel benchmark (or loader) of the round, 1-based; empty for none.
    :param template_override: YAML template that takes precedence over all others; empty for none.
    :param app: App label; empty for the configuration's.
    :param experiment: Experiment code.
    :param experiment_run: Repetition, 1-based; empty for the configuration's current one.
    """
    component: str = 'benchmarker'
    configuration: str = ''
    connection: str = ''
    client: str = '1'
    parallelism: int = 1
    num_pods: int = 1
    benchmark_run: str = ''
    template_override: str = ''
    app: str = ''
    experiment: str = ''
    experiment_run: str = ''


#: Workload annotation that declares how ``--set`` writes container args.
ARG_STYLE_ANNOTATION = 'bexhoma/arg-style'
#: PostgreSQL style: ``["-c", "key=value"]`` pairs.
ARG_STYLE_PG = 'pg'
#: MySQL/MariaDB style: one ``"--key=value"`` element per setting.
ARG_STYLE_FLAG = 'flag'
#: ``--set`` parameter prefix that targets the container's ``env`` list instead of its args.
ENV_PARAM_PREFIX = 'env.'

#: TCP keepalive of every loading and benchmarking pod: a connection whose peer is gone
#: without a FIN or RST (half-open) fails after about 2 minutes (60 s idle, then 6 probes
#: 10 s apart) instead of blocking a read forever. Applies only to sockets with
#: ``SO_KEEPALIVE``, which the driver sets (pgjdbc: ``tcpKeepAlive=true`` in the URL).
#: Namespaced and safe sysctls since Kubernetes 1.29, no node change needed.
TCP_KEEPALIVE_SYSCTLS = {
    'net.ipv4.tcp_keepalive_time': '60',
    'net.ipv4.tcp_keepalive_intvl': '10',
    'net.ipv4.tcp_keepalive_probes': '6',
}


def apply_tcp_keepalive(pod_spec: dict) -> None:
    """Set the TCP keepalive sysctls (:data:`TCP_KEEPALIVE_SYSCTLS`) in the ``securityContext`` of a pod.

    A sysctl the template already sets keeps its value. Pods with
    ``hostNetwork`` are left as they are: they share the node's network
    namespace, where pod sysctls are not allowed.

    :param pod_spec: The pod spec of a job template.
    """
    if pod_spec.get('hostNetwork'):
        return
    security_context = pod_spec.get('securityContext') or {}
    sysctls = security_context.get('sysctls') or []
    present = {sysctl.get('name') for sysctl in sysctls}
    sysctls += [{'name': name, 'value': value} for name, value in TCP_KEEPALIVE_SYSCTLS.items()
                if name not in present]
    security_context['sysctls'] = sysctls
    pod_spec['securityContext'] = security_context


#: Stands in for ``{serverip}`` while the worker host list is put into a JDBC URL template.
_HOSTS_TOKEN = 'BEXHOMA-WORKER-HOSTS'


def worker_url_list(url_template: str, workers: List[str], worker_port=None, **values) -> str:
    """Fill a JDBC URL template with the list of worker hosts (``BEXHOMA_URL_LIST``).

    The template's ``{serverip}:<port>`` is the SUT service and its port. The
    workers are reached through their headless service, on the port the DBMS
    listens on in the pod, and a multi-host URL needs that port on every host:
    a host without one gets the driver's default port.

    :param url_template: The docker's ``JDBC.url``, with ``{serverip}``.
    :param workers: Worker host names (``<pod>.<headless service>``).
    :param worker_port: Port of the DBMS in a worker pod (docker key ``worker_port``);
        None keeps the old list ``w0,w1,w2`` followed by the template's port.
    :param values: The other placeholders of the template.
    :return: The URL.
    :rtype: str
    """
    url = url_template.format(serverip=_HOSTS_TOKEN, **values)
    if worker_port is None:
        return url.replace(_HOSTS_TOKEN, ",".join(workers))
    hosts = ",".join(f"{worker}:{worker_port}" for worker in workers)
    head, sep, tail = url.partition(_HOSTS_TOKEN)
    if tail.startswith(':'):
        # drop the SUT service port that follows the host in the template
        tail = tail[1:].lstrip('0123456789')
    return head + hosts + tail


def find_workloads(doc: dict, kind: str, name: str) -> bool:
    """Return True if this YAML document matches the requested kind and name.

    :param doc: Parsed YAML document dict.
    :param kind: Resource kind (``'deployment'`` or ``'statefulset'``).
    :param name: Expected ``metadata.name`` value.
    :return: True iff the document kind and name match.
    :rtype: bool
    """
    k = doc.get("kind", "")
    if kind == "deployment" and k != "Deployment":
        return False
    if kind == "statefulset" and k != "StatefulSet":
        return False
    md = doc.get("metadata", {}) or {}
    return md.get("name") == name


def ensure_arg_pairs(
    args_list: Optional[List[str]], updates: List[Tuple[str, str]]
) -> List[str]:
    """Update or append ``-c key=value`` pairs in a container args list.

    :param args_list: Existing container args (e.g. ``["-c","max_connections=3000"]``).
    :param updates: List of ``(key, value)`` pairs to apply.
    :return: New args list with updates applied.
    :rtype: list[str]
    """
    args = list(args_list or [])
    pos_by_key = {}
    i = 0
    while i < len(args) - 1:
        if args[i] == "-c":
            val = args[i + 1]
            if isinstance(val, str) and "=" in val:
                k = val.split("=", 1)[0]
                pos_by_key[k] = i + 1
            i += 2
        else:
            i += 1
    for k, v in updates:
        if k in pos_by_key:
            args[pos_by_key[k]] = f"{k}={v}"
        else:
            args.extend(["-c", f"{k}={v}"])
    return args


def _flag_name(name: str) -> str:
    """Normalise a flag name for comparison: MySQL treats ``-`` and ``_`` alike."""
    return name.replace("-", "_").lower()


def ensure_arg_flags(
    args_list: Optional[List[str]], updates: List[Tuple[str, str]]
) -> List[str]:
    """Update or append ``--key=value`` elements in a container args list.

    Names match regardless of ``-``/``_`` (``innodb_buffer_pool_size`` replaces
    ``--innodb-buffer-pool-size=96G``); a replaced element keeps the template's
    spelling of the name. Valueless flags (``--skip-log-bin``) are left alone.

    :param args_list: Existing container args (e.g. ``["--max_connections=1500"]``).
    :param updates: List of ``(key, value)`` pairs to apply.
    :return: New args list with updates applied.
    :rtype: list[str]
    """
    args = list(args_list or [])
    pos_by_key = {}
    for i, arg in enumerate(args):
        if isinstance(arg, str) and arg.startswith("--") and "=" in arg:
            name = arg[2:].split("=", 1)[0]
            pos_by_key[_flag_name(name)] = (i, name)
    for k, v in updates:
        hit = pos_by_key.get(_flag_name(k))
        if hit is not None:
            args[hit[0]] = f"--{hit[1]}={v}"
        else:
            args.append(f"--{k}={v}")
            pos_by_key[_flag_name(k)] = (len(args) - 1, k)
    return args


def ensure_env(env_list: Optional[list], name: str, value: str) -> list:
    """Set or replace one entry in a container ``env`` list.

    An existing entry (also one with ``valueFrom``) is replaced by a plain
    ``{name, value}``; a new one is appended.

    :param env_list: Existing container env list.
    :param name: Environment variable name.
    :param value: Value; stored as a string.
    :return: New env list.
    :rtype: list
    """
    env = [dict(e) for e in (env_list or [])]
    for e in env:
        if e.get("name") == name:
            e.pop("valueFrom", None)
            e["value"] = str(value)
            return env
    env.append({"name": name, "value": str(value)})
    return env


def detect_arg_style(doc: dict, args_list: Optional[List[str]]) -> str:
    """Return how ``--set`` writes args into this workload's container.

    The ``bexhoma/arg-style`` annotation of the workload wins (``pg`` or ``flag``).
    Otherwise the existing args decide: ``-c key=value`` pairs -> ``pg``,
    ``--key=value`` elements -> ``flag``; no hint -> ``pg`` (backward compatible).

    :param doc: Parsed Deployment/StatefulSet document.
    :param args_list: Args of the container that is patched.
    :return: :data:`ARG_STYLE_PG` or :data:`ARG_STYLE_FLAG`.
    :rtype: str
    """
    md = doc.get("metadata", {}) or {}
    annotations = md.get("annotations", {}) or {}
    declared = str(annotations.get(ARG_STYLE_ANNOTATION, "")).strip().lower()
    if declared in (ARG_STYLE_PG, ARG_STYLE_FLAG):
        return declared
    args = list(args_list or [])
    if any(a == "-c" for a in args):
        return ARG_STYLE_PG
    if any(isinstance(a, str) and a.startswith("--") and "=" in a for a in args):
        return ARG_STYLE_FLAG
    return ARG_STYLE_PG


def patch_container(doc: dict, container_name: str, param: str, value: str) -> bool:
    """Patch a single container in a Deployment/StatefulSet YAML doc.

    ``param`` of the form ``env.NAME`` sets the environment variable ``NAME``;
    any other ``param`` is written into the args in the workload's arg style
    (see :func:`detect_arg_style`): ``-c key=value`` or ``--key=value``.

    :param doc: Parsed YAML document dict.
    :param container_name: Name of the container to patch.
    :param param: Parameter key, or ``env.NAME``.
    :param value: Parameter value.
    :return: True iff any changes were made.
    :rtype: bool
    """
    spec = doc.get("spec", {}) or {}
    tpl = spec.get("template", {}) or {}
    pspec = tpl.get("spec", {}) or {}
    containers = pspec.get("containers", []) or []
    changed = False
    for c in containers:
        if c.get("name") != container_name:
            continue
        if param.startswith(ENV_PARAM_PREFIX):
            old_env = c.get("env", []) or []
            new_env = ensure_env(old_env, param[len(ENV_PARAM_PREFIX):], value)
            if new_env != old_env:
                c["env"] = new_env
                changed = True
            continue
        old_args = c.get("args", [])
        if detect_arg_style(doc, old_args) == ARG_STYLE_FLAG:
            new_args = ensure_arg_flags(old_args, [(param, value)])
        else:
            new_args = ensure_arg_pairs(old_args, [(param, value)])
        if new_args != old_args:
            c["args"] = new_args
            changed = True
    return changed


def find_volume(doc: dict, volume_name: str) -> Optional[dict]:
    """Return the volume ``volume_name`` of a Deployment/StatefulSet YAML doc, or None.

    :param doc: Parsed YAML document dict.
    :param volume_name: ``name`` of the volume in ``spec.template.spec.volumes``.
    :return: The volume dict (patched in place by :func:`patch_volume`), or None.
    :rtype: dict or None
    """
    spec = doc.get("spec", {}) or {}
    tpl = spec.get("template", {}) or {}
    pspec = tpl.get("spec", {}) or {}
    for vol in pspec.get("volumes", []) or []:
        if vol.get("name") == volume_name:
            return vol
    return None


def patch_volume(volume: dict, field: str, value: str) -> bool:
    """Set one field of an ``emptyDir`` volume.

    ``sizeLimit`` is set to ``value``; ``medium`` is set to ``value``, and an
    empty ``value`` removes it, so the volume lives on the node's disk.

    :param volume: The volume dict, see :func:`find_volume`.
    :param field: ``sizeLimit`` or ``medium``.
    :param value: The new value.
    :return: True iff the volume changed.
    :rtype: bool
    :raises ValueError: When the volume is not an ``emptyDir``.
    """
    if "emptyDir" not in volume:
        raise ValueError("volume[{}] is not an emptyDir".format(volume.get("name")))
    empty_dir = volume["emptyDir"] or {}
    old = dict(empty_dir)
    if field == "medium" and value == "":
        empty_dir.pop("medium", None)
    else:
        empty_dir[field] = value
    volume["emptyDir"] = empty_dir
    return empty_dir != old


def memory_volume_exceeds_limit(volume: dict, memory_limit: Optional[str]) -> bool:
    """Tell whether a RAM-backed ``emptyDir`` may grow beyond the container's memory limit.

    Files in an ``emptyDir`` of ``medium: Memory`` count against the memory
    limit of the container that writes them.

    :param volume: The volume dict.
    :param memory_limit: Memory limit of the container (``-lr``), e.g. ``128Gi``; None or ``0`` for none.
    :return: True iff the volume is RAM-backed and its ``sizeLimit`` is larger than the limit.
    :rtype: bool
    """
    empty_dir = volume.get("emptyDir") or {}
    if empty_dir.get("medium") != "Memory" or not empty_dir.get("sizeLimit"):
        return False
    if not memory_limit or str(memory_limit) == "0":
        return False
    try:
        return parse_memory_quantity(empty_dir["sizeLimit"]) > parse_memory_quantity(memory_limit)
    except SpecError:
        return False


class ManifestBuilder:
    """Builds and writes Kubernetes job/deployment YAML manifests.

    Wraps ``create_manifest_job``, ``create_manifest_benchmarking``,
    ``create_manifest_loading``, ``get_patched_yaml``, and ``patch_dbms_args``.

    :param config: The parent configuration this builder belongs to.
    :type config: SutConfiguration
    """

    def __init__(self, config: SutConfiguration) -> None:
        """Initialise with a back-reference to the parent configuration.

        :param config: Parent :class:`SutConfiguration` instance.
        :type config: SutConfiguration
        """
        self._config = config

    def get_patched_yaml(self, file: str, patch: str = "") -> list:
        """Load a YAML file, optionally deep-merging a patch string, and return parsed docs.

        :param file: Path to the base YAML file.
        :param patch: Optional YAML-formatted patch string.
        :return: List of parsed YAML document dicts.
        :rtype: list
        """
        if len(patch) > 0:
            merged = hiyapyco.load([file, patch], method=hiyapyco.METHOD_MERGE)
            self._config.logger.debug(hiyapyco.dump(merged, default_flow_style=False))
            stream = StringIO(hiyapyco.dump(merged))
            result = yaml.safe_load_all(stream)
            result = [data for data in result]
            return result
        else:
            with open(file) as f:
                result = yaml.safe_load_all(f)
                result = [data for data in result]
                return result

    def patch_dbms_args(
        self, yaml_docs: List[dict], operations: List[Tuple[dict, str]]
    ) -> List[dict]:
        """Apply parameter-patch operations across all documents in a manifest.

        An operation whose selector carries a ``config`` scope (parsed from
        ``deployment[NAME]@CONFIG...``, see :func:`~bexhoma.experiments.base.parse_set_arg`)
        is silently skipped when it does not name this configuration's own
        :attr:`~bexhoma.configurations.base.SutConfiguration.configuration`. This is what
        lets several configurations built from the same docker image (a resource sweep)
        each receive their own derived knob values from one shared, experiment-wide
        ``--set`` list — every configuration is patched with the same operations, but
        each only applies the ones scoped to it (or unscoped, which apply to all).

        :param yaml_docs: List of parsed YAML document dicts.
        :param operations: List of ``(selector_dict, value_str)`` pairs.
        :return: Modified list of YAML document dicts.
        :rtype: list[dict]
        """
        for sel, val in operations:
            config_scope = sel.get("config")
            if config_scope and config_scope != self._config.configuration:
                continue
            if sel.get("target") == "volume":
                self.patch_volume_op(yaml_docs, sel, val)
                continue
            kind = sel["kind"]
            workload = sel["workload"]
            container = sel["container"]
            param = sel["param"]
            found_doc = False
            found_container = False
            changed_this = False
            for doc in yaml_docs:
                if not isinstance(doc, dict):
                    continue
                if not find_workloads(doc, kind, workload):
                    continue
                found_doc = True
                if patch_container(doc, container, param, val):
                    changed_this = True
                spec = doc.get("spec", {}) or {}
                tpl = spec.get("template", {}) or {}
                pspec = tpl.get("spec", {}) or {}
                containers = pspec.get("containers", []) or []
                if any(c.get("name") == container for c in containers):
                    found_container = True
            if not found_doc:
                print(f"{self._config.configuration:30s}: {kind}[{workload}] not found in file")
            elif not found_container:
                print(f"{self._config.configuration:30s}: container[{container}] not found in {kind}[{workload}]")
            elif changed_this:
                print(f"{self._config.configuration:30s}: updated {kind}[{workload}].container[{container}].{param} = {val}")
            else:
                print(f"{self._config.configuration:30s}: {kind}[{workload}].container[{container}].{param} already set to desired value")
        return yaml_docs

    def patch_volume_op(self, yaml_docs: List[dict], sel: dict, val: str) -> None:
        """Apply one ``--set ...volume[V].FIELD=VALUE`` operation to a manifest.

        Prints what happened in the style of :meth:`patch_dbms_args`, and warns
        when a RAM-backed volume may grow beyond the memory limit (``-lr``).

        :param yaml_docs: List of parsed YAML document dicts, patched in place.
        :param sel: Selector dict with ``kind``, ``workload``, ``volume`` and ``field``.
        :param val: The new value.
        """
        kind = sel["kind"]
        workload = sel["workload"]
        volume_name = sel["volume"]
        field = sel["field"]
        selector = f"{kind}[{workload}].volume[{volume_name}].{field}"
        found_doc = False
        volumes = []
        for doc in yaml_docs:
            if not isinstance(doc, dict) or not find_workloads(doc, kind, workload):
                continue
            found_doc = True
            volume = find_volume(doc, volume_name)
            if volume is not None:
                volumes.append(volume)
        if not found_doc:
            print(f"{self._config.configuration:30s}: {kind}[{workload}] not found in file")
            return
        if not volumes:
            print(f"{self._config.configuration:30s}: volume[{volume_name}] not found in {kind}[{workload}]")
            return
        changed = False
        for volume in volumes:
            try:
                changed = patch_volume(volume, field, val) or changed
            except ValueError as e:
                print(f"{self._config.configuration:30s}: {kind}[{workload}]: {e}, not changed")
                return
        if changed:
            print(f"{self._config.configuration:30s}: updated {selector} = {val}")
        else:
            print(f"{self._config.configuration:30s}: {selector} already set to desired value")
        memory_limit = ((getattr(self._config, "resources", None) or {}).get("limits") or {}).get("memory")
        if any(memory_volume_exceeds_limit(volume, memory_limit) for volume in volumes):
            print(f"{self._config.configuration:30s}: warning: volume[{volume_name}] is in RAM and may grow beyond the memory limit {memory_limit} (-lr)")

    def create_manifest_job(
        self,
        spec: JobSpec,
        env: dict | None = None,
        template: str = '',
        nodegroup: str = '',
        patch_yaml: str = '',
    ) -> str:
        """Create a Kubernetes job manifest and write it to the experiment path.

        :param spec: The job (name, labels, pod counts); ``spec.template_override``
            takes precedence over ``template``.
        :param env: Extra environment variable dict merged into the job manifest.
        :param template: YAML template filename.
        :param nodegroup: Node selector group key.
        :param patch_yaml: Optional hiyapyco YAML patch string.
        :return: Path to the written YAML manifest file.
        :rtype: str
        """
        if env is None:
            env = {}
        cfg = self._config
        app = spec.app or cfg.appname
        code = str(int(spec.experiment))
        experiment_run = spec.experiment_run or str(cfg.num_experiment_to_apply_done + 1)
        if spec.template_override:
            template = spec.template_override
        jobname = cfg.generate_component_name(
            app=app, component=spec.component, experiment=spec.experiment,
            configuration=spec.configuration, experiment_run=experiment_run,
            client=str(spec.client), benchmark_run=spec.benchmark_run)
        time_now = str(datetime.now())
        time_now_int = int(datetime.timestamp(
            datetime.strptime(time_now, '%Y-%m-%d %H:%M:%S.%f')))
        env = {**self._job_env_defaults(spec, experiment_run), **env}
        cfg.logger.debug(f'ManifestBuilder.create_manifest_job({jobname})')
        cfg.logger.debug(env)
        # Suffixed by benchmark_run (when given) so that two entries sharing the same
        # (app, component, configuration, experiment_run, client) — e.g. two parallel
        # loader entries, always client=1, distinguished only by data_job/benchmark_run,
        # or two parallel benchmarker entries in the same client round — get their own
        # manifest file on disk instead of the later one silently overwriting the earlier
        # one's.
        benchmark_run_suffix = f'-{spec.benchmark_run}' if spec.benchmark_run else ''
        job_experiment = (
            cfg.experiment.path
            + f'/{app}-{spec.component}-{spec.configuration}-{code}-{experiment_run}-{spec.client}{benchmark_run_suffix}.yml'.lower()
        )
        try:
            result = self.get_patched_yaml(
                cfg.experiment.cluster.yamlfolder + template, patch_yaml)
        except yaml.YAMLError as exc:
            print(exc)
        labels = {
            'app': app,
            'component': spec.component,
            'configuration': spec.configuration,
            'connection': spec.connection,
            'dbms': cfg.docker,
            'experiment': str(spec.experiment),
            'client': str(spec.client),
            'experiment_run': str(experiment_run),
            'volume': cfg.volume,
        }
        for dep in result:
            if dep['kind'] != 'Job':
                continue
            dep['metadata']['name'] = jobname
            dep['spec']['completions'] = spec.num_pods
            dep['spec']['parallelism'] = spec.parallelism
            for metadata in (dep['metadata'], dep['spec']['template']['metadata']):
                self._set_job_labels(metadata, labels, time_now_int)
            pod_spec = dep['spec']['template']['spec']
            for cont in pod_spec['containers']:
                cont['env'] = self._merged_env(cont, env, jobname)
            for cont in pod_spec.get('initContainers', []):
                cont['env'] = self._merged_env(cont, env)
            apply_tcp_keepalive(pod_spec)
            # the CA of the SUT's TLS Secret, for clients that need a CA file
            if apply_tls_volume(pod_spec, getattr(cfg, 'tls_secret', '')):
                for cont in pod_spec['containers']:
                    if any(m.get('name') == TLS_VOLUME for m in cont.get('volumeMounts') or []):
                        cont['env'] = ensure_env(cont.get('env'), TLS_ENV, 'true')
            # the private key of the SUT's SSH Secret, for benchmarkers that drive the SUT over SSH
            apply_ssh_volume(pod_spec, getattr(cfg, 'ssh_secret', ''))
            # the SUT's bucket and its keys, for jobs that read or write it
            if cfg.object_storage.bucket is not None and cfg.object_storage_use().jobs:
                apply_object_storage(pod_spec, cfg.object_storage.bucket)
            if len(nodegroup) and nodegroup in cfg.nodes:
                if pod_spec.get('nodeSelector') is None:
                    pod_spec['nodeSelector'] = dict()
                pod_spec['nodeSelector']['type'] = cfg.nodes[nodegroup]
        with open(job_experiment, "w+") as stream:
            try:
                stream.write(yaml.dump_all(result))
            except yaml.YAMLError as exc:
                print(exc)
        return job_experiment

    def _set_job_labels(self, metadata: dict, labels: dict, start_time: int) -> None:
        """Set the labels of a job, or of its pod template: ``labels``, the additional labels, ``start_time``.

        :param metadata: The ``metadata`` of the job or of its pod template.
        :param labels: Labels that name the job.
        :param start_time: Creation time, as Unix seconds.
        """
        for key, value in labels.items():
            metadata['labels'][key] = value
        for label_key, label_value in self._config.additional_labels.items():
            metadata['labels'][label_key] = str(label_value)
        metadata['labels']['start_time'] = str(start_time)

    def _merged_env(self, container: dict, env: dict, jobname: str = '') -> list:
        """Return the ``env`` list of a container with ``env`` merged over the template's.

        :param container: The container of the template.
        :param env: Variables that take precedence over the template's.
        :param jobname: Logged with the merged variables, if given.
        :return: The ``env`` list, values as strings.
        :rtype: list
        """
        env_manifest = {e['name']: e['value'] for e in container['env']}
        env_merged = {**env_manifest, **env}
        if jobname:
            self._config.logger.debug(
                f'ManifestBuilder.create_manifest_job({str(env_merged)})')
        return [{'name': name, 'value': str(value)} for name, value in env_merged.items()]

    def _job_env_defaults(self, spec: JobSpec, experiment_run: str) -> dict:
        """Return the environment every job of the configuration gets (``BEXHOMA_*``, connection, ``client_env``).

        :param spec: The job.
        :param experiment_run: Repetition, 1-based, as string.
        :return: Variable name -> value.
        :rtype: dict
        """
        cfg = self._config
        configuration = spec.configuration
        servicename = cfg.get_service_sut(configuration=configuration)
        env_default = dict()
        env_default['BEXHOMA_HOST'] = servicename
        env_default['BEXHOMA_CLIENT'] = int(cfg.client) - 1
        env_default['BEXHOMA_BENCHMARK_RUN'] = spec.benchmark_run if spec.benchmark_run else '1'
        env_default['BEXHOMA_EXPERIMENT'] = spec.experiment
        env_default['BEXHOMA_CONNECTION'] = configuration
        env_default['BEXHOMA_CONFIGURATION'] = configuration
        env_default['BEXHOMA_SLEEP'] = '60'
        env_default['BEXHOMA_VOLUME'] = cfg.volume
        env_default['BEXHOMA_EXPERIMENT_RUN'] = experiment_run
        env_default['BEXHOMA_PARALLEL'] = str(spec.parallelism)
        env_default['BEXHOMA_NUM_PODS'] = str(spec.num_pods)
        env_default['BEXHOMA_DBMS'] = str(cfg.docker)
        if cfg.num_tenants > 0 and cfg.tenant_per == 'container':
            env_default['BEXHOMA_NUM_PODS_TOTAL'] = str(int(spec.num_pods) * cfg.num_tenants)
        else:
            env_default['BEXHOMA_NUM_PODS_TOTAL'] = str(spec.num_pods)
        env_default['PARALLEL'] = str(spec.parallelism)
        env_default['NUM_PODS'] = str(spec.num_pods)
        name = cfg.generate_component_name(
            app=spec.app or cfg.appname, component='sut', experiment=cfg.get_experiment_name(),
            configuration=configuration)
        name_worker = cfg.get_worker_name()
        name_service_headless = name_worker
        list_of_workers = [f"{name_worker}-{worker}.{name_service_headless}" for worker in range(cfg.num_worker)]
        env_default['BEXHOMA_WORKER_LIST'] = ",".join(list_of_workers)
        env_default['BEXHOMA_WORKER_LIST_SPACE'] = " ".join(list_of_workers)
        env_default['BEXHOMA_SUT_NAME'] = name
        env_default.update(self._connection_env(servicename, list_of_workers))
        if cfg.num_worker > 0:
            env_default['BEXHOMA_WORKER_FIRST'] = f"{name_worker}-{0}.{name_service_headless}"
        env_default.update(cfg.dockertemplate.get('client_env', {}))
        return env_default

    def _connection_env(self, servicename: str, list_of_workers: list) -> dict:
        """Return the connection variables of a job: JDBC URL, driver and credentials, or only credentials.

        :param servicename: Service of the SUT.
        :param list_of_workers: Host names of the workers, for ``BEXHOMA_URL_LIST``.
        :return: Variable name -> value.
        :rtype: dict
        """
        cfg = self._config
        c = cfg.dockertemplate['template']
        if 'JDBC' not in c:
            return {'BEXHOMA_USER': c['auth'][0], 'BEXHOMA_PASSWORD': c['auth'][1]}
        jdbc = c['JDBC']
        timeout = cfg.connection_management['timeout']
        database = jdbc['database'] if 'database' in jdbc else cfg.experiment.volume
        schema = jdbc['schema'] if 'schema' in jdbc else ''
        if cfg.tenant_per == 'schema':
            schema = 'DBMSBENCHMARKER_SCHEMA'
        elif cfg.tenant_per == 'database':
            database = 'DBMSBENCHMARKER_DATABASE'
        values = dict(
            dbname=cfg.experiment.volume,
            DBNAME=cfg.experiment.volume.upper(),
            timout_s=timeout,
            timeout_ms=timeout * 1000,
            namespace=cfg.experiment.cluster.namespace,
            database=database,
            schema=schema,
        )
        return {
            'BEXHOMA_URL': jdbc['url'].format(serverip=servicename, **values),
            'BEXHOMA_URL_LIST': worker_url_list(
                jdbc['url'], list_of_workers, cfg.dockertemplate.get('worker_port'), **values),
            'BEXHOMA_USER': jdbc['auth'][0],
            'BEXHOMA_PASSWORD': jdbc['auth'][1],
            'BEXHOMA_DRIVER': jdbc['driver'],
            'BEXHOMA_DATABASE': database,
            'BEXHOMA_SCHEMA': schema,
            'BEXHOMA_VOLUME': cfg.experiment.volume,
            'BEXHOMA_JAR': jdbc['jar'] if isinstance(jdbc['jar'], str) else jdbc['jar'][0],
        }

    def create_manifest_benchmarking(
        self,
        spec: JobSpec,
        alias: str = '',
        env: dict | None = None,
        template: str = '',
    ) -> str:
        """Create a benchmarker job manifest.

        Template resolution priority: ``spec.template_override`` > ``template`` argument >
        ``self.experiment.jobtemplate_benchmarking`` > default
        ``"jobtemplate-benchmarking-dbmsbenchmarker.yml"``.

        :param spec: The job; ``spec.connection`` is the dbmsbenchmarker
            connection, ``spec.experiment_run`` is always the configuration's
            current repetition.
        :param alias: Alias name forwarded to dbmsbenchmarker.
        :param env: Extra environment variables merged into the job ENV; take
            precedence over :attr:`SutConfiguration.benchmarking_parameters` on
            conflict, so a non-primary round entry (e.g. a benchmark registered
            via ``experiment.add_benchmark()`` alongside the primary, such as a
            co-running benchmark of the same or a different tool) can
            override a shared default like ``SF`` instead of inheriting a value
            that may not even be valid for its own tool's format.
        :param template: Optional YAML template filename override.
        :return: Path to the written YAML manifest file.
        :rtype: str
        """
        if env is None:
            env = {}
        cfg = self._config
        connection, parallelism, num_pods = spec.connection, spec.parallelism, spec.num_pods
        code = str(int(spec.experiment))
        spec = replace(spec, app=spec.app or cfg.appname,
                       experiment_run=str(cfg.num_experiment_to_apply_done + 1))
        cfg.logger.debug('ManifestBuilder.create_manifest_benchmarking()')
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        now_string = now.strftime('%Y-%m-%d %H:%M:%S')
        base_env = {
            'BEXHOMA_TIME_NOW': now_string,
            'BEXHOMA_TIME_START': 0,
            'DBMSBENCHMARKER_CLIENT': str(parallelism),
            'DBMSBENCHMARKER_PODS': str(num_pods),
            'DBMSBENCHMARKER_CODE': code,
            'DBMSBENCHMARKER_CONNECTION': connection,
            'BEXHOMA_CONNECTION': connection,
            'DBMSBENCHMARKER_SLEEP': str(60),
            'DBMSBENCHMARKER_ALIAS': alias,
        }
        env = {**base_env, **cfg.loading_parameters, **cfg.benchmarking_parameters, **env}
        if len(template) == 0:
            if len(cfg.experiment.jobtemplate_benchmarking) > 0:
                template = cfg.experiment.jobtemplate_benchmarking
            else:
                template = "jobtemplate-benchmarking-dbmsbenchmarker.yml"
        return self.create_manifest_job(
            spec, env=env, template=template, nodegroup='benchmarking', patch_yaml=cfg.benchmarking_patch)

    def create_manifest_loading(
        self,
        spec: JobSpec,
        env: dict | None = None,
    ) -> str:
        """Create a loading job manifest.

        Template resolution priority: ``spec.template_override`` > ``self.jobtemplate_loading``
        (config-level) > ``self.experiment.jobtemplate_loading`` (experiment-level) >
        default ``"jobtemplate-loading.yml"``.

        :param spec: The job; ``spec.benchmark_run`` is the loader (``data_job``).
            Empty ``app``, ``configuration`` and ``experiment`` are the
            configuration's; the connection is the configuration, the client
            ``'1'`` and the repetition the configuration's current one.
        :param env: Extra environment variables merged into the job ENV; take
            precedence over :attr:`SutConfiguration.loading_parameters` on conflict,
            so a non-primary :class:`~bexhoma.configurations.loading.LoadingCoordinator`
            entry (see :meth:`SutConfiguration.add_loading_parameters`) does not
            inherit the primary entry's env vars where they collide.
        :return: Path to the written YAML manifest file.
        :rtype: str
        """
        if env is None:
            env = {}
        cfg = self._config
        spec = replace(
            spec, app=spec.app or cfg.appname, configuration=spec.configuration or cfg.configuration,
            experiment=spec.experiment or cfg.code, experiment_run=str(cfg.num_experiment_to_apply_done + 1),
            connection=cfg.configuration, client='1')
        cfg.logger.debug('ManifestBuilder.create_manifest_loading()')
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        now_string = now.strftime('%Y-%m-%d %H:%M:%S')
        base_env = {
            'BEXHOMA_TIME_NOW': now_string,
            'BEXHOMA_TIME_START': 0,
        }
        if len(cfg.loading_parameters):
            cfg.connection_parameter['loading_parameters'] = cfg.loading_parameters
        env = {**base_env, **cfg.loading_parameters, **env}
        cfg.logger.debug(f"create_manifest_loading:env={env}")
        template = "jobtemplate-loading.yml"
        if len(cfg.experiment.jobtemplate_loading) > 0:
            template = cfg.experiment.jobtemplate_loading
        if len(cfg.jobtemplate_loading) > 0:
            template = cfg.jobtemplate_loading
        return self.create_manifest_job(
            spec, env=env, template=template, nodegroup='loading', patch_yaml=cfg.loading_patch)
