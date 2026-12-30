"""
CLI tool for managing bexhoma experiments in Kubernetes detached mode.

Provides utilities for monitoring and controlling experiment runs that
are detached from the local process, communicating with Kubernetes pods
to query status and collect results.

Authors: Patrick K. Erdelt
Copyright (C) 2021 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from bexhoma import __version__, clusters, evaluators, experiments
from bexhoma import publish
from bexhoma.benchmarks import registry
from bexhoma.cli_args import export_names
from bexhoma.experiments import call as run_call
from bexhoma.literal_files import read_config_file
from bexhoma.object_storage import BUCKET_COMPONENT, PAIR_LABEL, DashboardError, ObjectStorageError, static_prefix
from bexhoma.scripts.cli import EXPERIMENT_MODES, _find_script
from bexhoma.scripts.rerun import RerunError, rerun
from dbmsbenchmarker import benchmarker, inspector
import logging
import urllib3
import argparse
import os
import sys
import pandas as pd
from tabulate import tabulate
from datetime import datetime
from types import SimpleNamespace
from prettytable import PrettyTable, ALL

urllib3.disable_warnings()
logging.basicConfig(level=logging.ERROR)

#: ``status`` of a Kubernetes Job condition that marks it as completed.
_JOB_COMPLETE_CONDITION_TYPE = 'Complete'


def _labels(obj) -> dict:
    """Return a Kubernetes object's metadata labels, or an empty dict if unset."""
    return obj.metadata.labels or {}


def _filter_by_labels(items: list, component: str = '', experiment: str = '', configuration: str = '') -> list:
    """Filter already bulk-fetched Kubernetes objects by label, without any further API calls."""
    filtered = []
    for item in items:
        labels = _labels(item)
        if component and labels.get('component') != component:
            continue
        if experiment and labels.get('experiment') != experiment:
            continue
        if configuration and labels.get('configuration') != configuration:
            continue
        filtered.append(item)
    return filtered


def _statefulset_pvcs(pvcs: list) -> list:
    """PVCs created from a StatefulSet volumeClaimTemplate (worker, pd, tikv, ...), named bxw-{worker_name}-{i}."""
    return [pvc for pvc in pvcs if pvc.metadata.name.startswith('bxw-')]


def _worker_volumes(pvcs: list) -> dict:
    """Rows of the 'Volumes of Workers' table, keyed by PVC name, whatever the PVC's component label."""
    volumes: dict = {}
    for pvc in _statefulset_pvcs(pvcs):
        pvc_labels = _labels(pvc)
        name = pvc.metadata.name
        volumes[name] = {}
        volumes[name]['component'] = pvc_labels.get('component', "")
        volumes[name]['configuration'] = pvc_labels.get('configuration', "")
        volumes[name]['experiment'] = pvc_labels.get('experiment', "")
        volumes[name]['dbms'] = pvc_labels.get('dbms', "")
        volumes[name]['storage_class_name'] = pvc.spec.storage_class_name
        volumes[name]['storage'] = pvc.spec.resources.requests['storage']
        volumes[name]['status'] = pvc.status.phase
        volumes[name]['size'] = pvc_labels.get('volume_size', "")
        volumes[name]['used'] = pvc_labels.get('volume_used', "")
    return volumes


def _pod_status_counts(pods: list) -> dict:
    """Count already bulk-fetched Pod objects by their status phase."""
    counts: dict = {}
    for pod in pods:
        phase = pod.status.phase
        counts[phase] = counts.get(phase, 0) + 1
    return counts


def _job_is_complete(job) -> bool:
    """Return whether a bulk-fetched Job's completions target has been reached (mirrors ``ClusterJobs.get_job_status``)."""
    status = job.status
    spec = job.spec
    if status.succeeded is not None and spec.completions is not None and spec.completions <= status.succeeded:
        return True
    if status.succeeded is not None and status.succeeded > 0 and status.conditions:
        return status.conditions[0].type == _JOB_COMPLETE_CONDITION_TYPE
    return False


def _derive_phase(labels: dict, loading_active: bool, benchmarking_active: bool, current_client: str) -> str:
    """Derive a human-readable experiment phase from SUT pod labels and live pod activity.

    Mirrors the index > data > schema precedence ``LoadingCoordinator.check()``
    (``configurations/loading.py``) uses to decide whether loading has finished.

    :param labels: SUT pod labels (empty dict if no SUT pod is running).
    :type labels: dict
    :param loading_active: Whether any 'loading' component pods are currently running.
    :type loading_active: bool
    :param benchmarking_active: Whether any 'benchmarker' component pods are currently running.
    :type benchmarking_active: bool
    :param current_client: ``client`` label of a currently running benchmarker pod, if any.
    :type current_client: str
    :return: Human-readable phase, e.g. ``"Loading (data)"`` or ``"Benchmarking (run 2/3)"``.
    :rtype: str
    """
    if not labels:
        return 'Not started'
    if labels.get('loaded') != 'True':
        if 'index' in labels:
            return 'Loading (index)'
        if 'data' in labels:
            return 'Loading (data)'
        if 'schema' in labels:
            return 'Loading (schema)'
        return 'Loading' if loading_active else 'Starting'
    num_runs_planned = labels.get('num_experiment_runs_planned', '')
    num_rounds_planned = labels.get('num_rounds_planned', '')
    experiment_run = labels.get('experiment_run', labels.get('experimentRun', ''))
    if benchmarking_active:
        run_progress = f'{experiment_run}/{num_runs_planned}' if num_runs_planned else experiment_run
        round_progress = (
            f', round {current_client}/{num_rounds_planned}'
            if num_rounds_planned and current_client else '')
        return f'Benchmarking (run {run_progress}{round_progress})'
    if num_runs_planned and experiment_run == num_runs_planned:
        return 'Done'
    return 'Loaded'


#: Configuration file of the cluster, in the working directory.
CLUSTER_CONFIG = 'cluster.config'


def _parse_args() -> argparse.Namespace:
    """Print the description and parse the command line of :func:`manage`."""
    description = """This tool helps managing running Bexhoma experiments in a Kubernetes cluster.
    """
    print(description)
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('mode', help='manage experiments: stop, get status, connect to dbms or connect to dashboard, summarize, run again (run -e) or write a cleaned copy for publication (publish -e)', choices=EXPERIMENT_MODES)
    parser.add_argument('action', help='for mode dashboard/messagequeue: start or shut down the component; omit to port-forward the dashboard', nargs='?', choices=['start', 'shutdown'], default=None)
    parser.add_argument('-db', '--debug', help='dump debug informations', action='store_true')
    parser.add_argument('-fe', '--force-evaluate', help='force a re-evaluation of the results', action='store_true')
    parser.add_argument('-rp', '--report', help='write a tiered Markdown summary report (report/index.md + detail files) to the result folder; short form of -ex report', action='store_true')
    parser.add_argument('-ex', '--export', help='also write the summary in these formats, comma-separated (report: Markdown report for agents, rocrate: RO-Crate metadata of the folder); they describe the result folder after its per-connection files are cleaned up', type=export_names, default=[])
    parser.add_argument('-e', '--experiment', help='code of experiment', default=None)
    parser.add_argument('-c', '--connection', help='name of DBMS', default=None)
    parser.add_argument('-y', '--yes', help='for mode stop without -e and -c: stop all experiments without asking', action='store_true')
    parser.add_argument('-v', '--verbose', help='gives more details about Kubernetes objects', action='store_true')
    parser.add_argument('-cx', '--context', help='context of Kubernetes (for a multi cluster environment), default is current context', default=None)
    parser.add_argument('-o', '--output', help='for mode publish: folder of the cleaned copy, its zip and the mapping of the pseudonyms', default='publish')
    parser.add_argument('-rd', '--redact', help='for mode publish: a further term to replace by <redacted>, can be repeated', action='append', default=[])
    parser.add_argument('-ow', '--overwrite', help='for mode publish: replace an existing cleaned copy', action='store_true')
    return parser.parse_args()


def _set_debug_logging() -> None:
    """Log everything of bexhoma and of the loader threads (``-db``)."""
    logging.basicConfig(level=logging.DEBUG)
    logger_bexhoma = logging.getLogger('bexhoma')
    logger_bexhoma.setLevel(logging.DEBUG)
    logger_loader = logging.getLogger('load_data_asynch')
    logger_loader.setLevel(logging.DEBUG)


def _cluster(args, **kwargs):
    """The cluster of ``cluster.config``, in the context of ``-cx``."""
    return clusters.Kubernetes(CLUSTER_CONFIG, context=args.context, **kwargs)


def _confirm_stop_all(cluster) -> bool:
    """Ask before ``stop`` without ``-e`` and ``-c`` ends every experiment of the namespace.

    The namespace may be shared, so these can be experiments of other people.

    :param cluster: The cluster.
    :return: Whether to go on; False without a terminal to ask at.
    """
    running = sorted({_labels(pod)['experiment'] for pod in cluster.api.list_pods_full(app=cluster.appname)
                      if 'experiment' in _labels(pod)})
    print(f"This stops all experiments in the namespace, also those of others: {', '.join(running) or 'no pods found'}")
    if not sys.stdin.isatty():
        print("bexhoma stop: name an experiment (-e) or a DBMS (-c), or confirm with -y")
        return False
    return input("Stop all? [y/N] ").strip().lower() in ('y', 'yes')


def _stop(args) -> None:
    """Stop all components, of one connection (``-c``) or of one experiment (``-e``)."""
    cluster = _cluster(args)
    if args.experiment is None:
        if not args.connection and not args.yes and not _confirm_stop_all(cluster):
            print("Nothing stopped")
            sys.exit(1)
        connection = args.connection if args.connection is not None else ''
        cluster.components.stop_sut(configuration=connection)
        cluster.components.stop_monitoring(configuration=connection)
        cluster.components.stop_loading(configuration=connection)
        cluster.components.stop_benchmarker(configuration=connection)
        return
    experiment = experiments.ExperimentBase(cluster=cluster, code=args.experiment)
    experiment.stop_sut()
    experiment.stop_monitoring()
    experiment.stop_loading()
    experiment.stop_benchmarker()
    cluster.exec.kubectl_checked('delete all -l experiment='+args.experiment, missing_ok=True)
    # "all" does not include Secrets (TLS material and SSH keys of the SUTs)
    cluster.delete_secrets('experiment='+args.experiment+',component=tls')
    cluster.delete_secrets('experiment='+args.experiment+',component=ssh')
    # nor buckets; those of persistent storage are not the experiment's and stay
    failures = cluster.object_storage.remove_of_experiment(args.experiment)
    for failure in failures:
        print(f"{'Object storage':30s}: not removed: {failure}")
    if failures:
        sys.exit(1)


def _experiment_of_result(cluster, code: str, workload_properties: dict):
    """Rebuild the experiment of a result folder from its ``queries.config``.

    :param cluster: The cluster.
    :param code: Code of the experiment.
    :param workload_properties: Content of ``queries.config``.
    :return: An experiment of the class registered for the workload type.
    """
    # Reconstructing an experiment object from just its code must not
    # silently fall back to the experiment class's default SF:
    # that default is written into
    # dbmsbenchmarker's process-global parameter.defaultParameters and
    # can leak into a re-evaluated queries.config on -fe, corrupting
    # Power@Size/Throughput/Throughput[SF/h] for an experiment that
    # never actually used that scale factor.
    sf_kwargs = {}
    if 'SF' in workload_properties.get('defaultParameters', {}):
        sf_kwargs['SF'] = workload_properties['defaultParameters']['SF']
    # the benchmark registered for the workload type names the experiment class;
    # a type no benchmark claims (or one without a class of its own) uses the base class
    descriptor = registry.descriptor_for_type(workload_properties['type'])
    if descriptor is not None and descriptor.experiment is not None:
        experiment = descriptor.experiment(cluster=cluster, code=code, **sf_kwargs)
    else:
        experiment = experiments.ExperimentBase(cluster=cluster, code=code)
    # Reconstructing from just type/SF leaves experiment.workload at its
    # __init__ defaults (e.g. monitoring_components={}). evaluate_results()
    # uses self.workload['monitoring_components'] to decide which extra
    # component types to re-transform on the dashboard pod (the 4 hardcoded
    # ones there don't include 'benchmarking', the SUT-during-benchmarking
    # component) - without restoring the persisted dict first, -fe silently
    # skips re-transforming it and build_summary_monitoring() then has nothing
    # to iterate for that phase, even though the raw per-connection metric
    # files are still on disk.
    experiment.workload.update(workload_properties)
    experiment.num_tenants = workload_properties.get('num_tenants', 0)
    experiment.tenant_per = workload_properties.get('tenant_per', '')
    experiment.multi_tenant_volume = workload_properties.get('multi_tenant_volume', False)
    # options the folder records only in the call of the run, e.g. whether -m was given
    run_call.restore_options(experiment, run_call.read_calls(cluster.resultfolder+"/"+code))
    return experiment


def _summary(args) -> None:
    """Show the summary of an experiment (``-e``), re-evaluated with ``-fe``; exit 1 if a test failed."""
    if args.experiment is None:
        return
    # -fe re-evaluates by executing a command inside the running dashboard pod,
    # which needs a live cluster connection; a plain summary only reads local files.
    cluster = _cluster(args, connect=args.force_evaluate)
    resultfolder = cluster.config['benchmarker']['resultfolder']
    code = args.experiment
    # JSON since DBMS-Benchmarker stores its configs so, a Python literal in older result folders
    workload_properties = read_config_file(resultfolder+"/"+code+"/queries.config")
    experiment = _experiment_of_result(cluster, code, workload_properties)
    if args.force_evaluate:
        experiment.evaluate_results()
        # workflow_planned is only persisted to queries.config here, not by
        # evaluate_results() itself; without it show_summary() raises KeyError
        # if the original run crashed before reaching this point.
        experiment.store_workflow_results()
    experiment.show_summary(write_report=args.report, exports=args.export)
    # exit 1 when a test of the summary failed, like a run
    sys.exit(experiment.tests_outcome())


def _run(args) -> None:
    """Run the experiment ``-e`` again, from the call recorded in its result folder; exit with its exit code."""
    if args.experiment is None:
        print("bexhoma run: name the experiment to run again with -e <code>")
        sys.exit(1)
    cluster = _cluster(args, connect=False)
    try:
        returncode = rerun(cluster.resultfolder, args.experiment, _find_script, context=args.context)
    except RerunError as error:
        print(f"bexhoma run: {error}")
        sys.exit(1)
    sys.exit(returncode)


def _publish(args) -> None:
    """Write a cleaned copy of the result folder of ``-e`` for publication (#1131); exit 1 if refused or failed."""
    if args.experiment is None:
        print("bexhoma publish: name the experiment to publish with -e <code>")
        sys.exit(1)
    cluster = _cluster(args, connect=False)
    folder = cluster.resultfolder+"/"+args.experiment
    if not os.path.isdir(folder):
        print(f"bexhoma publish: no result folder {folder}")
        sys.exit(1)
    contexts = cluster.config['credentials']['k8s'].get('context', {})
    ids = publish.collect_identifiers(
        folder,
        namespaces=[c.get('namespace', '') for c in contexts.values() if isinstance(c, dict)],
        contexts=list(contexts),
        extra_terms=args.redact,
        resultfolder=cluster.resultfolder,
    )
    try:
        result = publish.publish_result_folder(folder, args.output, cluster.config.get('dockers', {}), ids,
                                               version=__version__, overwrite=args.overwrite)
    except publish.PublishError as error:
        print(f"bexhoma publish: {error}")
        sys.exit(1)
    print(f"Cleaned copy: {result.folder}")
    if result.zip_file:
        print(f"Zip: {result.zip_file}")
    print(f"Mapping of the pseudonyms (keep private, do not publish): {result.mapping_file}")
    print("Left out: " + (", ".join(f"{n} *{s}" for s, n in sorted(result.dropped.items())) or "nothing"))
    print("Replaced: " + (", ".join(f"{n} {k}" for k, n in sorted(result.replaced.items())) or "nothing"))
    if result.warnings:
        print(f"Check by hand ({len(result.warnings)} numbers that look like public addresses, listed in "
              f"{publish.PUBLISHING_FILE}):")
        for warning in result.warnings[:20]:
            print(f"  {warning}")


def _dashboard(args) -> None:
    """Start or shut down the dashboard, or forward its ports."""
    cluster = _cluster(args)
    if args.action == 'start':
        cluster.components.start_dashboard()
    elif args.action == 'shutdown':
        cluster.components.stop_dashboard()
    else:
        cluster.components.forward_dashboard_ports()


def _messagequeue(args) -> None:
    """Start or shut down the message queue."""
    cluster = _cluster(args)
    if args.action == 'shutdown':
        cluster.components.stop_messagequeue()
    else:
        cluster.components.start_messagequeue()


def _localdashboard(args) -> None:
    """Run the dashboard of DBMS-Benchmarker locally on the result folder."""
    cluster = _cluster(args)
    resultfolder = cluster.config['benchmarker']['resultfolder']
    sys.argv += ['-r', resultfolder]
    sys.argv.remove('localdashboard')
    from dbmsbenchmarker.scripts import dashboardcli
    dashboardcli.startup()


def _localresults(args) -> None:
    """Print the experiments of the local result folder."""
    cluster = _cluster(args)
    # path of folder containing experiment results
    resultfolder = cluster.resultfolder
    # create evaluation object for result folder
    evaluate = inspector.inspector(resultfolder)
    # dataframe of experiments
    df = evaluate.get_experiments_preview().sort_values('time')
    df = df.reset_index()
    df['info'] = df['info'].str.replace('. ', '.\n')
    pt = PrettyTable()
    pt.field_names = df.columns
    pt.align['info'] = 'r'  # 'r' for right alignment
    pt.hrules = ALL
    for _, row in df.iterrows():
        pt.add_row(row)
    print(pt)


def _data(args) -> None:
    """Print the size of the data directory, as the dashboard pod sees it."""
    from bexhoma.cluster.components import DATA_VOLUME_PATH
    from bexhoma.cluster.process import EXEC_LONG_TIMEOUT_SECONDS
    cluster = _cluster(args)
    dashboard_name = cluster.components.get_dashboard_pod_name()
    if len(dashboard_name) > 0:
        # du of a large volume on a network file system takes long
        _, stdout, stderr = cluster.exec.execute_command_in_pod(
            f'du -h {DATA_VOLUME_PATH}/', pod=dashboard_name, container='dashboard',
            timeout=EXEC_LONG_TIMEOUT_SECONDS)
        print(stdout)


def _jupyter(args) -> None:
    """Start a Jupyter notebook server on the collector notebooks in notebooks/, for this computer only."""
    import subprocess
    cmd = ["jupyter", "notebook", "--notebook-dir", "notebooks", "--NotebookApp.ip", "127.0.0.1", "--no-browser"]
    subprocess.Popen(cmd)


def _master(args) -> None:
    """Forward the port of a SUT."""
    cluster = _cluster(args)
    cluster.components.forward_sut_port(experiment=args.experiment, configuration=args.connection)


def _print_cluster_components(cluster, all_pods: list, all_pvcs: list) -> None:
    """Print the state of the dashboard, Prometheus, message queue, agent model server, data and result directory."""
    dashboard_pods = _filter_by_labels(all_pods, component='dashboard')
    if dashboard_pods:
        print(f"Dashboard: {dashboard_pods[0].status.phase}")
        # get cluster monitoring Prometheus
        if cluster.components.is_monitoring_healthy():
            print("Cluster Prometheus: {}".format("Running"))
        else:
            print("Cluster Prometheus: {}".format("Not running"))
    else:
        print("Dashboard: {}".format("Not running"))
        print("Cluster Prometheus: {}".format("Unknown"))
    messagequeue_pods = _filter_by_labels(all_pods, component='messagequeue')
    if messagequeue_pods:
        print(f"Message Queue: {messagequeue_pods[0].status.phase}")
    else:
        print("Message Queue: Not running")
    # the self-hosted LLM the agent harness talks to
    model_server_pods = [
        pod for pod in _filter_by_labels(all_pods, component='agent')
        if _labels(pod).get('role') == 'model-server'
    ]
    if model_server_pods:
        print(f"Agent Model Server: {model_server_pods[0].status.phase}")
    else:
        print("Agent Model Server: Not running")
    if _filter_by_labels(all_pvcs, component='data-source'):
        print("Data Directory: {}".format("Running"))
    else:
        print("Data Directory: {}".format("Missing"))
    if _filter_by_labels(all_pvcs, component='results'):
        print("Result Directory: {}".format("Running"))
    else:
        print("Result Directory: {}".format("Missing"))


def _storage_volumes(pvcs: list) -> dict:
    """Rows of the 'Volumes' table: the volumes of the SUTs, keyed by PVC name."""
    volumes: dict = {}
    for pvc in _filter_by_labels(pvcs, component='storage'):
        pvc_labels = _labels(pvc)
        name = pvc.metadata.name
        volumes[name] = {}
        volumes[name]['configuration'] = pvc_labels['configuration']
        volumes[name]['experiment'] = pvc_labels['experiment']
        volumes[name]['loaded [s]'] = pvc_labels['loaded']
        volumes[name]['timeLoading [s]'] = pvc_labels.get('time_loading', "")
        volumes[name]['dbms'] = pvc_labels['dbms']
        volumes[name]['storage_class_name'] = pvc.spec.storage_class_name
        volumes[name]['storage'] = pvc.spec.resources.requests['storage']
        volumes[name]['status'] = pvc.status.phase
        volumes[name]['size'] = pvc_labels.get('volume_size', "")
        volumes[name]['used'] = pvc_labels.get('volume_used', "")
    return volumes


def _print_volume_table(volumes: dict, title: str) -> None:
    """Print a table of volumes, if there are any."""
    if len(volumes) > 0:
        df = pd.DataFrame(volumes).T
        df = df.reindex(index=evaluators.natural_sort(df.index))
        h = [title] + list(df.columns)
        print(tabulate(df, headers=h, tablefmt="grid", floatfmt=".2f", showindex="always"))


def _buckets(cluster) -> dict:
    """The bucket claims of the cluster; empty unless ``cluster.config`` declares an object store with claims."""
    if not any(store.source == 'claim' for store in cluster.object_stores.values()):
        return {}
    try:
        claims = cluster.object_storage.list_claims(f'app={cluster.appname},component={BUCKET_COMPONENT}')
    except ObjectStorageError as error:
        print(error)
        return {}
    buckets = {}
    for claim in claims:
        labels = claim['metadata'].get('labels', {})
        buckets[claim['metadata']['name']] = {
            'configuration': labels.get('configuration', ''), 'experiment': labels.get('experiment', ''),
            'dbms': labels.get('dbms', ''), 'store': labels.get('store', ''),
            'pair': labels.get(PAIR_LABEL, ''), 'status': (claim.get('status') or {}).get('phase', '')}
    return buckets


def _prefixes(cluster, pvcs: list, pods: list) -> dict:
    """Rows of the 'Prefixes' table: what bexhoma keeps in the ``static`` object stores, from the marker objects.

    A bucket may be shared with other namespaces and clusters, whose volumes are not visible here.

    :param cluster: The cluster.
    :param pvcs: The bulk-fetched volumes; the pair id tells which prefix belongs to them.
    :param pods: The bulk-fetched pods; the SUTs carry the pair id, too.
    """
    stores = [store for store in cluster.object_stores.values() if store.source == 'static']
    volumes = {_labels(pvc)[PAIR_LABEL] for pvc in pvcs if PAIR_LABEL in _labels(pvc)}
    suts = {_labels(pod)[PAIR_LABEL] for pod in _filter_by_labels(pods, component='sut') if PAIR_LABEL in _labels(pod)}
    prefixes = {}
    for store in stores:
        try:
            markers = cluster.object_storage.markers(store)
        except ObjectStorageError as error:
            print(f'Prefixes in object store {store.name} are unknown: {error}')
            if isinstance(error, DashboardError):
                break   # no store can be read
            continue
        for marker in markers:
            pair = marker['pair']
            status = 'In use' if pair in suts else 'Kept' if pair in volumes else 'No volume'
            prefixes[f"{store.name}: {static_prefix(store, marker['name'])}"] = {
                'configuration': marker.get('configuration', ''), 'experiment': marker.get('experiment', ''),
                'dbms': marker.get('dbms', ''), 'bucket': store.bucket, 'created': marker.get('created', ''),
                'pair': pair, 'status': status}
    return prefixes


def _names(objects: list, component: str, experiment: str, configuration: str) -> list:
    """Names of the objects of a component of a configuration."""
    return [o.metadata.name for o in _filter_by_labels(objects, component=component, experiment=experiment, configuration=configuration)]


def _component_pods(component: str, title: str, experiment: str, configuration: str, experiment_pods: list,
                    listed) -> list:
    """The pods of a component of a configuration; with ``-v`` (``listed``) also its controllers and services.

    :param component: ``component`` label.
    :param title: Name of the component in the printed lines, e.g. ``'Worker'``.
    :param listed: The bulk-fetched Deployments, StatefulSets and Services, or None without ``-v``.
    """
    if listed is not None:
        if component == 'sut':
            print("Deployments", _names(listed.deployments, component, experiment, configuration))
        else:
            print("Stateful Sets", _names(listed.stateful_sets, component, experiment, configuration))
        print(f"{title} Services", _names(listed.services, component, experiment, configuration))
    pods = _filter_by_labels(experiment_pods, component=component, configuration=configuration)
    if listed is not None:
        print(f"{title} Pods", [pod.metadata.name for pod in pods])
    return pods


def _sut_cells(row: dict, pods: list, pod_labels: dict) -> dict:
    """Fill the SUT cells of a configuration's row (pod state, loading time, use case).

    :return: The labels of the (last) SUT pod, empty if there is none.
    """
    sut_labels = {}
    for pod in pods:
        status = pod.status.phase
        labels = pod_labels[pod.metadata.name]
        sut_labels = labels
        run_label = labels.get('experiment_run', labels.get('experimentRun'))
        experiment_run_display = f'{run_label}. ' if run_label else ''
        row['sut'] = "{pod} ({experiment_run}{status})".format(pod='', experiment_run=experiment_run_display, status=status)
        if 'loaded' in labels:
            if labels['loaded'] == 'True':
                row['loaded [s]'] = labels['time_loading']
            elif 'time_loading_start' in labels:
                dt_object = datetime.fromtimestamp(int(labels['time_loading_start']))
                t = dt_object.strftime('%Y-%m-%d %H:%M:%S')
                row['loaded [s]'] = 'Started at '+t
        row['use case'] = labels.get('usecase', "")
    return sut_labels


def _benchmarker_cell(pods: list, pod_labels: dict) -> str:
    """The benchmarker cell of a configuration's row: number of pods per client and state."""
    num_pods: dict = {}
    for pod in pods:
        labels = pod_labels[pod.metadata.name]
        client_display = '{}. '.format(labels['client']) if 'client' in labels else ''
        status_extended = "{pod} ({client}{status})".format(pod='', client=client_display, status=pod.status.phase)
        num_pods[status_extended] = 1 if status_extended not in num_pods else num_pods[status_extended]+1
    return "".join(f"{number}x{status}" for status, number in num_pods.items())


def _configuration_row(experiment: str, configuration: str, experiment_pods: list, pod_labels: dict,
                       listed, all_jobs) -> dict:
    """The row of a configuration in the status table of its experiment.

    :param listed: The bulk-fetched Deployments, StatefulSets and Services, or None without ``-v``.
    :param all_jobs: The bulk-fetched Jobs, or None without ``-v``.
    """
    row = {'sut': '', 'loaded [s]': ''}
    pods = _component_pods('sut', 'SUT', experiment, configuration, experiment_pods, listed)
    sut_labels = _sut_cells(row, pods, pod_labels)
    pods = _component_pods('worker', 'Worker', experiment, configuration, experiment_pods, listed)
    row['worker'] = "".join(f"({number} {status})" for status, number in _pod_status_counts(pods).items())
    pods = _component_pods('pool', 'Pooling', experiment, configuration, experiment_pods, listed)
    row['pool'] = "".join(f"{number} ({status})" for status, number in _pod_status_counts(pods).items())
    pods = _component_pods('loading', 'Loading', experiment, configuration, experiment_pods, listed)
    loading_active = len(pods) > 0
    row['loading'] = "".join(f"({number} {status})" for status, number in _pod_status_counts(pods).items())
    pods = _component_pods('monitoring', 'Monitoring', experiment, configuration, experiment_pods, listed)
    row['monitoring'] = "".join("{pod} ({status})".format(pod='', status=pod.status.phase) for pod in pods)
    if all_jobs is not None:
        # status per job
        for job in _filter_by_labels(all_jobs, component='benchmarker', experiment=experiment, configuration=configuration):
            print(job.metadata.name, _job_is_complete(job))
    pods = _filter_by_labels(experiment_pods, component='benchmarker', configuration=configuration)
    if listed is not None:
        print("Benchmarker Pods", [pod.metadata.name for pod in pods])
    benchmarking_active = len(pods) > 0
    current_client = pod_labels[pods[0].metadata.name].get('client', '') if pods else ''
    row['benchmarker'] = _benchmarker_cell(pods, pod_labels)
    row['phase'] = _derive_phase(sut_labels, loading_active, benchmarking_active, current_client)
    return row


def _print_experiment_status(experiment: str, all_pods: list, listed, all_jobs, verbose: bool) -> None:
    """Print the status table of one experiment: a row per configuration."""
    if verbose:
        print(experiment)
    apps = {}
    experiment_pods = _filter_by_labels(all_pods, experiment=experiment)
    pod_labels = {pod.metadata.name: _labels(pod) for pod in experiment_pods}
    configurations = {
        labels['configuration'] for labels in pod_labels.values() if 'configuration' in labels
    }
    for configuration in configurations:
        logging.debug(configuration)
        apps[configuration] = _configuration_row(experiment, configuration, experiment_pods, pod_labels,
                                                 listed, all_jobs)
    df = pd.DataFrame(apps)
    df = df.T
    df.sort_index(inplace=True)
    df.index.name = experiment
    h = [df.index.name] + list(df.columns)
    if verbose:
        # this shows all columns even if empty
        df = df.reindex(index=evaluators.natural_sort(df.index))
        print(tabulate(df, headers=h, tablefmt="grid", floatfmt=".2f", showindex="always"))
    else:
        # this shows only columns with not all empty
        df_empty = df.eq('')
        df_short = df.drop(df_empty.columns[df_empty.all()].tolist(), axis=1)
        h_short = [df_short.index.name] + list(df_short.columns)
        print(tabulate(df_short, headers=h_short, tablefmt="grid", floatfmt=".2f", showindex="always"))


def _status(args) -> None:
    """Print the state of the cluster's components, the volumes and every experiment."""
    cluster = _cluster(args)
    app = cluster.appname
    # single bulk fetch per resource kind: every Pod and PVC is read once
    # here and then filtered/grouped in memory below, instead of issuing
    # one Kubernetes API call per pod/pvc/component/configuration
    all_pods = cluster.api.list_pods_full(app=app)
    all_pvcs = cluster.api.list_pvcs_full(app=app)
    listed = None
    all_jobs = None
    if args.verbose:
        listed = SimpleNamespace(
            deployments=cluster.api.list_deployments_full(app=app),
            stateful_sets=cluster.api.list_stateful_sets_full(app=app),
            services=cluster.api.list_services_full(app=app))
        all_jobs = cluster.api.list_jobs_full(app=app)
    _print_cluster_components(cluster, all_pods, all_pvcs)
    _print_volume_table(_storage_volumes(all_pvcs), 'Volumes')
    # every StatefulSet volumeClaimTemplate PVC, whatever its component label (worker, pd, tikv, ...)
    _print_volume_table(_worker_volumes(all_pvcs), 'Volumes of Workers')
    _print_volume_table(_buckets(cluster), 'Buckets')
    _print_volume_table(_prefixes(cluster, all_pvcs, all_pods), 'Prefixes')
    experiment_set = {
        _labels(pod)['experiment'] for pod in all_pods if 'experiment' in _labels(pod)
    }
    for experiment in experiment_set:
        _print_experiment_status(experiment, all_pods, listed, all_jobs, args.verbose)


#: Mode of :func:`manage` -> what it does.
MODES = {
    'stop': _stop,
    'summary': _summary,
    'run': _run,
    'publish': _publish,
    'dashboard': _dashboard,
    'messagequeue': _messagequeue,
    'localdashboard': _localdashboard,
    'localresults': _localresults,
    'data': _data,
    'jupyter': _jupyter,
    'master': _master,
    'status': _status,
}


def manage() -> None:
    """Run the experiments manager (``bexperiments``) with the command line in ``sys.argv``."""
    args = _parse_args()
    if args.debug:
        _set_debug_logging()
    MODES[args.mode](args)
    benchmarker.logger.setLevel(logging.ERROR)


# `python -m bexhoma.scripts.experimentsmanager ...` runs the same as `bexperiments ...`;
# without this the module was only imported and nothing happened
if __name__ == '__main__':
    manage()
