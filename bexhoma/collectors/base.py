"""
Base collector class for aggregating results from multiple bexhoma experiments.

Provides :func:`get_non_constant`, :func:`get_phase_factors` and :class:`CollectorBase`, which handles reading
workload and connection configurations, collecting performance metrics per
client and per phase, and aggregating monitoring time-series data across
experiment codes — including multi-tenant variants. Subclasses override
:meth:`CollectorBase.get_evaluator` to supply the benchmark-specific evaluator.

Authors: Patrick K. Erdelt
Copyright (C) 2020 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import pandas as pd


from bexhoma import console, evaluators
from bexhoma.evaluators.base import natural_sort
from bexhoma.literal_files import read_config_file, read_literal_file
from bexhoma.monitoring_math import counter_total, read_connections, scoped_job_connections

__all__ = ["CollectorBase", "get_non_constant", "get_phase_factors", "metric_is_active"]


def metric_is_active(metric):
    """
    Whether a metric definition from ``connections.config`` is active.

    ``active`` defaults to true and may be a bool or the string ``'True'``/``'False'``.

    :param metric: A metric definition.
    :type metric: dict
    :rtype: bool
    """
    return str(metric.get('active', True)).strip().lower() != 'false'


def get_non_constant(df):
    """
    Filters a DataFrame to keep only columns whose values vary across rows.

    :param df: Input DataFrame.
    :type df: pandas.DataFrame
    :return: DataFrame containing only non-constant columns.
    :rtype: pandas.DataFrame
    """
    def is_not_constant(s):
        return s.nunique(dropna=False) > 1
    return df.loc[:, df.apply(is_not_constant)]


#: Connection columns that describe how a phase was set up, as opposed to what
#: it measured (``time_*``, ``benchmark_*``) or which pod ran it (``host_pod_uid``,
#: disk usage). Exact names first, then prefixes.
_FACTOR_COLUMNS = ('configuration', 'experiment_run', 'client', 'pods', 'dockerimage',
                   'threads', 'num_worker', 'loading_pods', 'host_node',
                   'type_tenants', 'num_tenants', 'vol_tenants', 'data_source')
_FACTOR_PREFIXES = ('host_requests_', 'host_limits_', 'arg_', 'sut_parameters_', 'sut_storage_',
                    'loading_parameters_', 'benchmarking_parameters_', 'ddl_')
#: Names the cluster generates: they differ without being a setting.
_NO_FACTORS = ('sut_parameters_BEXHOMA_S3_BUCKET', 'sut_parameters_BEXHOMA_S3_PREFIX')
#: Shown first, in this order, when they vary; ``configuration`` always.
_PHASE_IDENTITY = ('configuration', 'experiment_run', 'client')


def get_phase_factors(df_connections):
    """
    Returns one row per phase with the setup factors that differ between phases.

    A phase is named by position (``<configuration>-<experiment_run>-<client>``);
    what it was - its cores, its number of benchmarker pods, its DBMS settings -
    is spread over the connection metadata. This table puts it on the phase's
    row, for every benchmark, from :meth:`get_connections_of_experiment` (or
    :meth:`CollectorBase.get_connections` for several experiments):

    1. Only setup columns are considered (:data:`_FACTOR_COLUMNS`,
       :data:`_FACTOR_PREFIXES`), never measurements or per-pod identifiers.
    2. ``None``, NaN and empty strings count as "not set", as in ``connections.md``.
    3. Rows collapse to one per phase; a column with more than one value within
       a phase (e.g. parameters of parallel benchmarks of a mixed workload) is
       not a property of the phase and is left out.
    4. Of the rest, only columns that differ between phases are kept
       (:func:`get_non_constant`); ``configuration`` is always kept.
    5. Generated names that contain the experiment code, a column that only
       repeats the configuration name, and tenant columns of an experiment
       without tenants are no factors and are left out.

    :param df_connections: Connection metadata, one row per pod/client, with
        ``phase``, ``configuration`` and ``code`` columns.
    :type df_connections: pandas.DataFrame
    :return: Index ``phase`` (natural order), columns ``configuration`` then the
        factors; empty when the input is.
    :rtype: pandas.DataFrame
    """
    if df_connections is None or df_connections.empty or 'phase' not in df_connections:
        return pd.DataFrame()
    df = df_connections.copy()
    columns = [c for c in df.columns
               if (c in _FACTOR_COLUMNS or str(c).startswith(_FACTOR_PREFIXES)) and c not in _NO_FACTORS]
    # Without tenants the tenant parameters are inert: a DBMS with multi-tenancy
    # records them as "" / 0, one without does not record them at all.
    if 'num_tenants' in df and pd.to_numeric(df['num_tenants'], errors='coerce').fillna(0).eq(0).all():
        columns = [c for c in columns if 'tenant' not in str(c).lower()]
    codes = df['code'].astype(str) if 'code' in df else pd.Series('', index=df.index)
    factors = df[columns].map(
        lambda value: str(value) if isinstance(value, (list, dict, tuple, set)) else value)
    factors = factors.map(lambda value: pd.NA if value is None or (
        isinstance(value, str) and value.strip() in ('', 'None')) else value)
    factors = factors.mask(factors.isna(), pd.NA)

    def generated(column):
        # plain strings: pandas 3 keeps a missing value as NaN under astype(str)
        return any(code and code in str(value) for code, value in zip(codes, factors[column]))

    factors = factors[[c for c in factors.columns if c == 'configuration' or not generated(c)]]
    per_phase = factors.groupby(df['phase'].astype(str), sort=False)
    within = per_phase.nunique(dropna=False)
    single = [c for c in factors.columns if c == 'configuration' or within[c].max() <= 1]
    # first() skips missing values, so a phase that set a column takes its value
    table = per_phase[single].first()
    varying = get_non_constant(table.drop(columns=['configuration'], errors='ignore'))
    if 'configuration' in table:
        configuration = [str(value).lower() for value in table['configuration']]
        varying = varying[[c for c in varying.columns
                           if [str(value).lower() for value in varying[c]] != configuration]]
        varying.insert(0, 'configuration', table['configuration'])
    first = [c for c in _PHASE_IDENTITY if c in varying]
    varying = varying[first + [c for c in varying.columns if c not in first]]
    varying = varying.reindex(index=natural_sort(varying.index))
    return varying.rename_axis(index='phase')


class CollectorBase:
    """
    Base class for collecting and aggregating results from several experiments.

    Subclasses override :meth:`get_evaluator` to return a benchmark-specific
    evaluator. All data retrieval and aggregation methods are defined here.

    :Date: 2025-07-22
    :Version: 0.8.10
    """
    def __init__(self, path, codes):
        """
        :param path: Base filesystem path that contains the experiment directories.
        :type path: str
        :param codes: List of experiment codes to collect results for.
        :type codes: list[str]
        """
        self.path = path
        self.codes = codes
        self.with_monitoring = True
        evaluation = self.get_evaluator(codes[0])
        self.df_metrics = self.get_metrics(evaluation)

    def get_metrics_metadata(self):
        """
        Returns the metrics metadata DataFrame built during initialisation.

        :return: DataFrame listing monitored hardware metrics and their metadata.
        :rtype: pandas.DataFrame
        """
        return self.df_metrics

    def get_workload(self, code=''):
        """
        Returns the workload configuration of an experiment.

        Reads the ``queries.config`` file for the given experiment code and
        returns its contents as a dictionary.  The ``tenant_per`` key is
        normalised to the string ``'None'`` when absent or empty.

        :param code: Experiment identifier. Defaults to the first code in ``self.codes``.
        :type code: str
        :return: Workload properties dictionary.
        :rtype: dict
        """
        if code == '':
            code = self.codes[0]
        workload_properties = read_config_file(self.path + "/" + code + "/queries.config")
        if 'tenant_per' not in workload_properties or workload_properties['tenant_per'] == '':
            workload_properties['tenant_per'] = 'None'
        return workload_properties

    #: Monitoring components every experiment collects; an experiment can add more in the
    #: ``monitoring_components`` of its ``queries.config`` (e.g. ``datagenerator``).
    BASE_COMPONENTS = ('loading', 'benchmarking', 'loader', 'benchmarker')

    def known_components(self) -> list:
        """
        The monitoring components of the experiments of this collector.

        :return: :data:`BASE_COMPONENTS` and the ``monitoring_components`` of every
            experiment's workload, sorted.
        :rtype: list[str]
        """
        components = set(self.BASE_COMPONENTS)
        for code in self.codes:
            components |= set(self.get_workload(code).get('monitoring_components') or {})
        return sorted(components)

    def _check_component(self, component: str) -> None:
        """
        Refuse a monitoring component the experiments do not have.

        Asking for one would otherwise return an empty DataFrame without a word.

        :param component: Component name, e.g. ``'benchmarking'``.
        :raises ValueError: When monitoring is on and no experiment has the component.
        """
        if not self.with_monitoring:
            return
        known = self.known_components()
        if component not in known:
            raise ValueError(f"unknown monitoring component {component!r}; the experiments have {known}")

    def get_monitored_components(self, code=''):
        """
        Returns a DataFrame of monitored components defined in the workload configuration.

        :param code: Experiment identifier. Defaults to the first code in ``self.codes``.
        :type code: str
        :return: DataFrame indexed by component key with a ``description`` column,
                 or an empty DataFrame when monitoring is disabled.
        :rtype: pandas.DataFrame
        """
        if not self.with_monitoring:
            return pd.DataFrame()
        monitoring_components = self.get_workload(code=code)['monitoring_components']
        return pd.DataFrame.from_dict(monitoring_components, orient='index', columns=['description'])

    def get_performance_single(self, evaluation=None):
        """
        Returns unaggregated benchmarking performance metrics per client.

        Retrieves the benchmarking DataFrame from the evaluator, sorts it by
        experiment run and client, and returns the result without further aggregation.

        :param evaluation: Evaluator instance. Defaults to the first code's evaluator.
        :type evaluation: object
        :return: DataFrame of per-client performance metrics sorted by
                 ``code``, ``experiment_run``, and ``client``.
        :rtype: pandas.DataFrame
        """
        if evaluation is None:
            evaluation = self.get_evaluator()
        df = evaluation.get_df_benchmarking()
        if not df.empty:
            df = df.sort_values(['code', 'experiment_run', 'client'])
        else:
            console.info(evaluation.code, "is empty")
        return df

    def get_performance_aggregated_per_phase(self, type="benchmarking"):  # noqa: A002 - public keyword type=, callers and notebooks pass it by name (kept, #960)
        """
        Combines aggregated performance results per phase from all experiment codes.

        Groups by the ``phase`` column (``configuration-experiment_run-client``),
        aggregating all parallel benchmark jobs within the same phase into a single row.
        The ``job`` column is dropped from the output.  The result index is the
        code-prefixed phase identifier
        (``<code>-<configuration>-<experiment_run>-<client>``).

        :param type: Component type passed to the aggregation call (currently unused).
        :type type: str
        :return: Combined DataFrame of aggregated performance metrics, one row per phase.
        :rtype: pandas.DataFrame
        """
        df_performance = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df = self.get_performance_single(evaluation)
            df = evaluation.benchmarking_set_datatypes(df)
            df_aggregated = evaluation.benchmarking_aggregate_by_parallel_pods(
                df, columns=['phase']
            )
            if df_aggregated.empty:
                continue
            df_aggregated.index = evaluation.code + '-' + df_aggregated.index.astype(str)
            df_aggregated['phase'] = evaluation.code + '-' + df_aggregated['phase'].astype(str)
            df_aggregated['configuration'] = evaluation.code + '-' + df_aggregated['configuration'].astype(str)
            df_aggregated.drop('connection', axis=1, inplace=True)
            df_aggregated.drop('job', axis=1, inplace=True, errors='ignore')
            df_aggregated['code'] = df_aggregated['code'].astype(str)
            df_aggregated = df_aggregated.drop(columns=['pod'])
            df_performance = pd.concat([df_performance, df_aggregated])
        return df_performance

    def get_performance_aggregated_per_job(self, type="benchmarking"):  # noqa: A002 - public keyword type=, callers and notebooks pass it by name (kept, #960)
        """
        Combines aggregated performance results per job from all experiment codes.

        Groups by the ``job`` column
        (``configuration-experiment_run-client-benchmark_run``), keeping parallel
        benchmark jobs within the same phase as separate rows.  Both ``phase``
        (code-prefixed phase identifier) and ``job`` (code-prefixed job identifier)
        are included in the output.

        The result index is the code-prefixed job identifier
        (``<code>-<configuration>-<experiment_run>-<client>-<benchmark_run>``).

        :param type: Component type passed to the aggregation call (currently unused).
        :type type: str
        :return: Combined DataFrame of aggregated performance metrics, one row per job.
        :rtype: pandas.DataFrame
        """
        df_performance = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df = self.get_performance_single(evaluation)
            df = evaluation.benchmarking_set_datatypes(df)
            df_aggregated = evaluation.benchmarking_aggregate_by_parallel_pods(
                df, columns=['job']
            )
            if df_aggregated.empty:
                continue
            df_aggregated.index = evaluation.code + '-' + df_aggregated.index.astype(str)
            df_aggregated['phase'] = evaluation.code + '-' + df_aggregated['phase'].astype(str)
            df_aggregated['job'] = evaluation.code + '-' + df_aggregated['job'].astype(str)
            df_aggregated['configuration'] = evaluation.code + '-' + df_aggregated['configuration'].astype(str)
            df_aggregated.drop('connection', axis=1, inplace=True)
            df_aggregated['code'] = df_aggregated['code'].astype(str)
            df_aggregated = df_aggregated.drop(columns=['pod'])
            df_performance = pd.concat([df_performance, df_aggregated])
        return df_performance

    def get_performance_aggregated_per_phase_multitenant(self, type="benchmarking"):  # noqa: A002 - public keyword type=, callers and notebooks pass it by name (kept, #960)
        """
        Combines aggregated multi-tenant performance results from all experiment codes into one DataFrame.

        Extends :meth:`get_performance_aggregated_per_phase` by annotating each row with
        tenant metadata (``type_tenants``, ``num_tenants``, ``vol_tenants``) read from the
        workload configuration before aggregation.  Groups by
        ``(code, experiment_run, client, benchmark_run, type_tenants, num_tenants, tenant_id)``,
        producing one row per tenant per job.

        ``tenant_id`` is added to the per-connection DataFrame by
        :meth:`~bexhoma.evaluators.base.benchmarking_set_datatypes` (default ``-1`` for
        experiments without explicit tenant assignment).

        :param type: Component type passed to the aggregation call (currently unused in this method).
        :type type: str
        :return: Combined DataFrame of aggregated multi-tenant performance metrics.
        :rtype: pandas.DataFrame
        """
        df_performance = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            workload = self.get_workload(code)
            df = self.get_performance_single(evaluation)
            df = evaluation.benchmarking_set_datatypes(df)
            df['type_tenants'] = workload['tenant_per']
            df['num_tenants'] = workload['num_tenants']
            df['vol_tenants'] = workload['multi_tenant_volume']
            df_aggregated = evaluation.benchmarking_aggregate_by_parallel_pods(
                df, columns=['code', 'experiment_run', 'client', 'benchmark_run', 'type_tenants', 'num_tenants',
                             'tenant_id']
            )
            df_aggregated['phase'] = df_aggregated['code'].astype(str) + "-" + df_aggregated['phase'].astype(str)
            df_aggregated['configuration'] = (df_aggregated['code'].astype(str) + "-"
                                              + df_aggregated['configuration'].astype(str))
            if df_aggregated.empty:
                continue
            df_aggregated['type_tenants'] = workload['tenant_per']
            df_aggregated['num_tenants'] = workload['num_tenants']
            df_aggregated['vol_tenants'] = workload['multi_tenant_volume']
            df_aggregated['code'] = df_aggregated['code'].astype(str)
            df_aggregated = df_aggregated.drop(columns=['pod', 'connection', 'phase'], errors='ignore')
            df_performance = pd.concat([df_performance, df_aggregated])
        return df_performance

    #: Metrics measured for something several configurations share rather than
    #: per container, so summing them across configurations would count the
    #: same value twice: the whole node (SUTs of different configurations can
    #: share one), the Ceph pool behind a storage class, the other volumes in
    #: that pool, and the Ceph object gateways. Across configurations they take ``max``, whatever their kind.
    SHARED_METRICS = (
        'io_wait_total',
        'ceph_pool_write', 'ceph_pool_write_ops', 'ceph_pool_read', 'ceph_pool_read_ops',
        'ceph_others_write_rate', 'ceph_others_write_ops_rate', 'ceph_others_read_ops_rate',
        'ceph_rgw_put', 'ceph_rgw_put_ops', 'ceph_rgw_put_latency',
        'ceph_rgw_get', 'ceph_rgw_get_ops', 'ceph_rgw_get_latency',
    )
    #: Former name of :attr:`SHARED_METRICS`.
    NODE_LEVEL_COUNTERS = SHARED_METRICS

    def _node_level_counter_titles(self) -> list:
        """
        Titles of the shared metrics (:attr:`SHARED_METRICS`), as this experiment's metrics define them.

        Looked up by metric key, so results recorded under an older title keep
        their ``max`` reduction.

        :return: Metric titles.
        :rtype: list[str]
        """
        if self.df_metrics is None or self.df_metrics.empty:
            return []
        return [self.df_metrics.loc[key, 'title'] for key in self.SHARED_METRICS
                if key in self.df_metrics.index]

    def get_monitoring_aggregated_per_phase_multitenant(self, type="benchmarking"):  # noqa: A002 - public keyword type=, callers and notebooks pass it by name (kept, #960)
        """
        Combines aggregated multi-tenant monitoring metrics from all experiment codes into one DataFrame.

        Calls :meth:`get_monitoring_aggregated_per_job` to collect the per-job monitoring data,
        enriches it with connection metadata via :meth:`add_metadata`, then groups by
        ``(code, experiment_run, client, type_tenants, num_tenants)`` in two steps:

        1. Within one configuration, the parallel jobs (schema- or database-per-tenant
           tenants) all measure the same pods over concurrent windows, so their rows are
           copies of one measurement: ratio and counter → ``max``, others → ``mean``.
        2. Across configurations (container-per-tenant: one SUT per tenant) the values
           belong to different SUTs: ratio → ``max``, others → ``sum``. Shared
           metrics (see :attr:`SHARED_METRICS`) stay ``max``, because several SUTs
           can share a node or a Ceph pool.

        :param type: Component type forwarded to :meth:`get_monitoring_aggregated_per_job`.
        :type type: str
        :return: DataFrame of grouped multi-tenant monitoring metrics indexed by the
                 underscore-joined group key.
        :rtype: pandas.DataFrame
        """
        df = self.get_monitoring_aggregated_per_job(type)
        df_metadata = self.add_metadata(df)
        kinds = {col: self.df_metrics.loc[self.df_metrics['title'] == col, 'metric'].item()
                 for col in df.columns}
        within_configuration = {
            col: 'max' if kind in ('ratio', 'counter') else 'mean' for col, kind in kinds.items()
        }
        across_configurations = {col: 'max' if kind == 'ratio' else 'sum' for col, kind in kinds.items()}
        # shared metrics of any kind (counters and the Ceph "other volumes" gauges)
        for title in self._node_level_counter_titles():
            if title in across_configurations:
                across_configurations[title] = 'max'
        cols = ['code', 'experiment_run', 'client', 'type_tenants', 'num_tenants']
        df_metadata = (
            df_metadata.groupby(cols + ['configuration']).agg(within_configuration)
            .groupby(cols).agg(across_configurations)
        )
        df_metadata[cols] = pd.DataFrame(df_metadata.index.tolist(), index=df_metadata.index)
        df_metadata.index = ['_'.join(map(str, i)) for i in df_metadata.index]
        return df_metadata


    def get_performance_per_connection(self):
        """
        Combines unaggregated performance results per connection from all experiment codes.

        For each code, retrieves the per-client performance data and prefixes the
        ``phase``, ``connection``, ``configuration``, and DataFrame index with the
        experiment code before concatenating.

        :return: Combined DataFrame of unaggregated performance metrics for all experiments.
        :rtype: pandas.DataFrame
        """
        df_performance = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df = self.get_performance_single(evaluation)
            df['phase'] = df['code'].astype(str) + "-" + df['phase'].astype(str)
            df['connection'] = df['code'].astype(str) + "-" + df['connection'].astype(str)
            df['configuration'] = df['code'].astype(str) + "-" + df['configuration'].astype(str)
            df.index = evaluation.code + '-' + df.index.astype(str)
            df_performance = pd.concat([df_performance, df])
        return df_performance

    def get_metrics(self, evaluation=None):
        """
        Returns metadata for the hardware metrics collected during the experiment.

        Reads ``connections.config`` for the given evaluation and extracts the
        monitoring metric definitions.  The returned DataFrame has one row per
        metric and the following columns:

        - ``title``: human-readable metric name,
        - ``active``: whether the metric was active (defaults to ``'True'``),
        - ``type``: metric category, e.g. ``'cluster'`` (default),
        - ``metric``: raw metric identifier.

        Sets ``self.with_monitoring = False`` and returns an empty DataFrame when
        no ``'metrics'`` key is found in the first connection's monitoring block.

        A metric counts as active when any connection has it active: a metric
        can be off for one configuration only (e.g. a Ceph volume metric for a
        ``ramdisk`` configuration in a storage-class sweep), and must still be
        reported for the others.

        :param evaluation: Evaluator instance. Defaults to the first code's evaluator.
        :type evaluation: object
        :return: DataFrame of metric metadata indexed by metric key.
        :rtype: pandas.DataFrame
        """
        if evaluation is None:
            evaluation = self.get_evaluator()
        connections = read_literal_file(self.path + "/" + evaluation.code + "/connections.config")
        connections_sorted = sorted(connections, key=lambda conn: conn['name'])
        metrics_dict: dict = dict()
        for conn in connections_sorted:
            if 'metrics' not in conn['monitoring']:
                self.with_monitoring = False
                return pd.DataFrame()
            for metric_key, metric in conn['monitoring']['metrics'].items():
                if metric_key in metrics_dict:
                    if metric_is_active(metric) and not metric_is_active(metrics_dict[metric_key]):
                        metrics_dict[metric_key]['active'] = metric.get('active', 'True')
                    continue
                metrics_dict[metric_key] = {
                    'title': metric['title'],
                    'active': metric.get('active', 'True'),
                    'type': metric.get('type', 'cluster'),
                    'metric': metric.get('metric', ''),
                }
        return pd.DataFrame(metrics_dict).T


    def get_connections(self, evaluation=None):
        """
        Returns connection metadata for all experiments in the collection.

        When called without arguments, iterates over ``self.codes`` and concatenates
        the result of :meth:`get_connections_of_experiment` for each code.  When an
        ``evaluation`` is provided, returns only the connections for that experiment.

        Key columns in the returned DataFrame:
        ``phase`` (code-prefixed job identifier: ``<code>-<configuration>-<experiment_run>-<client>-<benchmark_run>``),
        ``code``, ``connection``, ``configuration``, ``experiment_run``, ``benchmark_run``, ``client``,
        ``type_tenants``, ``num_tenants``, ``vol_tenants``.

        :param evaluation: Evaluator instance. If provided, only that experiment is queried.
        :type evaluation: object, optional
        :return: DataFrame of connection metadata.
        :rtype: pandas.DataFrame
        """
        if evaluation is None:
            df_connections = pd.DataFrame()
            for code in self.codes:
                evaluation = self.get_evaluator(code)
                df_connection = evaluation.get_connections_of_experiment()
                if not df_connection.empty:
                    code_str = str(evaluation.code)
                    df_connection['phase'] = code_str + '-' + df_connection['phase'].astype(str)
                    df_connection['job'] = code_str + '-' + df_connection['job'].astype(str)
                df_connections = pd.concat([df_connections, df_connection])
            return df_connections
        else:
            df = evaluation.get_connections_of_experiment()
            if not df.empty:
                code_str = str(evaluation.code)
                df['phase'] = code_str + '-' + df['phase'].astype(str)
                df['job'] = code_str + '-' + df['job'].astype(str)
            return df

    def get_phase_factors(self):
        """
        Returns one row per phase of all experiments with the setup that differs
        between them (:func:`get_phase_factors` over :meth:`get_connections`).

        The index is the code-prefixed phase identifier
        (``<code>-<configuration>-<experiment_run>-<client>``), so it joins with
        :meth:`get_performance_aggregated_per_phase`.

        :return: DataFrame of phase factors, or an empty one without connections.
        :rtype: pandas.DataFrame
        """
        return get_phase_factors(self.get_connections())

    def show_summary_monitoring_table(self, evaluation, type='benchmarking'):  # noqa: A002 - public keyword type=, callers and notebooks pass it by name (kept, #960)
        """
        Collects all active monitoring metrics for a given component without aggregation.

        Iterates over ``self.df_metrics``, skipping inactive metrics, and fetches the
        time-series data for each metric via the evaluator.  Counter metrics are reduced
        by :func:`bexhoma.monitoring_math.counter_total`; ratio metrics by ``max``; all
        others by ``mean``.
        Results are combined column-wise into a summary DataFrame.

        :param evaluation: Evaluator instance providing the monitoring data.
        :type evaluation: object
        :param type: Component name to retrieve metrics for (e.g. ``'benchmarking'``, ``'database'``).
        :type type: str
        :return: Summary DataFrame of monitoring metrics rounded to two decimal places,
                 or an empty DataFrame when monitoring is disabled.
        :rtype: pandas.DataFrame
        """
        if not self.with_monitoring:
            return pd.DataFrame()
        results = []
        path = getattr(evaluation, 'path', None)
        connections = read_connections(path) if path else []
        for metric_key, row in self.df_metrics.iterrows():
            # a DataFrame cell holds numpy.bool_, for which `is False` never holds
            if row["active"] is False or row["active"] == False:  # noqa: E712 - the cell may be a numpy.bool_, which is not False
                continue
            reduction = {'counter': 'diff', 'ratio': 'max'}.get(row["metric"], 'mean')
            col_name = row["title"]
            df = evaluation.get_monitoring_metric(metric=metric_key, component=type)
            df.index = evaluation.code + '-' + df.index.astype(str)
            if reduction == 'diff':
                processed = counter_total(df, type, scoped_job_connections(connections, type, metric_key))
            elif reduction == 'max':
                processed = df.max().sort_index()
            else:
                processed = df.mean().sort_index()
            df_col = pd.DataFrame(processed)
            df_col.columns = [col_name]
            results.append(df_col)
        if not results:
            return pd.DataFrame()
        return pd.concat(results, axis=1).round(2)

    def get_monitoring_timeseries_single(self, code, metric, component="benchmarking"):
        """
        Returns a single monitoring metric as a wide-format time-series DataFrame.

        Rows are timestamps; columns are monitored component instances (e.g. pods).

        :param code: Experiment identifier.
        :type code: str
        :param metric: Monitoring metric name, a key of the metrics in ``cluster.config`` (e.g. ``'total_cpu_memory'``).
        :type metric: str
        :param component: Component name to filter metrics (default ``'benchmarking'``).
        :type component: str
        :return: Wide-format time-series DataFrame, or empty if monitoring is disabled.
        :rtype: pandas.DataFrame
        """
        if not self.with_monitoring:
            return pd.DataFrame()
        evaluation = self.get_evaluator(code)
        self._check_component(component)
        df = evaluation.get_monitoring_metric(metric=metric, component=component).T
        df.index = code + '-' + df.index.astype(str)
        return df.T

    def get_monitoring_aggregated_per_job(self, type="benchmarking"):  # noqa: A002 - public keyword type=, callers and notebooks pass it by name (kept, #960)
        """
        Combines aggregated monitoring metrics from all experiment codes into one DataFrame.

        For each code, calls :meth:`show_summary_monitoring_table` and concatenates the
        results.  The ``connection`` column is dropped because it is no longer meaningful
        across experiments.

        The result index is the code-prefixed job identifier
        (``<code>-<configuration>-<experiment_run>-<client>-<benchmark_run>``), producing
        one row per benchmark job.

        :param type: Component type to filter monitoring metrics (default ``'benchmarking'``).
        :type type: str
        :return: Combined DataFrame of aggregated monitoring metrics, one row per job,
                 or an empty DataFrame when monitoring is disabled.
        :rtype: pandas.DataFrame
        """
        if not self.with_monitoring:
            return pd.DataFrame()
        self._check_component(type)
        df_monitoring_all = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df_monitoring = self.show_summary_monitoring_table(evaluation, type)
            df_monitoring.index = code + '-' + df_monitoring.index.astype(str)
            if len(df_monitoring) > 0:
                df_monitoring_all = pd.concat([df_monitoring_all, df_monitoring.copy()])
        df_monitoring_all.drop('connection', axis=1, inplace=True, errors='ignore')
        return df_monitoring_all

    def get_monitoring_aggregated_per_phase(self, type="benchmarking"):  # noqa: A002 - public keyword type=, callers and notebooks pass it by name (kept, #960)
        """
        Combines aggregated monitoring metrics per phase from all experiment codes.

        Builds on :meth:`get_monitoring_aggregated_per_job` and further aggregates
        by phase (``configuration-experiment_run-client``), collapsing parallel benchmark
        jobs within the same phase into a single row.

        Aggregation per metric type: ratio → ``max``, counter → ``max``, others → ``mean``.
        All jobs of a phase belong to one configuration, and every monitoring query
        covers all pods of that configuration, so parallel jobs (e.g. schema- or
        database-per-tenant tenants) report copies of one measurement over concurrent
        windows; summing their counters would count the same pods once per job.

        The result index is the code-prefixed phase identifier
        (``<code>-<configuration>-<experiment_run>-<client>``).

        :param type: Component type to filter monitoring metrics (default ``'benchmarking'``).
        :type type: str
        :return: Combined DataFrame of aggregated monitoring metrics, one row per phase,
                 or an empty DataFrame when monitoring is disabled.
        :rtype: pandas.DataFrame
        """
        if not self.with_monitoring:
            return pd.DataFrame()
        df = self.get_monitoring_aggregated_per_job(type)
        if df.empty:
            return df
        df_with_meta = self.add_metadata(df)
        if df_with_meta is None or df_with_meta.empty:
            return df
        metric_cols = [c for c in df.columns if c in df_with_meta.columns]
        agg_dict = {}
        for col in metric_cols:
            matches = self.df_metrics[self.df_metrics['title'] == col]
            if matches.empty:
                continue
            metric_type = matches['metric'].iloc[0]
            agg_dict[col] = 'max' if metric_type in ('ratio', 'counter') else 'mean'
        group_cols = ['code', 'configuration', 'experiment_run', 'client']
        if not all(c in df_with_meta.columns for c in group_cols):
            return df
        df_phase = df_with_meta.groupby(group_cols).agg(agg_dict)
        df_phase.index = [
            '{}-{}-{}-{}'.format(*t) for t in df_phase.index
        ]
        df_phase['phase'] = df_phase.index
        return df_phase

    def get_monitoring_timeseries_per_phase(self, code, metric, component="benchmarking"):
        """
        Returns a single monitoring metric as a transposed time-series DataFrame.

        Compared to :meth:`get_monitoring_timeseries_single`, the result is transposed so
        that rows are monitored component instances and columns are timestamps.

        :param code: Experiment identifier.
        :type code: str
        :param metric: Monitoring metric name, a key of the metrics in ``cluster.config`` (e.g. ``'total_cpu_memory'``).
        :type metric: str
        :param component: Component name to filter metrics (default ``'benchmarking'``).
        :type component: str
        :return: Transposed time-series DataFrame, or empty if monitoring is disabled.
        :rtype: pandas.DataFrame
        """
        if not self.with_monitoring:
            return pd.DataFrame()
        evaluation = self.get_evaluator(code)
        self._check_component(component)
        df = evaluation.get_monitoring_metric(metric=metric, component=component)
        if df.empty:
            return pd.DataFrame()
        df = df.T
        df.index = code + '-' + df.index.astype(str)
        return df

    def add_metadata(self, df):
        """
        Joins connection metadata from :meth:`get_connections` onto a monitoring DataFrame.

        Attempts to merge ``df`` with the connection metadata using one of several
        strategies, tried in order:

        1. **Index × job column** — when ``df``'s index intersects
           ``df_connections['job']`` (job-level monitoring DataFrames indexed by the
           code-prefixed 4-part job identifier).
        2. **Index × phase column** — when ``df``'s index intersects
           ``df_connections['phase']`` (phase-level timeseries DataFrames indexed by the
           code-prefixed 3-part phase identifier).
        3. **Shared index** — when both DataFrames share common index values.
        4. **Phase column join** — when both DataFrames have a ``phase`` column
           (phase-aggregated DataFrames that carry ``phase`` as a regular column).
        5. **Multi-tenant key join** — when both DataFrames have
           ``(code, experiment_run, client, type_tenants, num_tenants)`` columns.

        If none of the strategies match, a warning is printed and an empty DataFrame is returned.

        :param df: Monitoring DataFrame to enrich with connection metadata.
        :type df: pandas.DataFrame
        :return: Enriched DataFrame with connection metadata columns added, or empty on failure.
        :rtype: pandas.DataFrame
        """
        if df is None or df.empty:
            return pd.DataFrame()
        df_connections = self.get_connections()
        intersection_job = df.index.intersection(df_connections['job'])
        intersection_phase = df.index.intersection(df_connections['phase'])
        if not intersection_job.empty:
            console.info("add_metadata: combine on index and column 'job'")
            if 'job' in df.columns:
                df.drop('job', axis=1, inplace=True)
            cols_to_use = [c for c in df_connections.columns if c not in df.columns or c == 'job']
            result = df.merge(
                df_connections[cols_to_use].drop_duplicates('job'),
                left_index=True,
                right_on='job',
                how='inner'
            ).set_index('job').copy()
            result['job'] = result.index
            result.drop('connection', axis=1, inplace=True, errors='ignore')
            return result

        if not intersection_phase.empty:
            console.info("add_metadata: combine on index and column 'phase'")
            if 'phase' in df.columns:
                df.drop('phase', axis=1, inplace=True)
            cols_to_use = [c for c in df_connections.columns if c not in df.columns or c == 'phase']
            result = df.merge(
                df_connections[cols_to_use].drop_duplicates('phase'),
                left_index=True,
                right_on='phase',
                how='inner'
            ).set_index('phase').copy()
            result['phase'] = result.index
            result.drop('connection', axis=1, inplace=True, errors='ignore')
            return result

        cols_phase = ['phase']
        cols_multi_tenant = ['code', 'experiment_run', 'client', 'type_tenants', 'num_tenants']
        cols_loading = ['code', 'configuration', 'experiment_run']
        check_phase = all(set(cols_phase).issubset(d.columns) for d in [df, df_connections])
        check_multi_tenant = all(set(cols_multi_tenant).issubset(d.columns) for d in [df, df_connections])
        check_loading = all(set(cols_loading).issubset(d.columns) for d in [df, df_connections])

        intersection = df.index.intersection(df_connections.index)
        if not intersection.empty:
            console.info("add_metadata: combine on index")
            cols_to_use = [c for c in df_connections.columns if c not in df.columns]
            return df.join(df_connections[cols_to_use], how='inner')

        elif check_phase:
            console.info("add_metadata: combine on columns " + " ".join(cols_phase))
            indexname = df.index.name
            df_connections = df_connections.drop_duplicates(subset=cols_phase, keep='first')
            df_connections.drop('connection', axis=1, inplace=True, errors='ignore')
            df = df.set_index(cols_phase, drop=False)
            df_connections = df_connections.set_index(cols_phase, drop=False)
            result = df.combine_first(df_connections)
            result.index.name = indexname
            return result

        elif check_multi_tenant:
            console.info("add_metadata: combine on columns " + " ".join(cols_multi_tenant))
            indexname = df.index.name
            df_connections = df_connections.drop_duplicates(subset=cols_multi_tenant, keep='first')
            df_connections.drop('connection', axis=1, inplace=True, errors='ignore')
            df = df.set_index(cols_multi_tenant, drop=False)
            df_connections = df_connections.set_index(cols_multi_tenant, drop=False)
            # normalise index tuples to strings for consistent matching
            df.index = pd.MultiIndex.from_tuples(
                [tuple(map(str, t)) for t in df.index],
                names=df.index.names
            )
            df_connections.index = pd.MultiIndex.from_tuples(
                [tuple(map(str, t)) for t in df_connections.index],
                names=df_connections.index.names
            )
            result = df.combine_first(df_connections)
            result.index = ['-'.join(map(str, i)) for i in result.index]
            return result

        elif check_loading:
            console.info("add_metadata: combine on columns " + " ".join(cols_loading))
            indexname = df.index.name
            df_connections = df_connections.drop_duplicates(subset=cols_loading, keep='first')
            df_connections.drop('connection', axis=1, inplace=True, errors='ignore')
            df = df.set_index(cols_loading, drop=False)
            df_connections = df_connections.set_index(cols_loading, drop=False)
            # normalise index tuples to strings for consistent matching
            df.index = pd.MultiIndex.from_tuples(
                [tuple(map(str, t)) for t in df.index],
                names=df.index.names
            )
            df_connections.index = pd.MultiIndex.from_tuples(
                [tuple(map(str, t)) for t in df_connections.index],
                names=df_connections.index.names
            )
            result = df.combine_first(df_connections)
            result.index = ['-'.join(map(str, i)) for i in result.index]
            # no pod_count means there has not been a logged loading phase
            if 'pod_count' in result.columns:
                result = result.dropna(subset=['pod_count'])
            return result

        else:
            console.error("add_metadata: combine failed!")
            return pd.DataFrame()

    def get_monitoring_timeseries_all(self, metric, component="benchmarking"):
        """
        Collects long-format time-series data for a given metric across all experiment codes.

        For each code, fetches the wide-format time series, melts it to long format,
        merges connection metadata, and concatenates the results.  The final DataFrame
        is grouped by ``(timestamp, code, phase, experiment_run, client, type_tenants,
        vol_tenants, num_tenants, metric, component)`` and summed.

        :param metric: Monitoring metric name, a key of the metrics in ``cluster.config`` (e.g. ``'total_cpu_memory'``).
        :type metric: str
        :param component: Component to read the metric for (e.g. ``'benchmarking'``,
            ``'loading'``); also stored as a label column (default ``'benchmarking'``).
        :type component: str
        :return: Grouped long-format time-series DataFrame, or empty if monitoring is disabled.
        :rtype: pandas.DataFrame
        """
        self._check_component(component)
        if not self.with_monitoring:
            return pd.DataFrame()
        df_timeseries = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df_connections = self.get_connections(evaluation)
            df_monitoring = self.get_monitoring_timeseries_single(code, metric=metric, component=component)
            df_monitoring.index.name = "timestamp"
            df_long = df_monitoring.reset_index().melt(
                id_vars="timestamp",
                var_name="series",
                value_name="value"
            )
            df_long['metric'] = metric
            df_long['component'] = component
            df_long = pd.merge(df_long, df_connections, left_on='series', right_on='job', how='left')
            df_timeseries = pd.concat([df_timeseries, df_long])
        df_sum = (
            df_timeseries
            .groupby(
                ["timestamp", "code", "phase", "job", "experiment_run", "client", "benchmark_run",
                 "type_tenants", 'vol_tenants', "num_tenants", "metric", "component"],
                as_index=False
            )["value"]
            .sum()
        )
        return df_sum

    def get_monitoring_timeseries_all_multitenant(self, metric, component="benchmarking"):
        """
        Collects long-format multi-tenant time-series data for a given metric across all experiment codes.

        Behaves like :meth:`get_monitoring_timeseries_all` but additionally annotates each
        row with tenant metadata (``type_tenants``, ``num_tenants``, ``vol_tenants``) from
        the workload configuration.  For non-container tenancy, the ``tenant_id`` column is
        set to ``"0"`` to indicate a single shared DBMS.

        The final DataFrame is grouped by ``(timestamp, code, experiment_run, client,
        type_tenants, vol_tenants, num_tenants, metric, component)`` and summed.

        :param metric: Monitoring metric name, a key of the metrics in ``cluster.config`` (e.g. ``'total_cpu_memory'``).
        :type metric: str
        :param component: Component name used as a label column (default ``'benchmarking'``).
        :type component: str
        :return: Grouped long-format time-series DataFrame, or empty if monitoring is disabled.
        :rtype: pandas.DataFrame
        """
        self._check_component(component)
        if not self.with_monitoring:
            return pd.DataFrame()
        df_timeseries = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            workload = self.get_workload(code)
            df_connections = self.get_connections(evaluation)
            df_monitoring = self.get_monitoring_timeseries_single(code, metric=metric, component=component)
            df_monitoring.index.name = "timestamp"
            df_long = df_monitoring.reset_index().melt(
                id_vars="timestamp",
                var_name="series",
                value_name="value"
            )
            df_long['metric'] = metric
            df_long['component'] = component
            df_long = pd.merge(df_long, df_connections, left_on='series', right_on='job', how='left')
            if workload['tenant_per'] == 'container':
                # one time series per container tenant
                pass
            else:
                # one shared DBMS — collapse tenant dimension
                df_long['tenant_id'] = "0"
            df_long['type_tenants'] = workload['tenant_per']
            df_long['num_tenants'] = workload['num_tenants']
            df_long['vol_tenants'] = workload['multi_tenant_volume']
            df_timeseries = pd.concat([df_timeseries, df_long])
        df_sum = (
            df_timeseries
            .groupby(
                ["timestamp", "code", "experiment_run", "client",
                 "type_tenants", 'vol_tenants', "num_tenants", "metric", "component"],
                as_index=False
            )
            .agg(value=("value", "sum"), configuration=("configuration", "max"))
        )
        return df_sum

    def get_evaluator(self, code=''):
        """
        Returns a benchmarking evaluator for the given experiment code.

        Subclasses override this method to return the appropriate evaluator type.
        The base implementation returns the generic :class:`evaluators.LogEvaluator`; the collector of a
        benchmark returns that benchmark's evaluator.

        :param code: Experiment identifier. Defaults to the first code in ``self.codes``.
        :type code: str
        :return: Evaluator instance for the specified experiment.
        :rtype: evaluators.LogEvaluator
        """
        if code == '':
            code = self.codes[0]
        return evaluators.LogEvaluator(code=code, path=self.path)

    def get_loading_per_pod(self):
        """
        Combines loading metrics per pod from all experiment codes into one DataFrame.

        Concatenates the per-pod loading DataFrames returned by each evaluator.
        The ``connection``, ``phase``, and ``client`` columns are dropped from the result
        because they are not meaningful across experiments.

        :return: Combined DataFrame of per-pod loading metrics for all experiments.
        :rtype: pandas.DataFrame
        """
        df_all = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df = evaluation.get_loading_per_pod()
            df.index = evaluation.code + '-' + df.index.astype(str)
            if len(df) > 0:
                df_all = pd.concat([df_all, df.copy()])
        df_all.drop('connection', axis=1, inplace=True, errors='ignore')
        df_all.drop('phase', axis=1, inplace=True, errors='ignore')
        df_all.drop('client', axis=1, inplace=True, errors='ignore')
        return df_all

    def get_loading_per_connection(self):
        """
        Combines loading metrics per connection from all experiment codes into one DataFrame.

        Concatenates the per-connection loading DataFrames returned by each evaluator.

        :return: Combined DataFrame of per-connection loading metrics for all experiments.
        :rtype: pandas.DataFrame
        """
        df_all = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df = evaluation.get_loading_per_connection()
            df.index = evaluation.code + '-' + df.index.astype(str)
            if len(df) > 0:
                df_all = pd.concat([df_all, df.copy()])
        return df_all

    def get_loading_per_run(self):
        """
        Combines loading metrics per run from all experiment codes into one DataFrame.

        Concatenates the per-run loading DataFrames returned by each evaluator.

        :return: Combined DataFrame of per-run loading metrics for all experiments.
        :rtype: pandas.DataFrame
        """
        df_all = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df = evaluation.get_loading_per_run()
            df.index = evaluation.code + '-' + df.index.astype(str)
            if len(df) > 0:
                df_all = pd.concat([df_all, df.copy()])
        return df_all

    def get_loading_per_run_multitenant(self):
        """
        Combines multi-tenant loading metrics per run from all experiment codes into one DataFrame.

        Concatenates the per-run multi-tenant loading DataFrames returned by each evaluator.

        :return: Combined DataFrame of per-run multi-tenant loading metrics for all experiments.
        :rtype: pandas.DataFrame
        """
        df_all = pd.DataFrame()
        for code in self.codes:
            evaluation = self.get_evaluator(code)
            df = evaluation.get_loading_per_run_multitenant()
            df.index = evaluation.code + '-' + df.index.astype(str)
            if len(df) > 0:
                df_all = pd.concat([df_all, df.copy()])
        return df_all

    def TEST_get_loading_per_run(self):
        """
        Experimental: computes per-run loading throughput in SF/h from per-connection data.

        Groups the per-connection loading result by ``(code, configuration, experiment_run)``,
        takes the column-wise maximum, then derives ``Throughput [SF/h]`` as
        ``SF * 3600 / time_load``.  The ``connection``, ``phase``, and ``client`` columns
        are dropped from the result.

        :return: DataFrame indexed by ``code-configuration-experiment_run`` with a
                 ``Throughput [SF/h]`` column added.
        :rtype: pandas.DataFrame
        """
        df_all = self.get_loading_per_connection()
        df = df_all.groupby(['code', 'configuration', 'experiment_run']).max().reset_index()
        df.index = (
            df['code'].astype(str) + "-"
            + df['configuration'].astype(str) + "-"
            + df['experiment_run'].astype(str)
        )
        df['Throughput [SF/h]'] = (df['SF'] * 3600.0) / df['time_load'].sort_index()
        df.drop('connection', axis=1, inplace=True, errors='ignore')
        df.drop('phase', axis=1, inplace=True, errors='ignore')
        df.drop('client', axis=1, inplace=True, errors='ignore')
        return df
