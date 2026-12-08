"""
Unit tests for :mod:`bexhoma.environment`.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import copy
import os
import unittest
from unittest import mock

from bexhoma import environment

#: The repository's manifest folder, where bexhoma's own cAdvisor daemonset lives.
_K8S_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'k8s') + os.sep


class BuildEnvironmentVersionFieldTest(unittest.TestCase):
    """build_environment()'s output must record environment_contract_version --
    the file's own source of truth, since environment.yml is fully generated
    (no separate contract doc to drift out of sync with)."""

    def test_environment_contract_version_is_present(self) -> None:
        fake_cluster = mock.Mock(context='stub-context', namespace='bexhoma')
        with mock.patch.object(environment, 'collect_nodes', return_value=([], [])), \
             mock.patch.object(environment, 'collect_node_usage', return_value=None), \
             mock.patch.object(environment, 'collect_storage_classes', return_value=[]), \
             mock.patch.object(environment, 'collect_resource_limits', return_value={}), \
             mock.patch.object(environment, 'collect_monitoring_metrics',
                               return_value={'availability_checked': False, 'hardware': {}}):
            result = environment.build_environment(fake_cluster)
        self.assertEqual(result['environment_contract_version'], environment.ENVIRONMENT_CONTRACT_VERSION)
        self.assertEqual(result['occupancy_source'], environment.OCCUPANCY_UNAVAILABLE)


class ApplyHardwareBaselineTest(unittest.TestCase):
    """apply_hardware_baseline() merges per-node and per-storage-class results
    and records whether the sweep collected everything it scheduled."""

    def _apply(self, result) -> dict:
        from bexhoma.benchmarks.hardware import baseline as hardware_baseline
        environment_dict = {
            'nodes': [{'name': 'n1'}, {'name': 'n2'}],
            'storage_classes': [{'name': 'cephcsi'}, {'name': 'local-hdd'}],
        }
        with mock.patch.object(hardware_baseline, 'run_hardware_baseline', return_value=result):
            environment.apply_hardware_baseline(mock.Mock(), environment_dict, timeout_minutes=30)
        return environment_dict

    def test_storage_class_result_lands_on_the_storage_class_entry(self) -> None:
        from bexhoma.benchmarks.hardware import baseline as hardware_baseline
        result = hardware_baseline.HardwareBaselineResult(
            code='c',
            per_node={'n1': {'cpu_mem': {}, 'fio': {}}, 'n2': {'cpu_mem': {}, 'fio': {}}},
            storage_classes={'cephcsi': {'measured_from': 'n1', 'fio': {'hardware_fio_read_iops': 7.8}}},
        )
        merged = self._apply(result)
        cephcsi, local_hdd = merged['storage_classes']
        self.assertEqual(cephcsi['hardware_baseline']['measured_from'], 'n1')
        self.assertEqual(cephcsi['hardware_baseline']['fio']['hardware_fio_read_iops'], 7.8)
        self.assertNotIn('hardware_baseline', local_hdd)
        self.assertEqual(set(merged['nodes'][0]['hardware_baseline']), {'cpu_mem', 'fio'})
        self.assertEqual(merged['hardware_baseline_status'],
                         {'complete': True, 'timeout_minutes': 30, 'missing': []})

    def test_incomplete_sweep_is_marked(self) -> None:
        from bexhoma.benchmarks.hardware import baseline as hardware_baseline
        result = hardware_baseline.HardwareBaselineResult(
            code='c', per_node={'n1': {'cpu_mem': {}}}, failed_nodes=['n2'],
            missing=['nodes.n1.fio', 'nodes.n2.cpu_mem', 'nodes.n2.fio'],
        )
        merged = self._apply(result)
        status = merged['hardware_baseline_status']
        self.assertFalse(status['complete'])
        self.assertEqual(status['missing'], ['nodes.n1.fio', 'nodes.n2.cpu_mem', 'nodes.n2.fio'])
        self.assertEqual(merged['hardware_baseline_failed_nodes'], ['n2'])


def _node(name: str = 'node-1') -> environment.NodeInfo:
    return environment.NodeInfo(
        name=name,
        allocatable={'cpu': '16', 'memory': '64Gi', 'nvidia.com/gpu': '2'},
    )


def _series(node: str, resource: str, value: str) -> dict:
    return {'metric': {'node': node, 'resource': resource}, 'value': [1760000000, value]}


class PrometheusOccupancyTest(unittest.TestCase):
    """Node occupancy read from kube-state-metrics through Prometheus."""

    def setUp(self) -> None:
        self.cluster = mock.Mock(namespace='bexhoma')
        self.cluster.config = {'credentials': {'k8s': {'monitor': {
            'service_monitoring': 'http://bexhoma-service-{service}-default.{namespace}.svc.cluster.local:9090/api/v1/',
        }}}}
        self.cluster.components.get_dashboard_pod_name.return_value = 'bexhoma-dashboard-0'

    def _answers(self, requests: list, limits: list):
        def query(cluster, pod, url, promql):
            if promql.startswith('count('):
                return [{'metric': {}, 'value': [0, '42']}]
            return requests if 'resource_requests' in promql else limits
        return query

    def test_url_is_formatted_like_the_health_probe(self) -> None:
        self.assertEqual(
            environment._prometheus_url(self.cluster),
            'http://bexhoma-service-monitoring-default.bexhoma.svc.cluster.local:9090/api/v1/',
        )

    def test_requests_and_limits_map_onto_allocatable_keys(self) -> None:
        nodes = [_node()]
        requests = [
            _series('node-1', 'cpu', '4.5'),
            _series('node-1', 'memory', str(16 * 1024 ** 3)),
            _series('node-1', 'nvidia_com_gpu', '1'),
        ]
        limits = [_series('node-1', 'cpu', '32'), _series('node-1', 'memory', str(32 * 1024 ** 3))]
        with mock.patch.object(environment, '_query_prometheus', side_effect=self._answers(requests, limits)):
            self.assertTrue(environment.collect_node_usage_prometheus(self.cluster, nodes))
        node = nodes[0]
        self.assertEqual(node.requested, {'cpu': '4500m', 'memory': str(16 * 1024 ** 3), 'nvidia.com/gpu': '1'})
        self.assertEqual(node.free, {'cpu': '11500m', 'memory': str(48 * 1024 ** 3), 'nvidia.com/gpu': '1'})
        self.assertEqual(node.limits_pct, {'cpu': 200, 'memory': 50, 'nvidia.com/gpu': 0})

    def test_series_for_unknown_nodes_and_nan_are_ignored(self) -> None:
        nodes = [_node()]
        requests = [
            _series('tainted-node', 'cpu', '8'),
            _series('', 'cpu', '1'),
            _series('node-1', 'cpu', 'NaN'),
            _series('node-1', 'unknown_resource', '3'),
        ]
        with mock.patch.object(environment, '_query_prometheus', side_effect=self._answers(requests, [])):
            self.assertTrue(environment.collect_node_usage_prometheus(self.cluster, nodes))
        self.assertEqual(nodes[0].free['cpu'], '16000m')

    def test_missing_kube_state_metrics_falls_back(self) -> None:
        nodes = [_node()]
        with mock.patch.object(environment, '_query_prometheus', return_value=[]):
            self.assertFalse(environment.collect_node_usage_prometheus(self.cluster, nodes))
        self.assertEqual(nodes[0].free, {})

    def test_failed_query_falls_back(self) -> None:
        with mock.patch.object(environment, '_query_prometheus',
                               side_effect=environment.EnvironmentError('boom')):
            self.assertFalse(environment.collect_node_usage_prometheus(self.cluster, [_node()]))

    def test_no_dashboard_pod_falls_back_without_querying(self) -> None:
        self.cluster.components.get_dashboard_pod_name.return_value = ''
        with mock.patch.object(environment, '_query_prometheus') as query:
            self.assertFalse(environment.collect_node_usage_prometheus(self.cluster, [_node()]))
        query.assert_not_called()

    def test_no_prometheus_configured_falls_back(self) -> None:
        self.cluster.config = {'credentials': {'k8s': {}}}
        self.assertFalse(environment.collect_node_usage_prometheus(self.cluster, [_node()]))

    def test_collect_node_usage_prefers_prometheus(self) -> None:
        with mock.patch.object(environment, 'collect_node_usage_prometheus', return_value=True):
            self.assertEqual(environment.collect_node_usage(self.cluster, [_node()]),
                             environment.OCCUPANCY_PROMETHEUS)
        self.cluster.v1core.list_pod_for_all_namespaces.assert_not_called()

    def test_pod_listing_fallback_also_reports_requested_and_limits(self) -> None:
        container = mock.Mock()
        container.resources.requests = {'cpu': '2', 'memory': '4Gi'}
        container.resources.limits = {'cpu': '8'}
        pod = mock.Mock()
        pod.status.phase = 'Running'
        pod.spec.node_name = 'node-1'
        pod.spec.containers = [container]
        page = mock.Mock(items=[pod])
        page.metadata._continue = None
        self.cluster.v1core.list_pod_for_all_namespaces.return_value = page
        nodes = [_node()]
        with mock.patch.object(environment, 'collect_node_usage_prometheus', return_value=False):
            source = environment.collect_node_usage(self.cluster, nodes)
        self.assertEqual(source, environment.OCCUPANCY_KUBERNETES_API)
        self.assertEqual(nodes[0].requested['cpu'], '2000m')
        self.assertEqual(nodes[0].free['cpu'], '14000m')
        self.assertEqual(nodes[0].limits_pct['cpu'], 50)


class MonitoringMetricsTest(unittest.TestCase):
    """The monitoring section mirrors cluster.config's cluster-wide hardware metrics."""

    def setUp(self) -> None:
        self.cluster = mock.Mock(namespace='bexhoma', yamlfolder=_K8S_FOLDER)
        self.cluster.components.get_dashboard_pod_name.return_value = 'bexhoma-dashboard-0'
        self.cluster.config = {'credentials': {'k8s': {'monitor': {
            'service_monitoring': 'http://prometheus.monitor.svc.cluster.local:9090/api/v1/',
            'metrics': {
                'total_cpu_util_s': {
                    'type': 'cluster', 'active': True, 'metric': 'counter',
                    'query': 'sum(container_cpu_usage_seconds_total{{pod=~"(.*){configuration}(.*)"}})',
                    'title': 'CPU Utilization Time [s]',
                },
                'total_gpu_util': {
                    'type': 'cluster', 'active': False, 'metric': 'gauge',
                    'query': 'sum(DCGM_FI_DEV_GPU_UTIL{{UUID=~"{gpuid}"}})',
                    'title': 'GPU Utilization [%]',
                },
                'io_wait_pct': {
                    'type': 'cluster', 'active': True, 'metric': 'ratio',
                    'query': ('100 * sum by (instance) (rate(node_cpu_seconds_total{{mode="iowait"}}[5m]))'
                              ' / sum by (instance) (rate(node_cpu_seconds_total{{mode!="idle"}}[5m]))'),
                    'title': 'I/O Wait [%]',
                },
            },
        }}}}

    def test_series_names_skip_functions_and_repeat_once(self) -> None:
        query = self.cluster.config['credentials']['k8s']['monitor']['metrics']['io_wait_pct']['query']
        self.assertEqual(environment._metric_series_names(query), ['node_cpu_seconds_total'])

    def test_entries_carry_title_kind_active_required_and_availability(self) -> None:
        present = [{'metric': {'__name__': 'container_cpu_usage_seconds_total'}, 'value': [0, '9']},
                   {'metric': {'__name__': 'node_cpu_seconds_total'}, 'value': [0, '9']}]
        with mock.patch.object(environment, '_query_prometheus', return_value=present) as query:
            section = environment.collect_monitoring_metrics(self.cluster)
        query.assert_called_once()
        self.assertTrue(section['availability_checked'])
        self.assertEqual(section['hardware']['total_cpu_util_s'], {
            'title': 'CPU Utilization Time [s]', 'kind': 'counter',
            'active': True, 'required': True, 'available': True,
        })
        self.assertEqual(section['hardware']['total_gpu_util'], {
            'title': 'GPU Utilization [%]', 'kind': 'gauge',
            'active': False, 'required': False, 'available': False,
        })
        self.assertTrue(section['hardware']['io_wait_pct']['available'])

    def test_unchecked_availability_is_omitted_not_false(self) -> None:
        self.cluster.components.get_dashboard_pod_name.return_value = ''
        section = environment.collect_monitoring_metrics(self.cluster)
        self.assertFalse(section['availability_checked'])
        self.assertNotIn('available', section['hardware']['total_gpu_util'])

    def test_failed_availability_query_is_unchecked(self) -> None:
        with mock.patch.object(environment, '_query_prometheus',
                               side_effect=environment.EnvironmentError('boom')):
            section = environment.collect_monitoring_metrics(self.cluster)
        self.assertFalse(section['availability_checked'])

    def test_fingerprint_changes_with_cluster_config(self) -> None:
        self.cluster.components.get_dashboard_pod_name.return_value = ''
        before = environment.collect_monitoring_metrics(self.cluster)['source_sha256']
        metrics = self.cluster.config['credentials']['k8s']['monitor']['metrics']
        metrics['total_gpu_util']['active'] = True
        self.assertNotEqual(environment.collect_monitoring_metrics(self.cluster)['source_sha256'], before)

    def test_no_metrics_configured_gives_an_empty_section(self) -> None:
        self.cluster.config = {'credentials': {'k8s': {}}}
        section = environment.collect_monitoring_metrics(self.cluster)
        self.assertEqual(section['hardware'], {})
        self.assertFalse(section['availability_checked'])


class OwnCollectorTest(unittest.TestCase):
    """With bexhoma's own cAdvisor, metrics it cannot serve are available: false (#966)."""

    def setUp(self) -> None:
        self.cluster = mock.Mock(namespace='bexhoma', yamlfolder=_K8S_FOLDER)
        self.cluster.components.get_dashboard_pod_name.return_value = 'bexhoma-dashboard-0'
        self.cluster.config = {'credentials': {'k8s': {'monitor': {
            'service_monitoring': 'http://prometheus.monitor.svc.cluster.local:9090/api/v1/',
            'metrics': {
                'total_cpu_util_s': {'query': 'sum(container_cpu_usage_seconds_total{{pod=~"{pods}"}})'},
                'total_fs_read': {'query': 'sum(container_fs_reads_bytes_total{{pod=~"{pods}"}})'},
                'total_network_rx': {'query': 'sum(container_network_receive_bytes_total{{pod=~"{pods}"}})'},
                'io_wait_pct': {'query': 'sum(rate(node_cpu_seconds_total{{mode="iowait"}}[5m]))'},
            },
        }}}}

    def test_manifest_disables_network_and_disk_usage_but_not_disk_io(self) -> None:
        groups = environment._own_collector_disabled_groups(self.cluster)
        self.assertIn('network', groups)
        self.assertIn('disk', groups)
        self.assertNotIn('diskIO', groups)

    def test_disabled_groups_from_both_argument_spellings(self) -> None:
        def daemonset(args):
            return [{'kind': 'DaemonSet', 'spec': {'template': {'spec': {'containers': [{'args': args}]}}}}]
        self.assertEqual(environment._disabled_groups_from_manifest(
            daemonset(['--port', '9300', '--disable_metrics', 'disk,network'])), ['disk', 'network'])
        self.assertEqual(environment._disabled_groups_from_manifest(
            daemonset(['--disable_metrics=udp'])), ['udp'])
        self.assertEqual(environment._disabled_groups_from_manifest([{'kind': 'Service'}]), [])

    def test_gaps_name_the_groups_a_metric_needs(self) -> None:
        self.assertEqual(environment._own_collector_gaps(
            ['container_network_receive_bytes_total'], ['disk', 'network']), ['network'])
        self.assertEqual(environment._own_collector_gaps(
            ['container_fs_reads_bytes_total', 'container_cpu_usage_seconds_total'], ['disk', 'network']), [])
        self.assertEqual(environment._own_collector_gaps(['node_cpu_seconds_total'], []), ['not_cadvisor'])

    def test_unreachable_prometheus_means_own_collector(self) -> None:
        with mock.patch.object(environment, '_query_prometheus',
                               side_effect=environment.EnvironmentError('boom')):
            section = environment.collect_monitoring_metrics(self.cluster)
        hardware = section['hardware']
        self.assertEqual(section['collector'], environment.COLLECTOR_BEXHOMA)
        self.assertNotIn('available', hardware['total_cpu_util_s'])
        self.assertNotIn('available', hardware['total_fs_read'])
        self.assertIs(hardware['total_network_rx']['available'], False)
        self.assertIn('network', hardware['total_network_rx']['unavailable_reason'])
        self.assertIs(hardware['io_wait_pct']['available'], False)
        self.assertIn('not_cadvisor', hardware['io_wait_pct']['unavailable_reason'])

    def test_no_prometheus_configured_means_own_collector(self) -> None:
        del self.cluster.config['credentials']['k8s']['monitor']['service_monitoring']
        section = environment.collect_monitoring_metrics(self.cluster)
        self.assertEqual(section['collector'], environment.COLLECTOR_BEXHOMA)
        self.assertIs(section['hardware']['total_network_rx']['available'], False)

    def test_answering_prometheus_is_used_as_is(self) -> None:
        present = [{'metric': {'__name__': name}} for name in (
            'container_cpu_usage_seconds_total', 'container_fs_reads_bytes_total',
            'container_network_receive_bytes_total', 'node_cpu_seconds_total')]
        with mock.patch.object(environment, '_query_prometheus', return_value=present):
            section = environment.collect_monitoring_metrics(self.cluster)
        self.assertEqual(section['collector'], environment.COLLECTOR_CLUSTER)
        self.assertTrue(all(metric['available'] for metric in section['hardware'].values()))
        self.assertFalse(any('unavailable_reason' in metric for metric in section['hardware'].values()))

    def test_without_dashboard_pod_the_collector_is_unknown_and_nothing_is_marked(self) -> None:
        self.cluster.components.get_dashboard_pod_name.return_value = ''
        section = environment.collect_monitoring_metrics(self.cluster)
        self.assertEqual(section['collector'], environment.COLLECTOR_UNKNOWN)
        self.assertNotIn('available', section['hardware']['total_network_rx'])


def _load_series(nodename: str, value: str) -> dict:
    return {'metric': {'nodename': nodename}, 'value': [1760000000, value]}


class CurrentLoadTest(unittest.TestCase):
    """Optional per-node current load from node-exporter (#967)."""

    def setUp(self) -> None:
        self.cluster = mock.Mock(namespace='bexhoma')
        self.cluster.config = {'credentials': {'k8s': {'monitor': {
            'service_monitoring': 'http://prometheus.monitor.svc.cluster.local:9090/api/v1/',
        }}}}
        self.cluster.components.get_dashboard_pod_name.return_value = 'bexhoma-dashboard-0'

    def test_queries_join_node_exporter_to_node_names(self) -> None:
        queries = environment._current_load_queries()
        self.assertEqual(set(queries), {'cpu_busy_pct', 'memory_used'})
        for query in queries.values():
            self.assertIn('node_uname_info', query)
            self.assertIn('by (nodename)', query)
        self.assertIn('mode="idle"', queries['cpu_busy_pct'])

    def test_results_map_by_name_or_hostname_label_and_skip_nan(self) -> None:
        nodes = [_node('node-1'), environment.NodeInfo(name='node-2', labels={'kubernetes.io/hostname': 'host2'}),
                 _node('node-3')]
        results = {
            'cpu_busy_pct': [_load_series('node-1', '12.345'), _load_series('host2', '80'),
                             _load_series('elsewhere', '50'), _load_series('node-3', 'NaN')],
            'memory_used': [_load_series('node-1', str(8 * 1024 ** 3))],
        }
        load = environment._current_load_by_node(results, nodes, 'T')
        self.assertEqual(load['node-1'], {'cpu_busy_pct': 12.3, 'memory_used': str(8 * 1024 ** 3),
                                          'collected_at': 'T', 'source': 'prometheus', 'window': '5m'})
        self.assertEqual(load['node-2']['cpu_busy_pct'], 80.0)
        self.assertNotIn('memory_used', load['node-2'])
        self.assertNotIn('node-3', load)

    def test_collect_sets_nodes_and_leaves_unreported_ones_empty(self) -> None:
        nodes = [_node('node-1'), _node('node-2')]

        def query(cluster, pod, url, promql):
            return [_load_series('node-1', '40')] if 'idle' in promql else []
        with mock.patch.object(environment, '_query_prometheus', side_effect=query):
            self.assertTrue(environment.collect_current_load(self.cluster, nodes))
        self.assertEqual(nodes[0].current_load['cpu_busy_pct'], 40.0)
        self.assertEqual(nodes[1].current_load, {})

    def test_failed_query_leaves_nodes_untouched(self) -> None:
        nodes = [_node()]
        with mock.patch.object(environment, '_query_prometheus',
                               side_effect=environment.EnvironmentError('boom')):
            self.assertFalse(environment.collect_current_load(self.cluster, nodes))
        self.assertEqual(nodes[0].current_load, {})

    def test_empty_current_load_is_left_out_of_the_file(self) -> None:
        self.assertNotIn('current_load', _node().to_dict())
        node = _node()
        node.current_load = {'cpu_busy_pct': 1.0}
        self.assertEqual(node.to_dict()['current_load'], {'cpu_busy_pct': 1.0})
        self.assertEqual(environment.NodeInfo.from_dict({**node.to_dict(), 'unknown': 1}), node)


def _previous_environment() -> dict:
    """A canned environment.yml with every section and a hardware baseline."""
    return {
        'environment_contract_version': '1.6.0',
        'cluster': {'context': 'ctx', 'namespace': 'bexhoma', 'collected_at': 'T0'},
        'collected_at': {
            'nodes': 'T1', 'occupancy': 'T1', 'storage_classes': 'T1', 'limits': 'T1',
            'monitoring': 'T1', 'baseline': {'cpu_mem': 'T2', 'fio': 'T2', 'network': 'T2'},
        },
        'occupancy_source': 'prometheus',
        'nodes': [{
            'name': 'n1', 'labels': {}, 'capacity': {}, 'allocatable': {'cpu': '16', 'memory': '64Gi'},
            'os_image': '', 'kernel_version': '', 'container_runtime_version': '', 'architecture': '',
            'free': {'cpu': '8000m'}, 'requested': {'cpu': '8000m'}, 'limits_pct': {'cpu': 50},
            'hardware_baseline': {'cpu_mem': {'events': 1}, 'fio': {'iops': 2}},
        }],
        'excluded_nodes': [{'name': 'tainted'}],
        'storage_classes': [{'name': 'ssd', 'hardware_baseline': {'measured_from': 'n1', 'fio': {'iops': 3}}}],
        'resource_limits': {'node_count': 1},
        'monitoring': {'source_sha256': 'old', 'availability_checked': True, 'hardware': {}},
        'network_matrix': {'n1->n2': {'latency': 4}},
        'hardware_baseline_status': {'complete': False, 'timeout_minutes': 10,
                                     'missing': ['nodes.n1.fio', 'network_matrix.n1->n2']},
    }


def _fresh_node(name: str = 'n1') -> environment.NodeInfo:
    return environment.NodeInfo(name=name, allocatable={'cpu': '32', 'memory': '128Gi'})


class RefreshEnvironmentTest(unittest.TestCase):
    """Refreshing named sections keeps every other one, with its timestamp (#965)."""

    def setUp(self) -> None:
        self.cluster = mock.Mock(context='ctx', namespace='bexhoma')
        self.previous = _previous_environment()
        self.patches = [
            mock.patch.object(environment, 'collect_nodes', return_value=([_fresh_node()], [])),
            mock.patch.object(environment, 'collect_node_usage', return_value=environment.OCCUPANCY_KUBERNETES_API),
            mock.patch.object(environment, 'collect_storage_classes',
                              return_value=[environment.StorageClassInfo(name='ssd')]),
            mock.patch.object(environment, 'apply_ceph_metrics_support', return_value=None),
            mock.patch.object(environment, 'collect_resource_limits', return_value={'node_count': 7}),
            mock.patch.object(environment, 'collect_monitoring_metrics',
                              return_value={'source_sha256': 'new', 'availability_checked': False,
                                            'collector': 'unknown', 'hardware': {}}),
            mock.patch.object(environment, '_now', return_value='NOW'),
        ]
        self.mocks = [patcher.start() for patcher in self.patches]
        self.addCleanup(mock.patch.stopall)

    def _refresh(self, *sections, **kwargs) -> dict:
        return environment.refresh_environment(self.cluster, copy.deepcopy(self.previous), sections, **kwargs)

    def test_monitoring_only_keeps_every_other_section_and_timestamp(self) -> None:
        refreshed = self._refresh('monitoring')
        self.assertEqual(refreshed['monitoring']['source_sha256'], 'new')
        for key in ('nodes', 'excluded_nodes', 'storage_classes', 'resource_limits', 'occupancy_source',
                    'network_matrix', 'hardware_baseline_status'):
            self.assertEqual(refreshed[key], self.previous[key], key)
        self.assertEqual(refreshed['collected_at'], {**self.previous['collected_at'], 'monitoring': 'NOW'})
        self.mocks[0].assert_not_called()
        self.mocks[1].assert_not_called()

    def test_nodes_carry_occupancy_and_baseline_and_imply_limits(self) -> None:
        refreshed = self._refresh('nodes')
        node = refreshed['nodes'][0]
        self.assertEqual(node['allocatable'], {'cpu': '32', 'memory': '128Gi'})
        self.assertEqual(node['free'], {'cpu': '8000m'})
        self.assertEqual(node['hardware_baseline'], self.previous['nodes'][0]['hardware_baseline'])
        self.assertEqual(refreshed['resource_limits'], {'node_count': 7})
        self.assertEqual(refreshed['collected_at']['limits'], 'NOW')
        self.assertEqual(refreshed['collected_at']['occupancy'], 'T1')
        self.assertEqual(refreshed['occupancy_source'], 'prometheus')

    def test_occupancy_is_cleared_before_it_is_collected_again(self) -> None:
        refreshed = self._refresh('occupancy')
        self.assertEqual(refreshed['nodes'][0]['free'], {})
        self.assertEqual(refreshed['occupancy_source'], environment.OCCUPANCY_KUBERNETES_API)
        self.assertEqual(refreshed['collected_at']['limits'], 'NOW')
        self.assertEqual(refreshed['collected_at']['nodes'], 'T1')

    def test_storage_classes_keep_their_baseline(self) -> None:
        refreshed = self._refresh('storage_classes')
        self.assertEqual(refreshed['storage_classes'][0]['hardware_baseline'],
                         self.previous['storage_classes'][0]['hardware_baseline'])

    def test_a_file_from_before_section_timestamps_dates_sections_with_its_own_time(self) -> None:
        del self.previous['collected_at']
        refreshed = self._refresh('monitoring')
        self.assertEqual(refreshed['collected_at']['nodes'], 'T0')
        self.assertEqual(refreshed['collected_at']['baseline'], {'cpu_mem': 'T0', 'fio': 'T0', 'network': 'T0',
                                                                 'storage_fio': 'T0'})
        self.assertNotIn('current_load', refreshed['collected_at'])

    def test_a_file_of_other_nodes_is_refused(self) -> None:
        self.mocks[0].return_value = ([_fresh_node('other')], [])
        with self.assertRaises(environment.EnvironmentError):
            self._refresh('nodes')

    def test_another_namespace_needs_limits_refreshed(self) -> None:
        self.cluster.namespace = 'elsewhere'
        with self.assertRaises(environment.EnvironmentError):
            self._refresh('monitoring')
        self.assertEqual(self._refresh('limits')['cluster']['namespace'], 'elsewhere')

    def test_a_new_file_needs_every_default_section(self) -> None:
        with self.assertRaises(environment.EnvironmentError):
            environment.refresh_environment(self.cluster, None, ['monitoring'])
        created = environment.refresh_environment(self.cluster, None, environment.DEFAULT_SECTIONS)
        self.assertEqual(set(created['collected_at']), set(environment.DEFAULT_SECTIONS))
        self.assertNotIn('hardware_baseline_status', created)

    def test_baseline_is_only_run_when_named(self) -> None:
        with mock.patch.object(environment, 'apply_hardware_baseline', return_value=['network']) as apply:
            self._refresh('monitoring')
            apply.assert_not_called()
            refreshed = self._refresh('baseline', baseline_options={'parts': ['network'], 'timeout_minutes': 5})
        self.assertEqual(apply.call_args.kwargs, {'parts': ['network'], 'timeout_minutes': 5})
        self.assertEqual(refreshed['collected_at']['baseline'], {'cpu_mem': 'T2', 'fio': 'T2', 'network': 'NOW'})

    def test_parse_sections_and_parts(self) -> None:
        from bexhoma.benchmarks.hardware import baseline as hardware_baseline
        self.assertEqual(environment.parse_sections('monitoring, nodes'), ['nodes', 'monitoring'])
        self.assertEqual(environment.parse_sections('all'), list(environment.SECTIONS))
        self.assertEqual(environment.parse_baseline_parts(None), list(hardware_baseline.BASELINE_PARTS))
        self.assertEqual(environment.parse_baseline_parts('network,fio'), ['fio', 'network'])
        for parse, text in ((environment.parse_sections, 'nodez'), (environment.parse_sections, ''),
                            (environment.parse_baseline_parts, 'gpu')):
            with self.assertRaises(environment.EnvironmentError):
                parse(text)


class ApplyHardwareBaselinePartsTest(unittest.TestCase):
    """A baseline rerun replaces only the parts it ran (#965)."""

    def _apply(self, result, **kwargs) -> tuple[dict, list]:
        from bexhoma.benchmarks.hardware import baseline as hardware_baseline
        environment_dict = _previous_environment()
        with mock.patch.object(hardware_baseline, 'run_hardware_baseline', return_value=result) as run:
            ran = environment.apply_hardware_baseline(mock.Mock(), environment_dict, **kwargs)
        self.run_kwargs = run.call_args.kwargs if run.called else None
        return environment_dict, ran

    def test_network_only_keeps_node_results_and_their_missing_entries(self) -> None:
        from bexhoma.benchmarks.hardware import baseline as hardware_baseline
        result = hardware_baseline.HardwareBaselineResult(code='c', network_matrix={'n1->n2': {'latency': 9}})
        merged, ran = self._apply(result, parts=['network'])
        self.assertEqual(ran, ['network'])
        self.assertEqual(self.run_kwargs['parts'], ['network'])
        self.assertEqual(merged['nodes'][0]['hardware_baseline'], {'cpu_mem': {'events': 1}, 'fio': {'iops': 2}})
        self.assertEqual(merged['network_matrix'], {'n1->n2': {'latency': 9}})
        self.assertEqual(merged['hardware_baseline_status']['missing'], ['nodes.n1.fio'])
        self.assertFalse(merged['hardware_baseline_status']['complete'])

    def test_a_rerun_part_without_result_drops_the_old_one(self) -> None:
        from bexhoma.benchmarks.hardware import baseline as hardware_baseline
        result = hardware_baseline.HardwareBaselineResult(code='c', missing=['nodes.n1.fio'])
        merged, _ = self._apply(result, parts=['fio'])
        self.assertEqual(merged['nodes'][0]['hardware_baseline'], {'cpu_mem': {'events': 1}})
        self.assertEqual(merged['hardware_baseline_status']['missing'],
                         ['network_matrix.n1->n2', 'nodes.n1.fio'])
        self.assertEqual(merged['network_matrix'], {'n1->n2': {'latency': 4}})

    def test_parts_with_nothing_to_run_do_not_start_a_sweep(self) -> None:
        merged, ran = self._apply(None, parts=['network'], network_topology='none')
        self.assertEqual(ran, [])
        self.assertIsNone(self.run_kwargs)
        self.assertEqual(merged, _previous_environment())

    def test_storage_fio_keeps_classes_that_were_not_swept(self) -> None:
        from bexhoma.benchmarks.hardware import baseline as hardware_baseline
        result = hardware_baseline.HardwareBaselineResult(code='c')
        merged, ran = self._apply(result, parts=['storage_fio'], storage_classes=['cephcsi'])
        self.assertEqual(ran, ['storage_fio'])
        self.assertIn('hardware_baseline', merged['storage_classes'][0])


if __name__ == '__main__':
    unittest.main()
