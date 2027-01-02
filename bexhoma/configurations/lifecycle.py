"""SUT and auxiliary component lifecycle management for bexhoma configurations."""
from __future__ import annotations

import copy
import re
import textwrap
from typing import Any, TYPE_CHECKING, cast

import yaml

from bexhoma import console
from ..__version__ import __version__
from ..object_storage import LABEL_VOLUME_SIZE, PAIR_LABEL, Bucket, ObjectStorageUse, apply_object_storage
from ..ssh import SSH_COMPONENT, apply_ssh_volume, build_ssh_secret
from ..tls import TLS_COMPONENT, apply_tls_volume, build_tls_secret

if TYPE_CHECKING:
    from .base import SutConfiguration

__all__ = ['LifecycleManager', 'sum_requested_resources', 'pin_pods_to_nodes']

#: Node label that names a node (``-rnn``, ``-rnw``).
HOSTNAME_LABEL = 'kubernetes.io/hostname'


def pin_pods_to_nodes(pod_spec: dict, nodes: list, match_labels: dict) -> None:
    """Restrict a pod template to some nodes and spread its pods evenly over them.

    Sets a required ``nodeAffinity`` (``kubernetes.io/hostname In nodes``) and a
    ``topologySpreadConstraint`` (``maxSkew: 1`` over hostnames, ``DoNotSchedule``)
    for the pods selected by ``match_labels``. Other affinity rules of the
    template (e.g. a soft ``podAntiAffinity``) stay.

    :param pod_spec: ``spec.template.spec`` of a StatefulSet.
    :param nodes: Node names (``-rnw``).
    :param match_labels: Labels that select this component's pods.
    """
    affinity = pod_spec.get('affinity') or {}
    affinity['nodeAffinity'] = {
        'requiredDuringSchedulingIgnoredDuringExecution': {
            'nodeSelectorTerms': [{
                'matchExpressions': [{'key': HOSTNAME_LABEL, 'operator': 'In', 'values': list(nodes)}],
            }],
        },
    }
    pod_spec['affinity'] = affinity
    constraints = [c for c in (pod_spec.get('topologySpreadConstraints') or [])
                   if c.get('topologyKey') != HOSTNAME_LABEL]
    constraints.append({
        'maxSkew': 1,
        'topologyKey': HOSTNAME_LABEL,
        'whenUnsatisfiable': 'DoNotSchedule',
        'labelSelector': {'matchLabels': dict(match_labels)},
    })
    pod_spec['topologySpreadConstraints'] = constraints

#: Service port names kept even when monitoring is inactive, since they carry
#: SUT connectivity rather than monitoring traffic.
SERVICE_PORT_NAMES_ALWAYS_KEPT = ('port-dbms', 'port-bus', 'port-web')

#: Init containers that have nothing to do with the storage volume: they stay
#: in a SUT without one. ``include-client`` brings a client the DBMS image lacks.
INIT_CONTAINERS_WITHOUT_STORAGE = ('include-client',)


def init_containers_without_storage(init_containers: list) -> list:
    """
    Return the init containers a SUT without a storage volume keeps.

    :param init_containers: ``initContainers`` of a pod spec.
    :return: The entries named in :data:`INIT_CONTAINERS_WITHOUT_STORAGE`.
    """
    return [c for c in init_containers if c['name'] in INIT_CONTAINERS_WITHOUT_STORAGE]


def record_manifest_containers(deployment_infos: dict, manifest: list) -> None:
    """
    Record the init containers and the Jobs of a final SUT manifest in ``deployment_infos``.

    Read from the manifest as it is deployed, after every edit (e.g. a SUT
    without storage keeps only some init containers). For each Deployment and
    StatefulSet already in ``deployment_infos``, sets ``init_containers``;
    ``containers`` (regular containers only) stays as recorded while editing.
    Each Job is recorded under ``deployment_infos['job'][<component label>]``
    with ``name``, ``containers`` and ``init_containers``. A Job's pods may
    carry the same component label as a StatefulSet's, so they are told apart
    by the Job's name. The init jobs of the clusters have ``component=init``.

    :param deployment_infos: :attr:`SutConfiguration.deployment_infos`, changed in place.
    :param manifest: The parsed objects of the manifest.
    """
    deployment_infos['job'] = {}
    kinds = {'Deployment': 'deployment', 'StatefulSet': 'statefulset'}
    for obj in manifest:
        if not isinstance(obj, dict) or obj.get('kind') not in ('Deployment', 'StatefulSet', 'Job'):
            continue
        component = (obj.get('metadata', {}).get('labels') or {}).get('component', '')
        pod_spec = obj.get('spec', {}).get('template', {}).get('spec', {}) or {}
        init_containers = [c['name'] for c in (pod_spec.get('initContainers') or [])]
        if obj['kind'] == 'Job':
            deployment_infos['job'][component] = {
                'name': obj['metadata']['name'],
                'containers': [c['name'] for c in (pod_spec.get('containers') or [])],
                'init_containers': init_containers,
            }
        elif component in deployment_infos.get(kinds[obj['kind']], {}):
            deployment_infos[kinds[obj['kind']]][component]['init_containers'] = init_containers


def blackbox_targets(application_monitoring: dict, tenant_per: str, num_tenants: int) -> str:
    """
    Return the blackbox probe targets of the application monitoring of a SUT.

    One target for the database named by ``blackbox_database`` of the DBMS's
    ``monitor`` entry in ``cluster.config``, plus one per tenant database
    (``tenant_<i>``) of a SUT with a database per tenant.

    :param application_monitoring: The DBMS's ``monitor.<component>`` entry (``blackbox_target``,
        ``blackbox_database``).
    :param tenant_per: ``'database'`` when every tenant has its own database.
    :param num_tenants: Number of tenants.
    :return: The targets as the Prometheus ``targets`` list items, one per line.
    :rtype: str
    """
    blackbox_target = application_monitoring['blackbox_target']
    targets = "\n          - " + blackbox_target.format(database=application_monitoring['blackbox_database']) + "\n"
    if tenant_per == 'database' and num_tenants > 0:
        connections = [
            "          - " + blackbox_target.format(database=f'tenant_{i}')
            for i in range(num_tenants)
        ]
        targets += "\n".join(connections)
    return targets


def selects_bexhoma_pods(scrape_job: dict, app: str) -> bool:
    """Tell whether a Prometheus discovery job selects pods that bexhoma deployed.

    bexhoma labels every pod it deploys with ``app: <app>``, and such a job keeps
    only pods with that label. A job that keeps another ``app``, or does not look at
    the label, selects pods something else deployed (e.g. a Helm chart), which do
    not carry bexhoma's labels ``experiment`` and ``configuration``.

    :param scrape_job: An entry of Prometheus' ``scrape_configs``.
    :param app: App label of bexhoma's pods.
    :return: True if a ``keep`` rule of the job asks for the app label ``app``.
    :rtype: bool
    """
    for rule in scrape_job.get('relabel_configs') or []:
        labels = rule.get('source_labels') or []
        if rule.get('action') != 'keep' or '__meta_kubernetes_pod_label_app' not in labels:
            continue
        # the regex is matched against the label values joined by the separator
        values = str(rule.get('regex', '')).split(rule.get('separator', ';'))
        if len(values) != len(labels):
            continue
        try:
            if re.fullmatch(values[labels.index('__meta_kubernetes_pod_label_app')], app):
                return True
        except re.error:
            continue
    return False


def scope_discovery_jobs(discovery_config: str, app: str, experiment: str, configuration: str) -> tuple:
    """Limit the discovery jobs of an application monitoring to the pods of one configuration.

    Every SUT has its own Prometheus, but a ``discovery_config`` selects pods by
    ``app``, ``component`` and ``dbms`` only, so it also finds the pods of other
    experiments and configurations of the same DBMS in the namespace. A ``keep``
    rule on the labels ``experiment`` and ``configuration`` is put first in every
    job that selects pods of bexhoma (:func:`selects_bexhoma_pods`). By label, not by
    pod name: StatefulSets with persistent storage are not named by the experiment.

    :param discovery_config: Filled ``discovery_config``, a list of scrape jobs as YAML.
    :param app: App label of bexhoma's pods.
    :param experiment: Experiment code.
    :param configuration: DBMS configuration name.
    :return: ``(scrape jobs as YAML starting with a newline, names of the discovery jobs left as they are)``.
    :rtype: tuple
    """
    jobs = yaml.safe_load(discovery_config) or []
    foreign = []
    scoped = False
    for job in jobs:
        if 'kubernetes_sd_configs' not in job:
            continue
        if not selects_bexhoma_pods(job, app):
            foreign.append(job['job_name'])
            continue
        # '.' is the only special character a label value can have; [.] needs no
        # backslash, which the shell writing the configuration could interpret
        job['relabel_configs'].insert(0, {
            'source_labels': ['__meta_kubernetes_pod_label_experiment', '__meta_kubernetes_pod_label_configuration'],
            'regex': f"{experiment};{configuration}".replace('.', '[.]'),
            'action': 'keep'})
        scoped = True
    if not scoped:
        return discovery_config, foreign
    text = yaml.safe_dump(jobs, sort_keys=False, width=float('inf'))
    return '\n' + textwrap.indent(text, '  ').rstrip('\n'), foreign


def initial_cluster_members(name: str, count: int, port: int, scheme: str = 'http') -> str:
    """
    Return the member list of a DBMS component that bootstraps as a cluster.

    Each member is ``<name>-<i>=<scheme>://<name>-<i>.<name>:<port>`` (the stateful set's
    pods behind its headless service of the same name), comma separated.

    :param name: Name of the component's stateful set (and of its headless service).
    :param count: Number of members.
    :param port: Peer port of the members.
    :param scheme: URL scheme of the peer address.
    :return: The members, comma separated.
    :rtype: str
    """
    return ",".join(
        f"{name}-{i}={scheme}://{name}-{i}.{name}:{port}"
        for i in range(count))


def sum_requested_resources(docs: list) -> dict:
    """Sum the requested CPU and RAM of the ``dbms`` containers of a SUT manifest.

    Counts the Deployments and StatefulSets of the manifest, each times its
    replicas, so a cluster DBMS reports what it holds in total (e.g. 3 TiKV
    plus 3 PD plus the SQL pod), not only the SUT pod.

    :param docs: Parsed manifest documents as written by ``start_sut``.
    :return: ``{'cpu': cores, 'memory_gib': GiB, 'pods': n, 'components': {component: {...}}}``.
    :rtype: dict
    """
    from ..spec import SpecError, parse_cpu_quantity, parse_memory_quantity
    total: dict[str, Any] = {'cpu': 0.0, 'memory_gib': 0.0, 'pods': 0, 'components': {}}
    for doc in docs:
        if not isinstance(doc, dict) or doc.get('kind') not in ('Deployment', 'StatefulSet'):
            continue
        replicas = int((doc.get('spec') or {}).get('replicas', 1) or 0)
        component = ((doc.get('metadata') or {}).get('labels') or {}).get('component', '')
        containers = (((doc.get('spec') or {}).get('template') or {}).get('spec') or {}).get('containers') or []
        for c in containers:
            if c.get('name') != 'dbms':
                continue
            requests = ((c.get('resources') or {}).get('requests')) or {}
            try:
                cpu = parse_cpu_quantity(requests['cpu']) if requests.get('cpu') else 0.0
                memory = parse_memory_quantity(requests['memory']) / 1024 ** 3 if requests.get('memory') else 0.0
            except SpecError:
                cpu, memory = 0.0, 0.0
            entry = total['components'].setdefault(
                component, {'replicas': 0, 'cpu': 0.0, 'memory_gib': 0.0})
            entry['replicas'] += replicas
            entry['cpu'] = round(entry['cpu'] + cpu * replicas, 2)
            entry['memory_gib'] = round(entry['memory_gib'] + memory * replicas, 2)
            total['cpu'] += cpu * replicas
            total['memory_gib'] += memory * replicas
            total['pods'] += replicas
    total['cpu'] = round(total['cpu'], 2)
    total['memory_gib'] = round(total['memory_gib'], 2)
    return total


def component_labels_of_manifest(file_path: str) -> tuple:
    """Return the ``component`` labels of the Deployments, StatefulSets and PVCs of a manifest file.

    :param file_path: The SUT template.
    :return: ``(deployments, statefulsets, pvcs)``, lists of component labels in the order of the file.
    :rtype: tuple
    """
    deployments = []
    statefulsets = []
    pvcs = []
    with open(file_path, 'r') as yaml_file:
        docs = yaml.safe_load_all(yaml_file)
        for doc in docs:
            if not isinstance(doc, dict):
                continue
            kind = doc.get('kind')
            metadata = doc.get('metadata', {})
            labels = metadata.get('labels', {})
            label_component = labels.get('component')
            if label_component:
                if kind == 'Deployment':
                    deployments.append(label_component)
                elif kind == 'StatefulSet':
                    statefulsets.append(label_component)
                elif kind == 'PersistentVolumeClaim':
                    pvcs.append(label_component)
    return deployments, statefulsets, pvcs


def components_with_claims(file_path: str) -> set:
    """Return the ``component`` labels of the StatefulSets of a manifest file that claim volumes.

    :param file_path: The SUT template.
    :return: Component labels; without the StatefulSets that have no volumes.
    :rtype: set
    """
    with open(file_path, 'r') as yaml_file:
        return {doc['metadata']['labels']['component'] for doc in yaml.safe_load_all(yaml_file)
                if isinstance(doc, dict) and doc.get('kind') == 'StatefulSet'
                and doc['spec'].get('volumeClaimTemplates')}


def merge_env(env_list: list, env: dict) -> None:
    """Set environment variables in a container's ``env`` list, replacing a value of the same name.

    :param env_list: The ``env`` list of a container, changed in place.
    :param env: Name -> value; values are written as strings.
    """
    for i_env, e in env.items():
        index_of_env = next((i for i, d in enumerate(env_list) if d.get('name') == i_env), -1)
        if index_of_env >= 0:
            env_list[index_of_env]['value'] = str(e)
        else:
            env_list.append({'name': i_env, 'value': str(e)})


def worker_addresses(name: str, count: int, port: str = '') -> list:
    """Addresses of the pods of a StatefulSet behind its headless service of the same name.

    :param name: Name of the StatefulSet and its headless service.
    :param count: Number of pods.
    :param port: Suffix appended to each address, e.g. ``':2379'``.
    :rtype: list
    """
    return [f"{name}-{worker}.{name}{port}" for worker in range(count)]


def switched_off_components(manifest: list, resources: dict) -> set:
    """StatefulSet components of a SUT template that this configuration does not deploy.

    A component whose StatefulSet has ``replicas: 0`` in the template is optional: it is
    deployed only when ``replicas_<component>`` is set (above 0). So a configuration that does not
    know the component never gets it with the number of workers. ``replicas_<component>`` 0
    switches off any component.

    :param manifest: All documents of the template.
    :param resources: ``cfg.resources``.
    :return: ``component`` labels.
    :rtype: set
    """
    off = set()
    for doc in manifest:
        if not isinstance(doc, dict) or doc.get('kind') != 'StatefulSet':
            continue
        component = doc['metadata']['labels']['component']
        default = 0 if doc['spec'].get('replicas') == 0 else None
        if resources.get(f'replicas_{component}', default) == 0:
            off.add(component)
    return off


def requested_resource(resources: dict, kind: str, name: str):
    """Return a value of a resources dict, e.g. ``resources['requests']['cpu']``, or 0 if it is not set.

    :param resources: A dict like ``cfg.resources``.
    :param kind: ``'requests'`` or ``'limits'``.
    :param name: ``'cpu'``, ``'memory'`` or ``'gpu'``.
    """
    if kind in resources and name in resources[kind]:
        return resources[kind][name]
    return 0


def set_container_resources(container_resources: dict, resources: dict) -> None:
    """Set CPU and memory requests and limits of a container; a value of ``"0"`` leaves it out.

    :param container_resources: The container's ``resources``, with ``requests`` and ``limits``; changed in place.
    :param resources: The requested values, like ``cfg.resources``; missing values are 0.
    """
    req_cpu = requested_resource(resources, 'requests', 'cpu')
    req_mem = requested_resource(resources, 'requests', 'memory')
    limit_cpu = requested_resource(resources, 'limits', 'cpu')
    limit_mem = requested_resource(resources, 'limits', 'memory')
    container_resources['requests']['cpu'] = req_cpu
    container_resources['limits']['cpu'] = limit_cpu
    container_resources['requests']['memory'] = req_mem
    container_resources['limits']['memory'] = limit_mem
    if limit_cpu == "0":
        del container_resources['limits']['cpu']
    if limit_mem == "0":
        del container_resources['limits']['memory']
    if req_cpu == "0":
        del container_resources['requests']['cpu']
    if req_mem == "0":
        del container_resources['requests']['memory']


#: Labels of a loaded volume that a SUT started on it takes over.
LOADED_PVC_LABELS_COPIED = (
    'loaded', 'schema', 'data', 'index',
    'time_loading', 'time_loading_start', 'time_loading_end',
    'time_schema', 'time_data', 'time_index',
    'time_generated', 'time_ingested',
    'time_initconstraints', 'time_initindexes', 'time_initschema',
    'time_initstatistics',
)


class SutStart:
    """The values one :meth:`LifecycleManager.start_sut` works with, shared by its steps."""

    def __init__(self, app: str, component: str, experiment: str, configuration: str) -> None:
        #: labels and names
        self.app = app
        self.component = component
        self.experiment = experiment
        self.configuration = configuration
        #: storage
        self.storage_configuration = ''
        self.use_storage = False
        self.use_ramdisk = False
        self.use_data = False
        #: names of the SUT's objects
        self.name = ''
        self.name_pvc = ''
        self.name_pool = ''
        self.name_worker = ''
        #: name of a Job of the SUT: the last StatefulSet whose environment was set
        self.name_job = ''
        #: environment of all containers
        self.env: dict = {}
        self.store_args = True
        #: labels copied from a loaded volume, [] if there is none
        self.labels_on_existing_pvc: list = []


class LifecycleManager:
    """Manages SUT, monitoring, loading start/stop and port forwarding.

    :param config: The parent configuration this manager belongs to.
    :type config: SutConfiguration
    """

    def __init__(self, config: SutConfiguration) -> None:
        """Initialise with a back-reference to the parent configuration.

        :param config: Parent :class:`SutConfiguration` instance.
        :type config: SutConfiguration
        """
        self._config = config

    def create_monitoring(
        self,
        app: str = '',
        component: str = 'monitoring',
        experiment: str = '',
        configuration: str = '',
    ) -> str:
        """Generate the monitoring component name.

        :param app: App label.
        :param component: Component label (default ``'monitoring'``).
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        :return: Generated component name string.
        :rtype: str
        """
        cfg = self._config
        name = cfg.generate_component_name(
            app=app, component=component,
            experiment=experiment, configuration=configuration)
        cfg.logger.debug(f"LifecycleManager.create_monitoring({name})")
        return name

    def get_deployment_component(self, container: str) -> str:
        """Find the first deployment/statefulset that contains a container with the given name.

        :param container: Container name to search for.
        :return: Component name that owns the container, or empty string if not found.
        :rtype: str
        """
        cfg = self._config
        for name, deployment in cfg.deployment_infos['deployment'].items():
            if 'containers' in deployment and container in deployment['containers']:
                return name
        for name, statefulset in cfg.deployment_infos['statefulset'].items():
            if 'containers' in statefulset and container in statefulset['containers']:
                return name
        return ""

    def start_monitoring(
        self,
        app: str = '',
        component: str = 'monitoring',
        experiment: str = '',
        configuration: str = '',
    ) -> None:
        """Start a Prometheus monitoring deployment for this configuration.

        It scrapes the application exporters (``-ma``) and, when the cluster has
        no preinstalled Prometheus, the cAdvisor daemonset bexhoma deployed.
        System metrics never come from a container inside the SUT pod.

        :param app: App label.
        :param component: Component label (default ``'monitoring'``).
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        """
        cfg = self._config
        if not cfg.experiment.monitoring_active or (
                cfg.experiment.cluster.components.monitor_cluster_exists
                and not cfg.monitor_app_active):
            return
        if len(app) == 0:
            app = cfg.appname
        if len(configuration) == 0:
            configuration = cfg.configuration
        if len(experiment) == 0:
            experiment = cfg.code
        deployment_template = 'deploymenttemplate-bexhoma-prometheus.yml'
        name = self.create_monitoring(app, component, experiment, configuration)
        name_sut = self.create_monitoring(app, 'sut', experiment, configuration)
        self.create_monitoring(app, 'pool', experiment, configuration)
        if 'monitor' in cfg.dockertemplate and 'component' in cfg.dockertemplate['monitor']:
            name_monitor_application_component = cfg.dockertemplate['monitor']['component']
        else:
            name_monitor_application_component = 'sut'
        name_monitor_application = self.create_monitoring(
            app, name_monitor_application_component, experiment, configuration)
        if cfg.experiment.cluster.monitor_cluster_active:
            console.info(f"{configuration:30s}: wants to monitor all components in cluster")
        if not cfg.experiment.cluster.components.monitor_cluster_exists:
            console.info(f"{configuration:30s}: cannot rely on preinstalled monitoring")
        console.info(f"{configuration:30s}: starts monitoring with prometheus pod")
        deployment_experiment = cfg.experiment.path + f'/{name}.yml'
        prometheus_config = self._prometheus_config(
            configuration, name_sut, name_monitor_application, app, experiment)
        labels = {
            'app': app,
            'component': component,
            'configuration': configuration,
            'dbms': cfg.docker,
            'experiment': experiment,
            'volume': cfg.volume,
        }
        with open(cfg.experiment.cluster.yamlfolder + deployment_template) as stream:
            result = list(yaml.safe_load_all(stream))
        for dep in result:
            self._patch_monitoring_doc(dep, name, labels, configuration, name_sut, prometheus_config)
        with open(deployment_experiment, "w+") as stream:
            stream.write(yaml.dump_all(result))
        cfg.logger.debug("Deploy " + deployment_template)
        cfg.experiment.cluster.create_object_from_file(deployment_experiment)

    def _patch_monitoring_doc(self, dep: dict, name: str, labels: dict, configuration: str, name_sut: str,
                              prometheus_config: str) -> None:
        """Name and label a document of the Prometheus template; the Deployment also gets its env and node.

        :param dep: A document of the template.
        :param name: Name of the monitoring component.
        :param labels: Labels of the monitoring component.
        :param configuration: DBMS configuration name.
        :param name_sut: Name of the SUT service.
        :param prometheus_config: Prometheus configuration (``BEXHOMA_WORKERS``).
        """
        cfg = self._config
        if dep['kind'] == 'Service':
            dep['metadata']['name'] = name
            dep['metadata']['labels'].update(labels)
            dep['spec']['selector'] = dep['metadata']['labels'].copy()
        if dep['kind'] != 'Deployment':
            return
        dep['metadata']['name'] = name
        dep['metadata']['labels'].update({**labels, 'experiment': str(labels['experiment'])})
        dep['spec']['template']['metadata']['labels'] = dep['metadata']['labels'].copy()
        dep['spec']['selector']['matchLabels'] = dep['metadata']['labels'].copy()
        values = {'BEXHOMA_SERVICE': name_sut, 'DBMSBENCHMARKER_CONFIGURATION': configuration,
                  'BEXHOMA_WORKERS': prometheus_config}
        for env_item in dep['spec']['template']['spec']['containers'][0]['env']:
            if env_item['name'] in values:
                env_item['value'] = values[env_item['name']]
            cfg.logger.debug(f'LifecycleManager.start_monitoring({str(env_item)})')
        if 'monitoring' in cfg.nodes:
            pod_spec = dep['spec']['template']['spec']
            if pod_spec.get('nodeSelector') is None:
                pod_spec['nodeSelector'] = dict()
            pod_spec['nodeSelector']['type'] = cfg.nodes['monitoring']

    def _prometheus_config(self, configuration: str, name_sut: str, name_monitor_application: str, app: str,
                           experiment: str) -> str:
        """Return the Prometheus configuration of the monitoring: the application exporters and cAdvisor.

        :param configuration: DBMS configuration name.
        :param name_sut: Name of the SUT service.
        :param name_monitor_application: Name of the component the application exporter runs in.
        :param app: App label.
        :param experiment: Experiment code.
        :return: The configuration, ``scrape_configs: []`` when there is nothing to scrape.
        :rtype: str
        """
        cfg = self._config
        prometheus_config = """global:
  scrape_interval: 15s

scrape_configs:"""
        if cfg.monitor_app_active and 'monitor' in cfg.dockertemplate:
            prometheus_config += self._app_scrape_configs(
                configuration, name_sut, name_monitor_application, app, experiment)
        if not cfg.experiment.cluster.components.monitor_cluster_exists:
            # no preinstalled Prometheus: scrape the cAdvisor daemonset bexhoma deployed
            endpoints_cluster = cfg.experiment.cluster.api.get_service_endpoints(
                service_name="bexhoma-service-monitoring-default")
            for endpoint in endpoints_cluster:
                console.info(f"{configuration:30s}: found monitoring endpoint (cAdvisor) for monitoring {endpoint} (added to Prometheus) of daemonset")
                prometheus_config += f"""
  - job_name: 'monitor-cadvisor-{endpoint}'
    scrape_interval: {cfg.prometheus_interval}
    scrape_timeout: {cfg.prometheus_timeout}
    static_configs:
      - targets: ['{endpoint}:9300']"""
        if prometheus_config.endswith('scrape_configs:'):
            prometheus_config += ' []'
        return prometheus_config

    def _app_scrape_configs(self, configuration: str, name_sut: str, name_monitor_application: str, app: str,
                            experiment: str) -> str:
        """Return the scrape jobs of the application exporters (``monitor`` of the DBMS, ``-ma``).

        :param configuration: DBMS configuration name.
        :param name_sut: Name of the SUT service.
        :param name_monitor_application: Name of the component the application exporter runs in.
        :param app: App label.
        :param experiment: Experiment code.
        :return: The scrape jobs, each starting with a newline.
        :rtype: str
        """
        cfg = self._config
        prometheus_config = ''
        for monitor_component, application_monitoring in cfg.dockertemplate['monitor'].items():
            if monitor_component in getattr(cfg, 'components_off', ()):
                continue
            console.info(f"{configuration:30s}: need application monitoring for {monitor_component}")
            if ('discovery' in application_monitoring
                    and application_monitoring['discovery']
                    and 'discovery_config' in application_monitoring
                    and len(application_monitoring['discovery_config']) > 0):
                discovery_config = application_monitoring['discovery_config'].format(
                    namespace=cfg.experiment.namespace,
                    master=name_sut,
                    prometheus_interval=cfg.prometheus_interval,
                    prometheus_timeout=cfg.prometheus_timeout)
                discovery_config, foreign_jobs = scope_discovery_jobs(
                    discovery_config, app, experiment, configuration)
                for job_name in foreign_jobs:
                    console.info(f"{configuration:30s}: scrape job {job_name} selects pods not deployed by bexhoma, "
                                 "it is not limited to this experiment")
                prometheus_config += discovery_config
            elif ('blackbox' in application_monitoring
                  and application_monitoring['blackbox']):
                app_monitor_targets = blackbox_targets(
                    application_monitoring, cfg.tenant_per, cfg.num_tenants)
                prometheus_config += f"""
  - job_name: 'monitor-app'
    scrape_interval: {cfg.prometheus_interval}
    scrape_timeout: {cfg.prometheus_timeout}
    metrics_path: /probe
    static_configs:
      - targets: {app_monitor_targets}
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        regex: .*@([^:/]+:\\d+)/.*
        replacement: ${{1}}
        target_label: instance
      - target_label: __address__
        replacement: {name_monitor_application}:9500"""
            elif ('headless' in application_monitoring
                  and application_monitoring['headless']):
                for endpoint in cfg.get_worker_endpoints():
                    console.info(f"{configuration:30s}: found worker endpoint for application monitoring {endpoint} (added to Prometheus)")
                    prometheus_config += f"""
  - job_name: 'monitor-app-{endpoint}'
    scrape_interval: {cfg.prometheus_interval}
    scrape_timeout: {cfg.prometheus_timeout}
    metrics_path: /_status/vars
    static_configs:
      - targets: ['{endpoint}:8080']"""
            else:
                prometheus_config += """
  - job_name: 'monitor-app'
    scrape_interval: {prometheus_interval}
    scrape_timeout: {prometheus_timeout}
    static_configs:
      - targets:
          - {master}:9500
        labels:
          app: {app_label}""".format(
                    master=name_sut,
                    app_label=cfg.docker.lower() + '-app',
                    prometheus_interval=cfg.prometheus_interval,
                    prometheus_timeout=cfg.prometheus_timeout)
        return prometheus_config

    def stop_monitoring(
        self,
        app: str = '',
        component: str = 'monitoring',
        experiment: str = '',
        configuration: str = '',
    ) -> None:
        """Stop a monitoring deployment and remove its service.

        :param app: App label.
        :param component: Component label (default ``'monitoring'``).
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        """
        cfg = self._config
        if len(app) == 0:
            app = cfg.appname
        if len(configuration) == 0:
            configuration = cfg.configuration
        if len(experiment) == 0:
            experiment = cfg.code
        deployments = cfg.experiment.cluster.api.get_deployments(
            app=app, component=component, experiment=experiment, configuration=configuration)
        for deployment in deployments:
            cfg.experiment.cluster.delete_deployment(deployment)
        services = cfg.experiment.cluster.api.get_services(
            app=app, component=component, experiment=experiment, configuration=configuration)
        for service in services:
            cfg.experiment.cluster.delete_service(service)

    def stop_maintaining(
        self,
        app: str = '',
        component: str = 'maintaining',
        experiment: str = '',
        configuration: str = '',
    ) -> None:
        """Stop a maintaining job and remove all its pods.

        :param app: App label.
        :param component: Component label (default ``'maintaining'``).
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        """
        cfg = self._config
        if len(app) == 0:
            app = cfg.appname
        if len(configuration) == 0:
            configuration = cfg.configuration
        if len(experiment) == 0:
            experiment = cfg.code
        jobs = cfg.experiment.cluster.jobs.get_jobs(app, component, experiment, configuration)
        for job in jobs:
            success = cfg.experiment.cluster.jobs.get_job_status(job)
            console.info(job, success)
            cfg.experiment.cluster.jobs.delete_job(job)
        pods = cfg.experiment.cluster.jobs.get_job_pods(app, component, experiment, configuration)
        for pod in pods:
            status = cfg.experiment.cluster.api.get_pod_status(pod)
            console.info(pod, status)
            containers = cfg.experiment.cluster.api.get_pod_containers(pod)
            for container in containers:
                stdout = cfg.experiment.cluster.api.pod_log(pod=pod, container=container)
                filename_log = cfg.path + '/' + pod + '.' + container + '.log'
                with open(filename_log, "w", encoding='utf-8') as log_file:
                    log_file.write(stdout)
            cfg.experiment.cluster.delete_pod(pod)

    def _capture_loading_diagnostics(
        self,
        app: str = '',
        component: str = 'loading',
        experiment: str = '',
        configuration: str = '',
    ) -> None:
        """Store loader, SUT and init job diagnostics while their Kubernetes objects exist.

        :param app: App label.
        :param component: Loading component label.
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        """
        cfg = self._config
        app = app or cfg.appname
        configuration = configuration or cfg.configuration
        experiment = experiment or cfg.code
        cluster = cfg.experiment.cluster

        jobs = cluster.jobs.get_jobs(app, component, experiment, configuration) or []
        for job in jobs:
            if not cluster.archive.job_description_exists(job):
                cluster.archive.store_job_description(job)

        loader_pods = cluster.jobs.get_job_pods(
            app, component, experiment, configuration
        ) or []
        sut_pods = cluster.api.get_pods(
            app=app, component='sut', experiment=experiment,
            configuration=configuration,
        ) or []
        run_number = cfg.num_experiment_to_apply_done + 1
        diagnostic_pods = (
            [(pod, None) for pod in loader_pods]
            + [(pod, run_number) for pod in sut_pods]
        )
        for pod, number in diagnostic_pods:
            for container in cluster.api.get_pod_containers(pod) or []:
                if container and (
                    number is not None
                    or not cluster.archive.pod_log_exists(pod, container)
                ):
                    cluster.archive.store_pod_log(
                        pod_name=pod, container=container, number=number
                    )
            if number is not None:
                # A SUT that crashed during loading restarted empty; only the
                # previous instance's log says why it crashed.
                cluster.archive.store_previous_pod_logs(pod_name=pod, number=number)
            if number is not None or not cluster.archive.pod_description_exists(pod):
                cluster.archive.store_pod_description(pod_name=pod, number=number)
        self._capture_init_job_diagnostics(app=app, experiment=experiment, configuration=configuration)

    def _capture_init_job_diagnostics(self, app: str, experiment: str, configuration: str) -> None:
        """Store the description of an init job that has not succeeded, and logs and descriptions of its pods.

        They say why a cluster was not formed: the job failed, or still waits
        when the experiment ends. Nothing is asked for a DBMS whose manifest has
        no init job. File names as in :meth:`MainLoop._store_init_job_pods`, so
        a pod is stored once.

        :param app: App label.
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        """
        cfg = self._config
        if 'init' not in getattr(cfg, 'deployment_infos', {}).get('job', {}):
            return
        cluster = cfg.experiment.cluster
        for job in cluster.jobs.get_jobs(
                app=app, component='init', experiment=experiment, configuration=configuration) or []:
            if cluster.jobs.get_job_status(job):
                continue
            cluster.archive.store_job_description(job)
            for pod in cluster.jobs.get_job_pods(
                    app=app, component='init', experiment=experiment, configuration=configuration, jobname=job) or []:
                # a pending pod has no log yet, its description says why
                if cluster.api.get_pod_status(pod) != 'Pending':
                    cluster.archive.store_pod_log(pod_name=pod)
                cluster.archive.store_pod_description(pod_name=pod)

    def stop_loading(
        self,
        app: str = '',
        component: str = 'loading',
        experiment: str = '',
        configuration: str = '',
    ) -> None:
        """Stop a loading job and remove all its pods.

        :param app: App label.
        :param component: Component label (default ``'loading'``).
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        """
        cfg = self._config
        if len(app) == 0:
            app = cfg.appname
        if len(configuration) == 0:
            configuration = cfg.configuration
        if len(experiment) == 0:
            experiment = cfg.code
        self._capture_loading_diagnostics(
            app=app, component=component, experiment=experiment,
            configuration=configuration,
        )
        jobs = cfg.experiment.cluster.jobs.get_jobs(app, component, experiment, configuration)
        for job in jobs:
            success = cfg.experiment.cluster.jobs.get_job_status(job)
            console.info(job, success)
            cfg.experiment.cluster.jobs.delete_job(job)
        pods = cfg.experiment.cluster.jobs.get_job_pods(app, component, experiment, configuration)
        for pod in pods:
            status = cfg.experiment.cluster.api.get_pod_status(pod)
            console.info(pod, status)
            cfg.experiment.cluster.delete_pod(pod)

    def generate_port_forward(self) -> str:
        """Generate a kubectl port-forward command string for this SUT.

        :return: Ready-to-run ``kubectl port-forward`` command.
        :rtype: str
        """
        cfg = self._config
        name = cfg.generate_component_name(
            app=cfg.appname, component='sut',
            experiment=cfg.get_experiment_name(), configuration=cfg.configuration)
        return cfg.experiment.generate_port_forward(name)

    def start_sut(
        self,
        app: str = '',
        component: str = 'sut',
        experiment: str = '',
        configuration: str = '',
    ):
        """Start the system-under-test (DBMS).

        Controls optional worker and storage resources.  Resources are set
        according to the configuration's ``resources`` dict.

        Reads the SUT template, notes its components (:meth:`_describe_components`),
        looks for a loaded volume, sets the environment of the containers
        (:meth:`_sut_environment`), patches every document of the template by its
        kind (:meth:`_patch_document`), archives the manifest of this run and
        deploys it, unless the SUT already runs.

        :param app: App label.
        :param component: Component label (default ``'sut'``).
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        :return: True if the SUT was started; False if it was already running.
        :rtype: bool or None
        """
        cfg = self._config
        start = SutStart(app or cfg.appname, component, experiment or cfg.code, configuration or cfg.configuration)
        start.use_storage = cfg.use_storage()
        start.use_data = cfg.use_distributed_datasource
        # names the volumes, including their storage class (see get_storage_configuration)
        start.storage_configuration = cfg.get_storage_configuration()
        start.use_ramdisk = cfg.use_ramdisk()
        cfg.volume_per_tenant = cfg.experiment.multi_tenant_volume
        app, configuration = start.app, start.configuration
        start.name = cfg.generate_component_name(
            app=app, component=component,
            experiment=cfg.get_experiment_name(), configuration=configuration)
        # The live Deployment object itself keeps this stable, run-independent
        # name across every -nc repeat (restarted in place, not recreated) --
        # see get_deployments() below. Only the archived manifest file gets
        # experiment_run in its filename, so a fresh copy is written every run
        # (even when identical) instead of the SUT being the one component
        # whose manifest never reflects which run it belongs to.
        experiment_run = str(cfg.num_experiment_to_apply_done + 1)
        deployment_experiment = cfg.experiment.path + f'/{start.name}-{experiment_run}.yml'
        sut_manifest_file = cfg.experiment.cluster.yamlfolder + cfg.sut_template
        self._describe_components(start, sut_manifest_file)
        start.labels_on_existing_pvc = self._labels_of_loaded_pvc(start)
        if start.use_storage and not start.use_ramdisk:
            console.info(f"{configuration:30s}: found labels on pvc = {start.labels_on_existing_pvc}")
        cfg.service = start.name
        start.name_worker = cfg.get_worker_name(component='worker')
        start.name_pvc = cfg.generate_component_name(
            app=app, component='storage',
            experiment=cfg.storage_label, configuration=start.storage_configuration)
        start.name_pool = cfg.generate_component_name(
            app=app, component='pool',
            experiment=cfg.get_experiment_name(), configuration=configuration)
        cfg.logger.debug(f'LifecycleManager.start_sut(name={start.name})')
        deployments = cfg.experiment.cluster.api.get_deployments(
            app=app, component=component,
            experiment=cfg.get_experiment_name(), configuration=configuration)
        # Deliberately not an early return: the SUT keeps running (same live
        # object, same name) across repeat runs, but we still rebuild and
        # archive this run's own manifest copy below -- only the final
        # create_object_from_file() submission is skipped when already running.
        already_deployed = len(deployments) > 0
        self._set_tls_secret(start, already_deployed)
        self._set_ssh_secret(start, already_deployed)
        self._print_sut_names(start)
        cfg.object_storage.ensure(start, already_deployed)
        self._sut_environment(start)
        with open(sut_manifest_file) as stream:
            result = [doc for doc in yaml.safe_load_all(stream)
                      if not (isinstance(doc, dict)
                              and doc['metadata'].get('labels', {}).get('component') in cfg.components_off)]
        result = cfg.manifest.patch_dbms_args(result, cfg.experiment.dbms_args)
        # in reverse: a document may be removed; copies appended for tenants are not patched again
        for key in reversed(range(len(result))):
            self._patch_document(start, result, key)
        for dep in result:
            if isinstance(dep, dict) and dep.get('kind') in ('Deployment', 'StatefulSet'):
                apply_tls_volume(dep['spec']['template']['spec'], getattr(cfg, 'tls_secret', None))
                apply_ssh_volume(dep['spec']['template']['spec'], getattr(cfg, 'ssh_secret', None))
            if (cfg.object_storage.bucket is not None and isinstance(dep, dict)
                    and dep.get('kind') in ('Deployment', 'StatefulSet', 'Job')):
                self._add_bucket(dep)
        # what the whole SUT requests (SUT pod plus all StatefulSets), for the summary
        cfg.connection_parameter['resources_total'] = sum_requested_resources(result)
        # init containers and Jobs as deployed, so their logs get stored too
        record_manifest_containers(cfg.deployment_infos, result)
        self._forget_undeployed_statefulsets(sut_manifest_file, result)
        with open(deployment_experiment, "w+") as stream:
            stream.write(yaml.dump_all(result))
        if already_deployed:
            cfg.logger.debug(
                "SUT already running; archived this run's manifest only: " + deployment_experiment)
            return False
        cfg.logger.debug("Deploy " + deployment_experiment)
        cfg.experiment.cluster.create_object_from_file(deployment_experiment)
        return True

    def _add_bucket(self, dep: dict) -> None:
        """Give the pods of a document the SUT's bucket, and mark the SUT's pods with the id of its pair.

        :param dep: A Deployment, StatefulSet or Job of the SUT.
        """
        bucket = cast(Bucket, self._config.object_storage.bucket)
        apply_object_storage(dep['spec']['template']['spec'], bucket)
        if dep['metadata']['labels'].get('component') == 'sut':
            dep['spec']['template']['metadata']['labels'][PAIR_LABEL] = bucket.pair

    def _join_pair(self, metadata: dict) -> None:
        """Mark a volume with the id of the SUT's pair, and give it to the Garage that holds the objects, if any.

        :param metadata: ``metadata`` of a PersistentVolumeClaim or a claim template.
        """
        storage = self._config.object_storage
        metadata['labels'][PAIR_LABEL] = cast(Bucket, storage.bucket).pair
        if storage.volume_owner is not None:
            metadata['ownerReferences'] = [dict(storage.volume_owner)]

    def _describe_components(self, start: SutStart, sut_manifest_file: str) -> None:
        """Note the Deployments and StatefulSets of the SUT template in ``deployment_infos``: names, pods, PVCs.

        :param start: The values of this start.
        :param sut_manifest_file: The SUT template.
        """
        cfg = self._config
        app, configuration = start.app, start.configuration
        deploys, ssets, pvcs = component_labels_of_manifest(sut_manifest_file)
        with open(sut_manifest_file) as stream:
            cfg.components_off = switched_off_components(list(yaml.safe_load_all(stream)), cfg.resources)
        ssets = [stateful_set for stateful_set in ssets if stateful_set not in cfg.components_off]
        console.info(f"{configuration:30s}: deployments {deploys}")
        console.info(f"{configuration:30s}: stateful sets {ssets}")
        console.info(f"{configuration:30s}: pvcs {pvcs}")
        with_volumes = start.use_storage and not start.use_ramdisk
        if 'deployment' not in cfg.deployment_infos:
            cfg.deployment_infos['deployment'] = {}
        for deployment in deploys:
            name = cfg.generate_component_name(
                app=app, component=deployment,
                experiment=cfg.get_experiment_name(), configuration=configuration)
            info = {'name': name, 'name_service': name, 'pods': [], 'containers': []}
            if len(pvcs) and with_volumes:
                name_pvc = cfg.generate_component_name(
                    app=app, component='storage',
                    experiment=cfg.storage_label, configuration=start.storage_configuration)
                info['name_pvc'] = name_pvc
                info['pvc'] = [name_pvc]
            cfg.deployment_infos['deployment'][deployment] = info
        if 'statefulset' not in cfg.deployment_infos:
            cfg.deployment_infos['statefulset'] = {}
        for stateful_set in ssets:
            worker_name = cfg.get_worker_name(component=stateful_set)
            num_worker_component = cfg.get_num_worker(component=stateful_set)
            info = {'name': worker_name, 'name_service': worker_name,
                    'pods': [f"{worker_name}-{i}" for i in range(num_worker_component)], 'containers': []}
            if with_volumes and stateful_set in components_with_claims(sut_manifest_file):
                info['pvc'] = [f"bxw-{worker_name}-{worker}" for worker in range(num_worker_component)]
            cfg.deployment_infos['statefulset'][stateful_set] = info
        cfg.logger.debug(cfg.deployment_infos)

    def _forget_undeployed_statefulsets(self, sut_manifest_file: str, result: list) -> None:
        """Remove the StatefulSets that are not deployed (no workers) from ``deployment_infos``.

        They have no pods; monitoring would report the numbers of the SUT for them.
        Only after patching: until then the Services and variables of the workers need the entries.

        :param sut_manifest_file: The SUT template.
        :param result: All documents of the patched manifest.
        """
        deployed = {dep['metadata']['labels'].get('component') for dep in result
                    if isinstance(dep, dict) and dep.get('kind') == 'StatefulSet'}
        for component in component_labels_of_manifest(sut_manifest_file)[1]:
            if component not in deployed:
                self._config.deployment_infos['statefulset'].pop(component, None)

    def _remove_pvc(self, configuration: str, pvc: str) -> None:
        """Remove a PVC of the SUT and wait until it is gone, if storage is to be removed now (``-rsr``).

        :param configuration: Name of the configuration, for the messages.
        :param pvc: Name of the PVC.
        """
        cfg = self._config
        if cfg.removes_storage_now():
            console.info(f"{configuration:30s}: storage {pvc} should be removed")
            cfg.experiment.cluster.delete_pvc(pvc)
            cfg.wait(10)
            pvcs_remaining = cfg.experiment.cluster.api.get_pvc(pvc=pvc)
            while len(pvcs_remaining) > 0:
                console.info(f"{configuration:30s}: storage {pvc} still exists")
                cfg.wait(10)
                pvcs_remaining = cfg.experiment.cluster.api.get_pvc(pvc=pvc)
            console.info(f"{configuration:30s}: storage {pvc} is gone")

    def _check_storage_class_of_existing_pvc(self, configuration: str, volume: str) -> None:
        """Refuse an existing volume on another storage class than requested.

        The class is part of the volume name (get_storage_configuration),
        so a mismatch means a volume named by hand or by an older
        bexhoma: reusing it would load into, or measure, another backend.
        The cluster's default class ('') cannot be compared.

        :param configuration: Name of the configuration, for the message.
        :param volume: Name of the existing volume.
        :raises ValueError: The classes differ.
        """
        cfg = self._config
        requested = cfg.storage.get('storageClassName')
        if not requested:
            return
        found = cfg.experiment.cluster.api.get_pvc_storage_class(volume)
        if found is not None and found != requested:
            raise ValueError(
                f"{configuration}: existing storage {volume} is on storage class {found!r}, "
                f"but {requested!r} is requested; remove it (-rsr) or request {found!r}")

    def _labels_of_loaded_pvc(self, start: SutStart):
        """Read the labels of the SUT's volume, if it exists and is not removed now.

        Checks the volume's storage class, shape and load, and keeps all its
        labels in ``volume_labels`` (DDL and loading values for apply_volume_parameters()).

        :param start: The values of this start.
        :return: The loading labels to copy to the SUT, or ``[]`` if there is no such volume.
        :rtype: dict or list
        """
        cfg = self._config
        configuration = start.configuration
        if start.use_storage and not start.use_ramdisk and not cfg.removes_storage_now():
            list_of_pvc = cfg.get_list_of_pvc()
            console.info(f"{cfg.configuration:30s}: list of pvcs {list_of_pvc}")
            if not list_of_pvc:
                # the template has no volume (e.g. a DBMS outside of Kubernetes): nothing loaded to find
                console.info(f"{configuration:30s}: template has no volume, runs without storage")
                return []
            volume = list_of_pvc[0]
            pvcs_labels = cfg.experiment.cluster.api.get_pvc_labels(pvc=volume)
            cfg.logger.debug(pvcs_labels)
            if len(pvcs_labels) > 0:
                console.info(f"{configuration:30s}: storage {volume} exists")
                self._check_storage_class_of_existing_pvc(configuration, volume)
                pvc_labels = pvcs_labels[0]
                cfg.check_volume_shape(volume, pvc_labels)
                cfg.check_volume_loaded(volume, pvc_labels)
                # all labels: DDL and loading values for apply_volume_parameters()
                cfg.volume_labels = dict(pvc_labels)
                return {label: value for label, value in pvc_labels.items()
                        if label in LOADED_PVC_LABELS_COPIED}
        return []

    def _set_labels_from_loaded_pvc(self, start: SutStart, dep: dict) -> None:
        """Mark a SUT started on a loaded volume as loaded, with the volume's loading labels.

        :param start: The values of this start.
        :param dep: The SUT's Deployment.
        """
        cfg = self._config
        configuration = start.configuration
        labels_on_existing_pvc = start.labels_on_existing_pvc
        if len(labels_on_existing_pvc) > 0:
            # Found before this experiment loaded anything: the volume and its
            # loading times come from an earlier experiment. A later run of
            # this experiment finding its own volume is not a reuse.
            if cfg.num_experiment_to_apply_done == 0 and not cfg.loading_finished:
                cfg.storage_reused = True
            # Either way this repetition does not load: its loading times
            # are copied, not measured.
            cfg.loading_inherited = True
            # the data is the volume's: its DDL values win, differences are reported
            cfg.apply_volume_parameters(getattr(cfg, 'volume_labels', {}))
            dep['spec']['template']['metadata']['labels']['storage_exists'] = "True"
            for label in labels_on_existing_pvc:
                console.info(f"{configuration:30s}: copied label {label} = {labels_on_existing_pvc[label]}")
                dep['spec']['template']['metadata']['labels'][label] = (
                    labels_on_existing_pvc[label])
            console.info(f"{configuration:30s}: loading is set to finished")
            cfg.loading_active = False
            cfg.monitor_loading = False

    def _set_tls_secret(self, start: SutStart, already_deployed: bool) -> None:
        """Create the TLS secret of the SUT, if its DBMS uses one (``cfg.tls_secret``, else ``''``).

        One Secret per SUT, created before the SUT so its pods can mount it;
        a running SUT keeps the Secret it was started with.

        :param start: The values of this start.
        :param already_deployed: The SUT runs already.
        """
        cfg = self._config
        app, configuration = start.app, start.configuration
        if getattr(cfg, 'uses_tls_secret', lambda: False)():
            cfg.tls_secret = cfg.generate_component_name(
                app=app, component=TLS_COMPONENT,
                experiment=cfg.get_experiment_name(), configuration=configuration)
            if not already_deployed:
                labels = {'app': app, 'component': TLS_COMPONENT,
                          'configuration': configuration, 'experiment': start.experiment}
                secret = build_tls_secret(
                    name=cfg.tls_secret, service=start.name,
                    namespace=cfg.experiment.cluster.namespace, labels=labels)
                cfg.experiment.cluster.apply_secret(secret)
                console.info(f"{configuration:30s}: TLS secret = {cfg.tls_secret}")
        else:
            cfg.tls_secret = ''

    def _set_ssh_secret(self, start: SutStart, already_deployed: bool) -> None:
        """Create the SSH key Secret of the SUT, if its DBMS uses one (``cfg.ssh_secret``, else ``''``).

        One key pair per SUT, created before the SUT so its pods can mount it;
        a running SUT keeps the Secret it was started with.

        :param start: The values of this start.
        :param already_deployed: The SUT runs already.
        """
        cfg = self._config
        app, configuration = start.app, start.configuration
        if getattr(cfg, 'uses_ssh_secret', lambda: False)():
            cfg.ssh_secret = cfg.generate_component_name(
                app=app, component=SSH_COMPONENT,
                experiment=cfg.get_experiment_name(), configuration=configuration)
            if not already_deployed:
                labels = {'app': app, 'component': SSH_COMPONENT,
                          'configuration': configuration, 'experiment': start.experiment}
                secret = build_ssh_secret(name=cfg.ssh_secret, comment=start.name, labels=labels)
                cfg.experiment.cluster.apply_secret(secret)
                console.info(f"{configuration:30s}: SSH secret = {cfg.ssh_secret}")
        else:
            cfg.ssh_secret = ''

    def _print_sut_names(self, start: SutStart) -> None:
        """Print the names of the SUT's pods, service, PVC and workers.

        :param start: The values of this start.
        """
        cfg = self._config
        configuration = start.configuration
        console.info(f"{configuration:30s}: name of SUT pods = {start.name}")
        console.info(f"{configuration:30s}: name of SUT service = {start.name}")
        if start.use_storage:
            if start.use_ramdisk:
                console.info(f"{configuration:30s}: uses RAM disk")
            else:
                console.info(f"{configuration:30s}: name of SUT PVC name = {start.name_pvc}")
        if cfg.num_worker > 0:
            console.info(f"{configuration:30s}: name of worker pods = {start.name_worker}")
            console.info(f"{configuration:30s}: name of worker service headless = {start.name_worker}")

    def _sut_environment(self, start: SutStart) -> None:
        """Set the environment of the SUT's containers (``cfg.sut_parameters``): names and addresses of its pods.

        Sets ``start.env``, ``start.store_args`` and ``start.name_job``.

        :param start: The values of this start.
        """
        cfg = self._config
        env = cfg.sut_parameters
        start.env = env
        start.store_args = cfg.dockertemplate['store_args'] if 'store_args' in cfg.dockertemplate else True
        worker_port = (":" + str(cfg.dockertemplate['worker_port'])
                       if 'worker_port' in cfg.dockertemplate else "")
        name_worker = start.name_worker
        list_of_workers = worker_addresses(name_worker, cfg.num_worker, worker_port)
        env['BEXHOMA_WORKER_LIST'] = ",".join(list_of_workers)
        env['BEXHOMA_WORKER_LIST_SPACE'] = " ".join(list_of_workers)
        env['BEXHOMA_WORKER_NAME'] = f"{name_worker}"
        env['BEXHOMA_WORKER_SERVICE'] = f"{name_worker}"
        env['BEXHOMA_SUT_NAME'] = start.name
        if cfg.num_worker > 0:
            name_store = cfg.get_worker_name(component='store')
            env['BEXHOMA_WORKER_FIRST'] = f"{name_worker}-{0}.{name_worker}"
            env['STATEFULSET_NAME'] = name_worker
            env['BEXHOMA_STORE_NAME'] = name_store
            env['BEXHOMA_STORE_SERVICE'] = name_store
            env['BEXHOMA_STORE_FIRST'] = f"{name_store}-{0}.{name_store}"
            env['BEXHOMA_STORE_LIST'] = ",".join(worker_addresses(name_store, cfg.num_worker, worker_port))
            initial_cluster = cfg.dockertemplate.get('initial_cluster')
            if initial_cluster:
                name_worker = cfg.get_worker_name(component=initial_cluster['component'])
                num_members = cfg.get_num_worker(component=initial_cluster['component'])
                env[initial_cluster['env']] = initial_cluster_members(
                    name_worker, num_members, initial_cluster['port'], initial_cluster.get('scheme', 'http'))
        for statefulset_name, statefulset in cfg.deployment_infos['statefulset'].items():
            name_worker = statefulset['name']
            num_worker_component = cfg.get_num_worker(component=statefulset_name)
            list_of_workers = worker_addresses(name_worker, num_worker_component, worker_port)
            prefix = f'BEXHOMA_{statefulset_name.upper()}'
            env[f'{prefix}_LIST'] = ",".join(list_of_workers)
            env[f'{prefix}_LIST_SPACE'] = " ".join(list_of_workers)
            env[f'{prefix}_NAME'] = f"{name_worker}"
            env[f'{prefix}_REPLICAS'] = str(num_worker_component)
            env[f'{prefix}_SERVICE'] = f"{name_worker}"
        start.name_job = name_worker

    def _patch_document(self, start: SutStart, result: list, key: int) -> None:
        """Patch one document of the SUT template by its kind.

        :param start: The values of this start.
        :param result: All documents of the template; a document may be removed or copied.
        :param key: Index of the document.
        """
        kind = result[key]['kind']
        if kind == 'PersistentVolumeClaim':
            self._patch_pvc(start, result, key)
        elif kind == 'StatefulSet':
            self._patch_statefulset(start, result, key)
        elif kind == 'Job':
            self._patch_job(start, result[key])
        elif kind == 'Service':
            self._patch_service(start, result, key)
        elif kind == 'Deployment':
            self._patch_deployment(start, result, key)
        elif kind == 'PodDisruptionBudget':
            self._patch_pod_disruption_budget(start, result, key)

    def _set_labels(self, start: SutStart, metadata: dict, configuration: str, experiment: str,
                    component: str | None = None) -> None:
        """Set the bexhoma labels of an object, and the additional labels of the configuration.

        :param start: The values of this start.
        :param metadata: The object's ``metadata``.
        :param configuration: Value of the ``configuration`` label.
        :param experiment: Value of the ``experiment`` label.
        :param component: Value of the ``component`` label, if it is set.
        """
        cfg = self._config
        labels = metadata['labels']
        labels['app'] = start.app
        if component is not None:
            labels['component'] = component
        labels['configuration'] = configuration
        labels['experiment'] = experiment
        labels['dbms'] = cfg.docker
        labels['volume'] = cfg.volume

    def _set_additional_labels(self, labels: dict) -> None:
        """Set the additional labels of the configuration, as strings.

        :param labels: Labels of an object.
        """
        for label_key, label_value in self._config.additional_labels.items():
            labels[label_key] = str(label_value)

    # ------------------------------------------------------------------
    # PersistentVolumeClaim
    # ------------------------------------------------------------------

    def _patch_pvc(self, start: SutStart, result: list, key: int) -> None:
        """Name and label the SUT's PVC; drop it without storage, on a RAM disk or if it exists already.

        With a volume per tenant, one copy per tenant is appended.

        :param start: The values of this start.
        :param result: All documents of the template.
        :param key: Index of the PVC.
        """
        cfg = self._config
        dep = result[key]
        pvc = dep['metadata']['name']
        if not start.use_storage:
            del result[key]
        elif start.use_ramdisk:
            del result[key]
        else:
            cfg.logger.debug(f'LifecycleManager.start_sut(PVC={pvc},{start.name_pvc})')
            dep['metadata']['name'] = start.name_pvc
            dep['metadata']['labels']['loaded'] = "False"
            self._set_labels(start, dep['metadata'], start.storage_configuration, cfg.storage_label,
                             component='storage')
            self._set_additional_labels(dep['metadata']['labels'])
            if (cfg.storage['storageClassName'] is not None
                    and len(cfg.storage['storageClassName']) > 0):
                dep['spec']['storageClassName'] = cfg.storage['storageClassName']
            else:
                del result[key]['spec']['storageClassName']
            if len(cfg.storage['storageSize']) > 0:
                dep['spec']['resources']['requests']['storage'] = cfg.storage['storageSize']
            if cfg.object_storage.bucket is not None:
                self._join_pair(dep['metadata'])
                if cast(ObjectStorageUse, cfg.object_storage_use()).label_volume:
                    dep['spec']['resources']['requests']['storage'] = LABEL_VOLUME_SIZE
            pvcs = cfg.experiment.cluster.api.get_pvc(
                app=start.app, component='storage',
                experiment=cfg.storage_label, configuration=start.storage_configuration)
            if len(pvcs) > 0:
                if cfg.removes_storage_now():
                    self._remove_pvc(start.configuration, start.name_pvc)
                else:
                    del result[key]
        if cfg.volume_per_tenant:
            console.info(f"I need {cfg.num_tenants} copies of PVC")
            for i in range(cfg.num_tenants):
                dep_tenant = copy.deepcopy(dep)
                dep_tenant['metadata']['name'] = (
                    dep_tenant['metadata']['name'] + "-" + str(i))
                result.append(dep_tenant)
                tenant_pvc_name = dep_tenant['metadata']['name']
                if cfg.removes_storage_now():
                    self._remove_pvc(start.configuration, tenant_pvc_name)

    # ------------------------------------------------------------------
    # StatefulSet
    # ------------------------------------------------------------------

    def _patch_statefulset(self, start: SutStart, result: list, key: int) -> None:
        """Patch a StatefulSet of the SUT (workers); drop it without workers.

        :param start: The values of this start.
        :param result: All documents of the template.
        :param key: Index of the StatefulSet.
        """
        cfg = self._config
        dep = result[key]
        if dep['metadata']['labels']['component'] not in cfg.deployment_infos['statefulset']:
            return
        statefulset = cfg.deployment_infos['statefulset'][dep['metadata']['labels']['component']]
        if cfg.num_worker == 0:
            del result[key]
            return
        statefulset_type = dep['metadata']['labels']['component']
        self._name_statefulset(start, dep, statefulset, statefulset_type)
        pod_spec = dep['spec']['template']['spec']
        if 'initContainers' in pod_spec:
            for container in pod_spec['initContainers']:
                cfg.logger.debug(f'LifecycleManager.start_sut(create_manifest_statefulset({start.env}))')
                if container.get('env') is None:
                    container['env'] = []
                merge_env(container['env'], start.env)
        for i_container, container in enumerate(pod_spec['containers']):
            cfg.deployment_infos['statefulset'][statefulset_type]['containers'].append(container['name'])
            cfg.logger.debug(f'LifecycleManager.start_sut(create_manifest_statefulset({start.env}))')
            if 'env' not in container or container['env'] is None:
                container['env'] = []
            merge_env(container['env'], start.env)
            if container['name'] == 'dbms':
                self._patch_worker_dbms_container(start, container, statefulset_type)
        if 'volumes' in pod_spec:
            for j, vol in enumerate(pod_spec['volumes']):
                if vol['name'] == 'bxw':
                    if not start.use_storage:
                        del pod_spec['volumes'][j]
                    elif start.use_ramdisk:
                        del pod_spec['volumes'][j]['persistentVolumeClaim']
                        pod_spec['volumes'][j]['emptyDir'] = {
                            'sizeLimit': cfg.storage['storageSize'], 'medium': 'Memory'}
        if 'volumeClaimTemplates' in dep['spec']:
            if not start.use_storage or start.use_ramdisk:
                del dep['spec']['volumeClaimTemplates']
            else:
                self._patch_worker_volume_claims(start, dep, statefulset_type)

    def _name_statefulset(self, start: SutStart, dep: dict, statefulset: dict, statefulset_type: str) -> None:
        """Name and label a StatefulSet, set its replicas, node placement and the names in DNS and arguments.

        :param start: The values of this start.
        :param dep: The StatefulSet.
        :param statefulset: Its entry of ``deployment_infos``.
        :param statefulset_type: Its ``component`` label.
        """
        cfg = self._config
        namespace = cfg.experiment.cluster.namespace
        dep['metadata']['name'] = statefulset['name']
        dep['metadata']['labels']['app'] = start.app
        dep['spec']['serviceName'] = statefulset['name']
        pod_spec = dep['spec']['template']['spec']
        # dnsConfig search domains may name the headless service, so that
        # pods reach each other by bare pod name (Redis Cluster keeps its
        # announced address in a 45-character field)
        dns_config = pod_spec.get('dnsConfig') or {}
        if dns_config.get('searches'):
            dns_config['searches'] = [
                search.format(statefulset=statefulset['name'], namespace=namespace)
                for search in dns_config['searches']]
        # container arguments may name the headless service, too, e.g. a
        # cluster announcing its pods by DNS name instead of by IP (an IP
        # is stale after a restart); other braces are left alone
        for container in pod_spec.get('containers', []):
            if container.get('args'):
                container['args'] = [
                    arg.replace('{statefulset}', statefulset['name']).replace('{namespace}', namespace)
                    for arg in container['args']]
        self._set_labels(start, dep['metadata'], start.configuration, start.experiment)
        self._set_additional_labels(dep['metadata']['labels'])
        dep['spec']['replicas'] = cfg.get_num_worker(component=statefulset_type)
        dep['spec']['selector']['matchLabels'] = dep['metadata']['labels'].copy()
        dep['spec']['template']['metadata']['labels'] = dep['metadata']['labels'].copy()
        if cfg.resources.get('nodes_worker'):
            # -rnw: every StatefulSet of the SUT on these nodes, one pod per node
            # as far as the replicas allow
            pin_pods_to_nodes(
                pod_spec, cfg.resources['nodes_worker'],
                {key: dep['metadata']['labels'][key]
                 for key in ('app', 'component', 'configuration', 'experiment')
                 if key in dep['metadata']['labels']})

    def _patch_pod_disruption_budget(self, start: SutStart, result: list, key: int) -> None:
        """Name, label and select a PodDisruptionBudget of a StatefulSet; drop it without workers.

        It gets the name and labels of its StatefulSet, so it selects that
        StatefulSet's pods and is removed with it by
        :meth:`~bexhoma.cluster.components.ClusterComponents.stop_sut`.

        :param start: The values of this start.
        :param result: All documents of the template.
        :param key: Index of the PodDisruptionBudget.
        """
        cfg = self._config
        dep = result[key]
        statefulset_type = dep['metadata']['labels']['component']
        if statefulset_type not in cfg.deployment_infos['statefulset']:
            return
        if cfg.num_worker == 0:
            del result[key]
            return
        dep['metadata']['name'] = cfg.deployment_infos['statefulset'][statefulset_type]['name']
        self._set_labels(start, dep['metadata'], start.configuration, start.experiment)
        self._set_additional_labels(dep['metadata']['labels'])
        dep['spec']['selector']['matchLabels'] = dep['metadata']['labels'].copy()

    def _patch_worker_dbms_container(self, start: SutStart, container: dict, statefulset_type: str) -> None:
        """Note args and data path of a worker's ``dbms`` container and set its resources.

        :param start: The values of this start.
        :param container: The container, changed in place.
        :param statefulset_type: ``component`` label of the StatefulSet.
        """
        cfg = self._config
        info = cfg.deployment_infos['statefulset'][statefulset_type]
        if 'args' in container and start.store_args:
            info['args'] = container['args']
            cfg.worker_startup_args = container['args']
            cfg.logger.debug("{:30s}: worker args = {}".format(start.configuration, container['args']))
        else:
            info['args'] = []
        if 'volumeMounts' in container:
            for j, vol in enumerate(container['volumeMounts']):
                if vol['name'] == 'bxw':
                    # where the worker keeps its data, with or without
                    # a pvc: HostProbe measures it there (datadisk)
                    info['data_path'] = vol['mountPath']
                    if not start.use_storage:
                        del container['volumeMounts'][j]
                    elif not start.use_ramdisk:
                        # where the worker pvc sits, for HostProbe.check_volumes()
                        info['mount_path'] = vol['mountPath']
        if cfg.use_ephemeral_storage():
            ephemeral_size = cfg.storage['storageSize']
            container.setdefault('resources', {})
            container['resources'].setdefault('requests', {})
            container['resources'].setdefault('limits', {})
            container['resources']['requests']['ephemeral-storage'] = ephemeral_size
            container['resources']['limits']['ephemeral-storage'] = ephemeral_size
        self._set_worker_resources(container, statefulset_type)

    def _set_worker_resources(self, container: dict, statefulset_type: str) -> None:
        """Set the resources of a worker's ``dbms`` container.

        A data component gets the experiment's -rc/-rr/-lc/-lr; another one (see
        set_data_components) keeps the template's resources. Per-component
        overrides win in both cases (set_resources(requests_<component>=...)).

        :param container: The container, changed in place.
        :param statefulset_type: ``component`` label of the StatefulSet.
        """
        cfg = self._config
        container.setdefault('resources', {})
        container['resources'].setdefault('requests', {})
        container['resources'].setdefault('limits', {})
        if container['resources']['requests'] is None:
            container['resources']['requests'] = {}
        if container['resources']['limits'] is None:
            container['resources']['limits'] = {}
        if cfg.receives_experiment_resources(statefulset_type):
            set_container_resources(container['resources'], cfg.resources)
        for kind in ('requests', 'limits'):
            override = cfg.resources.get(f'{kind}_{statefulset_type}') or {}
            for resource_name, resource_value in override.items():
                container['resources'][kind][resource_name] = resource_value

    def _patch_worker_volume_claims(self, start: SutStart, dep: dict, statefulset_type: str) -> None:
        """Note the workers' PVCs, remove existing ones if asked to, and label and size the claim template.

        :param start: The values of this start.
        :param dep: The StatefulSet.
        :param statefulset_type: Its ``component`` label.
        """
        cfg = self._config
        name_worker_stateful_set = cfg.get_worker_name(component=statefulset_type)
        list_of_workers_pvcs = [f"bxw-{name_worker_stateful_set}-{worker}"
                                for worker in range(cfg.get_num_worker(component=statefulset_type))]
        cfg.deployment_infos['statefulset'][statefulset_type]['pvc'] = list_of_workers_pvcs
        self._remove_worker_pvcs(start.configuration, list_of_workers_pvcs)
        claim = dep['spec']['volumeClaimTemplates'][0]
        self._set_labels(start, claim['metadata'], start.storage_configuration, cfg.storage_label,
                         component=statefulset_type)
        self._set_additional_labels(claim['metadata']['labels'])
        if (cfg.object_storage.bucket is not None
                and statefulset_type not in cast(ObjectStorageUse, cfg.object_storage_use()).cache):
            self._join_pair(claim['metadata'])
        if (cfg.storage['storageClassName'] is not None
                and len(cfg.storage['storageClassName']) > 0):
            claim['spec']['storageClassName'] = cfg.storage['storageClassName']
        else:
            # the cluster's default class: the claim template names none
            claim['spec'].pop('storageClassName', None)
        # the storage class is the same for all volumes of a configuration; the size
        # only for data components, others keep the template's size
        if (len(cfg.storage['storageSize']) > 0
                and cfg.receives_experiment_resources(statefulset_type)):
            claim['spec']['resources']['requests']['storage'] = cfg.storage['storageSize']
        storage_override = cfg.resources.get(f'storage_{statefulset_type}')
        if storage_override:
            claim['spec']['resources']['requests']['storage'] = storage_override

    def _remove_worker_pvcs(self, configuration: str, pvcs: list) -> None:
        """Report the existing PVCs of workers; remove them and wait until they are gone, if asked to (``-rsr``).

        :param configuration: Name of the configuration, for the messages.
        :param pvcs: Names of the workers' PVCs.
        """
        cfg = self._config
        remove_old_pvcs = cfg.removes_storage_now()
        old_pvc_exist = False
        for statefulset_name_pvc in pvcs:
            pvc_exists = cfg.experiment.cluster.api.pvc_exists(statefulset_name_pvc)
            if pvc_exists > 0:
                console.info(f"{configuration:30s}: storage {statefulset_name_pvc} exists")
                old_pvc_exist = True
                if remove_old_pvcs:
                    console.info(f"{configuration:30s}: storage {statefulset_name_pvc} should be removed")
                    cfg.experiment.cluster.delete_pvc(statefulset_name_pvc)
        if old_pvc_exist and remove_old_pvcs:
            cfg.wait(10)
            for statefulset_name_pvc in pvcs:
                pvc_exists = cfg.experiment.cluster.api.pvc_exists(statefulset_name_pvc)
                while pvc_exists:
                    console.info(f"{configuration:30s}: storage {statefulset_name_pvc} still exists")
                    cfg.wait(10)
                    pvc_exists = cfg.experiment.cluster.api.pvc_exists(statefulset_name_pvc)
                console.info(f"{configuration:30s}: storage {statefulset_name_pvc} is gone")

    # ------------------------------------------------------------------
    # Job and Service
    # ------------------------------------------------------------------

    def _patch_job(self, start: SutStart, dep: dict) -> None:
        """Name and label a Job of the SUT (e.g. a cluster's init job) and set the environment of its containers.

        :param start: The values of this start.
        :param dep: The Job.
        """
        cfg = self._config
        dep['metadata']['name'] = start.name_job
        self._set_labels(start, dep['metadata'], start.configuration, start.experiment)
        self._set_additional_labels(dep['metadata']['labels'])
        dep['spec']['template']['metadata']['labels'] = dep['metadata']['labels'].copy()
        for container in dep['spec']['template']['spec']['containers']:
            cfg.logger.debug(f'LifecycleManager.start_sut(add_env({start.env}))')
            if 'env' not in container or container['env'] is None:
                container['env'] = list()
            merge_env(container['env'], start.env)

    def _patch_service(self, start: SutStart, result: list, key: int) -> None:
        """Name, label and select a Service of the SUT; drop the ports of application monitoring if it is off.

        A Service of the workers is dropped without workers.

        :param start: The values of this start.
        :param result: All documents of the template.
        :param key: Index of the Service.
        """
        cfg = self._config
        dep = result[key]
        component = dep['metadata']['labels']['component']
        if component in cfg.deployment_infos['statefulset']:
            data = cfg.deployment_infos['statefulset'][component]
            if cfg.num_worker == 0:
                del result[key]
                return
        elif component in cfg.deployment_infos['deployment']:
            data = cfg.deployment_infos['deployment'][component]
        else:
            return
        dep['metadata']['name'] = data['name_service']
        self._set_labels(start, dep['metadata'], start.configuration, start.experiment)
        self._set_additional_labels(dep['metadata']['labels'])
        selector = dep['spec']['selector']
        if 'statefulset.kubernetes.io/pod-name' in selector:
            selector['statefulset.kubernetes.io/pod-name'] = start.env['BEXHOMA_WORKER_NAME'] + '-0'
        else:
            selector['configuration'] = start.configuration
            selector['experiment'] = start.experiment
            selector['dbms'] = cfg.docker
            selector['volume'] = cfg.volume
        if not (cfg.monitoring_active and cfg.monitor_app_active):
            # port-dbms/port-bus/port-web and port-sut-* are functional
            # (SUT connectivity / Hardware benchmark traffic), not
            # application monitoring, so they survive this monitoring-only
            # port cleanup - unlike e.g. port-monitoring-application.
            for i, ports in reversed(list(enumerate(dep['spec']['ports']))):
                if ('name' in ports
                        and ports['name'] not in SERVICE_PORT_NAMES_ALWAYS_KEPT
                        and not ports['name'].startswith('port-sut-')):
                    del dep['spec']['ports'][i]

    # ------------------------------------------------------------------
    # Deployment
    # ------------------------------------------------------------------

    def _patch_deployment(self, start: SutStart, result: list, key: int) -> None:
        """Patch a Deployment of the SUT: labels, containers, volumes, and the settings of the pool or the SUT.

        :param start: The values of this start.
        :param result: All documents of the template.
        :param key: Index of the Deployment.
        """
        cfg = self._config
        dep = result[key]
        if dep['metadata']['labels']['component'] not in cfg.deployment_infos['deployment']:
            return
        deployment = cfg.deployment_infos['deployment'][dep['metadata']['labels']['component']]
        deployment_type = dep['metadata']['labels']['component']
        dep['metadata']['name'] = deployment['name']
        self._set_labels(start, dep['metadata'], start.configuration, start.experiment)
        labels = dep['metadata']['labels']
        labels['sut'] = start.name
        labels['pool'] = start.name_pool
        self._set_additional_labels(labels)
        labels['experiment_run'] = str(cfg.num_experiment_to_apply_done + 1)
        labels['num_experiment_runs_planned'] = str(cfg.num_experiment_to_apply)
        labels['num_rounds_planned'] = str(len(cfg.experiment_dict['benchmarker']))
        dep['spec']['selector']['matchLabels'] = labels.copy()
        dep['spec']['template']['metadata']['labels'] = labels.copy()
        self._set_labels_from_loaded_pvc(start, dep)
        pod_spec = dep['spec']['template']['spec']
        for container in reversed(pod_spec['containers']):
            self._patch_deployment_container(start, container, deployment_type)
        if 'volumes' in pod_spec and pod_spec['volumes'] is not None:
            self._patch_deployment_volumes(start, pod_spec, deployment_type)
        if 'initContainers' in pod_spec:
            self._patch_deployment_init_containers(start, pod_spec)
        if deployment_type == 'pool':
            self._set_pool(pod_spec, dep)
        if deployment_type == 'sut':
            self._set_sut_resources(dep)

    def _patch_deployment_container(self, start: SutStart, container: dict, deployment_type: str) -> None:
        """Set the environment of a container of a Deployment and patch its ``dbms`` container.

        For the ``dbms`` container: its args, its data and storage mounts, and
        for the SUT its image.

        :param start: The values of this start.
        :param container: The container, changed in place.
        :param deployment_type: ``component`` label of the Deployment.
        """
        cfg = self._config
        info = cfg.deployment_infos['deployment'][deployment_type]
        info['containers'].append(container['name'])
        cfg.logger.debug(f'LifecycleManager.start_sut(create_manifest_deployment({start.env}))')
        if 'env' not in container or container['env'] is None:
            container['env'] = []
        merge_env(container['env'], start.env)
        if container['name'] != 'dbms':
            if not start.use_storage and container.get('volumeMounts'):
                # the volume is dropped, so a sidecar cannot mount it either (the catalog of Trino)
                container['volumeMounts'] = [
                    vol for vol in container['volumeMounts'] if vol['name'] != 'benchmark-storage-volume']
            return
        if 'args' in container and start.store_args:
            cfg.sut_startup_args = container['args']
            cfg.logger.debug("{:30s}: server args = {}".format(start.configuration, container['args']))
        if 'volumeMounts' in container and len(container['volumeMounts']) > 0:
            for j, vol in reversed(list(enumerate(container['volumeMounts']))):
                if vol['name'] == 'benchmark-storage-volume':
                    if not cfg.volume_per_tenant:
                        # where the SUT keeps its data, with or without a
                        # pvc: HostProbe measures it there (datadisk)
                        info['data_path'] = vol['mountPath']
                    if not start.use_storage:
                        del container['volumeMounts'][j]
                        continue
                    if not start.use_ramdisk:
                        # where the pvc sits, for HostProbe.check_volumes()
                        info['mount_path'] = vol['mountPath']
                    if cfg.volume_per_tenant:
                        console.info(f"I need {cfg.num_tenants} copies of volumeMounts")
                        container['volumeMounts'].extend(self._tenant_mounts(vol))
                if vol['name'] == 'benchmark-data-volume':
                    if not start.use_data:
                        del container['volumeMounts'][j]
        if deployment_type == 'sut':
            if cfg.dockerimage:
                container['image'] = cfg.dockerimage
            else:
                # substitute here already; create_object_from_file() only
                # replaces this placeholder in the YAML text written to disk,
                # not in this in-memory dict, so cfg.dockerimage would otherwise
                # keep the unresolved placeholder for connections.config/summary display
                cfg.dockerimage = container['image'].replace("BEXHOMA_PACKAGE_VERSION", __version__)

    def _tenant_mounts(self, vol: dict) -> list:
        """One copy of a storage mount per tenant, at ``/tenant_<i>``.

        :param vol: The mount of the storage volume.
        :rtype: list
        """
        mounts = []
        for i in range(self._config.num_tenants):
            vol_tenant = copy.deepcopy(vol)
            vol_tenant['mountPath'] = f"/tenant_{i}"
            vol_tenant['name'] = vol_tenant['name'] + "-" + str(i)
            mounts.append(vol_tenant)
        return mounts

    def _patch_deployment_volumes(self, start: SutStart, pod_spec: dict, deployment_type: str) -> None:
        """Point the storage volume of a Deployment at its PVC, a RAM disk or nothing; drop an unused data volume.

        :param start: The values of this start.
        :param pod_spec: The pod spec of the Deployment.
        :param deployment_type: ``component`` label of the Deployment.
        """
        cfg = self._config
        volumes = pod_spec['volumes']
        for i, vol in reversed(list(enumerate(volumes))):
            if vol['name'] == 'benchmark-storage-volume':
                if not start.use_storage:
                    del volumes[i]
                elif start.use_ramdisk:
                    del volumes[i]['persistentVolumeClaim']
                    volumes[i]['emptyDir'] = {'sizeLimit': cfg.storage['storageSize'], 'medium': 'Memory'}
                else:
                    vol['persistentVolumeClaim']['claimName'] = start.name_pvc
                    if cfg.volume_per_tenant:
                        console.info(f"I need {cfg.num_tenants} copies of volumes")
                        for i in range(cfg.num_tenants):
                            vol_tenant = copy.deepcopy(vol)
                            vol_tenant['name'] = vol_tenant['name'] + "-" + str(i)
                            vol_tenant['persistentVolumeClaim']['claimName'] = (
                                vol_tenant['persistentVolumeClaim']['claimName'] + "-" + str(i))
                            volumes.append(vol_tenant)
                    cfg.deployment_infos['deployment'][deployment_type]['pvc'] = [start.name_pvc]
            if vol['name'] == 'benchmark-data-volume':
                if not start.use_data:
                    del volumes[i]

    def _patch_deployment_init_containers(self, start: SutStart, pod_spec: dict) -> None:
        """Without storage, keep only the init containers that need none; with a volume per tenant, mount each.

        :param start: The values of this start.
        :param pod_spec: The pod spec of the Deployment.
        """
        cfg = self._config
        if not start.use_storage:
            kept = init_containers_without_storage(pod_spec['initContainers'])
            if kept:
                pod_spec['initContainers'] = kept
            else:
                del pod_spec['initContainers']
            return
        for container in reversed(pod_spec['initContainers']):
            if 'volumeMounts' in container and len(container['volumeMounts']) > 0:
                for vol in reversed(list(container['volumeMounts'])):
                    if vol['name'] == 'benchmark-storage-volume' and cfg.volume_per_tenant:
                        console.info(f"I need {cfg.num_tenants} copies of volumeMounts")
                        container['volumeMounts'].extend(self._tenant_mounts(vol))

    def _set_pool(self, pod_spec: dict, dep: dict) -> None:
        """Set replicas and node selector of the connection pool (``replicas_pooling``, ``nodeSelector_pool``).

        :param pod_spec: The pod spec of the pool's Deployment.
        :param dep: The pool's Deployment.
        """
        cfg = self._config
        if 'replicas_pooling' in cfg.resources:
            dep['spec']['replicas'] = cfg.resources['replicas_pooling']
        if 'nodeSelector_pool' in cfg.resources:
            if pod_spec.get('nodeSelector') is None:
                pod_spec['nodeSelector'] = {}
            for node_selector_key, node_selector_value in cfg.resources['nodeSelector_pool'].items():
                pod_spec['nodeSelector'][node_selector_key] = node_selector_value

    def _set_sut_resources(self, dep: dict) -> None:
        """Set replicas, resources and node selectors of the SUT's Deployment; reset ``cfg.resources`` to what it requests.

        :param dep: The SUT's Deployment.
        """
        cfg = self._config
        if 'replicas_sut' in cfg.resources:
            dep['spec']['replicas'] = cfg.resources['replicas_sut']
        pod_spec = dep['spec']['template']['spec']
        # the dbms container, else the first one
        for i_container, container in reversed(list(enumerate(pod_spec['containers']))):
            if container['name'] == 'dbms':
                break
        container = pod_spec['containers'][i_container]
        requested = self._reset_sut_resources()
        if getattr(cfg, 'sut_role', 'data') != 'placeholder':
            set_container_resources(container['resources'], {
                'requests': {'cpu': requested['req_cpu'], 'memory': requested['req_mem']},
                'limits': {'cpu': requested['limit_cpu'], 'memory': requested['limit_mem']}})
        # else: a placeholder SUT (entry point, client or helper pod; see set_sut_role)
        # keeps the template's resources; node pinning below still applies
        if cfg.use_ephemeral_storage():
            ephemeral_size = cfg.storage['storageSize']
            container['resources']['requests']['ephemeral-storage'] = ephemeral_size
            container['resources']['limits']['ephemeral-storage'] = ephemeral_size
        node_gpu = requested['node_gpu']
        node_cpu = requested['node_cpu']
        if node_gpu:
            if 'nodeSelector' not in pod_spec:
                pod_spec['nodeSelector'] = {}
            if pod_spec['nodeSelector'] is None:
                pod_spec['nodeSelector'] = {}
            pod_spec['nodeSelector']['gpu'] = node_gpu
        # a placeholder SUT holds no data, so it gets no GPU either
        if requested['req_gpu'] > 0 and getattr(cfg, 'sut_role', 'data') != 'placeholder':
            container['resources']['limits']['nvidia.com/gpu'] = requested['req_gpu']
        else:
            container['resources']['limits'].pop('nvidia.com/gpu', None)
        if 'nodeSelector' not in pod_spec:
            pod_spec['nodeSelector'] = {}
        if pod_spec['nodeSelector'] is None:
            pod_spec['nodeSelector'] = {}
        pod_spec['nodeSelector']['cpu'] = node_cpu
        if node_cpu == '':
            del pod_spec['nodeSelector']['cpu']
        for nodeSelector, value in requested['node_selectors'].items():
            if nodeSelector == 'cpu' or nodeSelector == 'gpu':
                continue
            pod_spec['nodeSelector'][nodeSelector] = value
            cfg.resources['nodeSelector'][nodeSelector] = value
        if 'sut' in cfg.nodes:
            if 'nodeSelector' not in pod_spec:
                pod_spec['nodeSelector'] = dict()
            if pod_spec['nodeSelector'] is None:
                pod_spec['nodeSelector'] = dict()
            pod_spec['nodeSelector']['type'] = cfg.nodes['sut']

    def _reset_sut_resources(self) -> dict:
        """Reset ``cfg.resources`` to what the SUT requests, keeping the per-component settings.

        Per-component replica overrides (e.g. replicas_pd, replicas_pooling)
        must survive this reset: StatefulSet documents earlier in the
        template (patched later because the documents are patched in reverse) still
        need cfg.get_num_worker() to see them.
        The same holds for per-component resources and volume sizes
        (requests_<component>, limits_<component>, storage_<component>)
        and the worker node list (nodes_worker, see -rnw).

        :return: The requested values: ``req_cpu``, ``limit_cpu``, ``req_mem``, ``limit_mem``,
            ``req_gpu``, ``node_cpu``, ``node_gpu`` and the ``node_selectors``.
        :rtype: dict
        """
        cfg = self._config
        resources = cfg.resources
        node_gpu = resources['nodeSelector'].get('gpu', '') if 'nodeSelector' in resources else ''
        requested = {
            'req_cpu': requested_resource(resources, 'requests', 'cpu'),
            'req_mem': requested_resource(resources, 'requests', 'memory'),
            'limit_cpu': requested_resource(resources, 'limits', 'cpu'),
            'limit_mem': requested_resource(resources, 'limits', 'memory'),
            # GPUs only together with the label of their node (-rgt)
            'req_gpu': int(requested_resource(resources, 'requests', 'gpu')) if node_gpu else 0,
            'node_cpu': resources['nodeSelector'].get('cpu', '') if 'nodeSelector' in resources else '',
            'node_gpu': node_gpu,
            'node_selectors': resources['nodeSelector'].copy() if 'nodeSelector' in resources else {},
        }
        replicas_overrides = {
            resource_key: resource_value
            for resource_key, resource_value in resources.items()
            if resource_key.startswith(('replicas_', 'requests_', 'limits_', 'storage_'))
            or resource_key == 'nodes_worker'
        }
        node_selector_pool = resources.get('nodeSelector_pool')
        cfg.resources = {
            'requests': {'cpu': requested['req_cpu'], 'memory': requested['req_mem'], 'gpu': requested['req_gpu']},
            'limits': {'cpu': requested['limit_cpu'], 'memory': requested['limit_mem']},
            'nodeSelector': {'cpu': requested['node_cpu'], 'gpu': requested['node_gpu']},
        }
        cfg.resources.update(replicas_overrides)
        if node_selector_pool is not None:
            cfg.resources['nodeSelector_pool'] = node_selector_pool
        return requested

    def stop_sut(
        self,
        app: str = '',
        component: str = 'sut',
        experiment: str = '',
        configuration: str = '',
    ) -> None:
        """Stop the SUT deployment and remove services, stateful sets, PodDisruptionBudgets, and optionally storage.

        :param app: App label.
        :param component: Component label (default ``'sut'``).
        :param experiment: Experiment code.
        :param configuration: DBMS configuration name.
        """
        cfg = self._config
        if len(app) == 0:
            app = cfg.appname
        if len(configuration) == 0:
            configuration = cfg.configuration
        if len(experiment) == 0:
            experiment = cfg.code
        cfg.logger.debug(
            f"stop_sut component={component} experiment={experiment} configuration={configuration}")
        # Before the SUT goes away: loading diagnostics also capture the SUT pods.
        # Only on the top-level call: the recursive calls for worker components
        # run after the SUT deployment was deleted, when its pods are vanishing.
        if cfg.experiment.loading_active and component == 'sut':
            self.stop_loading()
        if len(cfg.storage) > 0 and 'keep' in cfg.storage and cfg.storage['keep']:
            pass
        else:
            use_storage = cfg.use_storage()
            if use_storage:
                storageConfiguration = cfg.get_storage_configuration()
                name_pvc = cfg.generate_component_name(
                    app=app, component='storage',
                    experiment=cfg.storage_label, configuration=storageConfiguration)
                cfg.experiment.cluster.delete_pvc(name_pvc)
                worker_pvcs = cfg.experiment.cluster.api.get_pvc(
                    app=app, component='worker',
                    experiment=experiment, configuration=storageConfiguration)
                for pvc_name in worker_pvcs:
                    cfg.experiment.cluster.delete_pvc(pvc_name)
        deployments = cfg.experiment.cluster.api.get_deployments(
            app=app, component=component, experiment=experiment, configuration=configuration)
        for deployment in deployments:
            cfg.experiment.cluster.delete_deployment(deployment)
        stateful_sets = cfg.experiment.cluster.api.get_stateful_sets(
            app=app, component=component, experiment=experiment, configuration=configuration)
        for stateful_set in stateful_sets:
            cfg.experiment.cluster.delete_stateful_set(stateful_set)
        # A PodDisruptionBudget has the name and labels of its StatefulSet:
        # left behind, the next start of this SUT fails with AlreadyExists.
        cfg.experiment.cluster.delete_pod_disruption_budgets(
            f"app={app},component={component},experiment={experiment},configuration={configuration}")
        jobs = cfg.experiment.cluster.jobs.get_jobs(
            app=app, component=component, experiment=experiment, configuration=configuration)
        for job in jobs:
            cfg.experiment.cluster.jobs.delete_job(job)
        services = cfg.experiment.cluster.api.get_services(
            app=app, component=component, experiment=experiment, configuration=configuration)
        for service in services:
            cfg.experiment.cluster.delete_service(service)
        if component == 'sut' and getattr(cfg, 'tls_secret', None):
            # not part of "delete all": Secrets must go explicitly
            cfg.experiment.cluster.delete_secret(cfg.tls_secret)
            cfg.tls_secret = ''
        if component == 'sut' and getattr(cfg, 'ssh_secret', None):
            cfg.experiment.cluster.delete_secret(cfg.ssh_secret)
            cfg.ssh_secret = ''
        if cfg.experiment.monitoring_active and component == 'sut':
            self.stop_monitoring()
        if component == 'sut':
            if 'deployment' in cfg.deployment_infos:
                list_of_worker_components = list(cfg.deployment_infos['deployment'].keys())
                for worker_component in list_of_worker_components:
                    if worker_component != 'sut':
                        self.stop_sut(
                            app=app, component=worker_component,
                            experiment=cfg.get_experiment_name(),
                            configuration=configuration)
            if 'statefulset' in cfg.deployment_infos:
                list_of_worker_components = list(cfg.deployment_infos['statefulset'].keys())
                for worker_component in list_of_worker_components:
                    if worker_component != 'sut':
                        self.stop_sut(
                            app=app, component=worker_component,
                            experiment=experiment, configuration=configuration)
            # Jobs of their own component (a cluster's init job): otherwise only their
            # ttlSecondsAfterFinished removes them, and a restart before that fails
            # with AlreadyExists
            covered = {'sut'} | set(cfg.deployment_infos.get('deployment', {})) \
                | set(cfg.deployment_infos.get('statefulset', {}))
            for job_component in cfg.deployment_infos.get('job', {}):
                if job_component not in covered:
                    for job in cfg.experiment.cluster.jobs.get_jobs(
                            app=app, component=job_component,
                            experiment=experiment, configuration=configuration):
                        cfg.experiment.cluster.jobs.delete_job(job)
            cfg.object_storage.remove_after_stop()
