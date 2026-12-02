"""
The cluster object is split by composition (#1015): the parts are components of
their own, reached as attributes of :class:`bexhoma.clusters.Kubernetes`, and
``Kubernetes`` has no delegates for them. A method moved to a component must
not come back to ``Kubernetes``.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import contextlib
import io
import os
import unittest
from unittest import mock

from bexhoma.cluster.api import ClusterApi
from bexhoma.cluster.archive import ClusterArchive
from bexhoma.cluster.components import ClusterComponents
from bexhoma.cluster.exec import ClusterExec
from bexhoma.cluster.jobs import ClusterJobs
from bexhoma.cluster.queue import ClusterQueue
from bexhoma.clusters import AWS, Kubernetes

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: attribute -> (class of the component, its methods that must not be on Kubernetes)
COMPONENTS = {
    'api': (ClusterApi, (
        'get_deployments', 'get_pods', 'get_stateful_sets', '_call_api', '_read_pod', 'get_pod_uid', 'get_pod_status',
        'is_pod_ready', 'get_pods_labels', 'get_services', 'get_ports_of_service', 'get_pvc', 'pvc_exists',
        'get_pvc_by_selector', 'get_pvc_storage_class', 'get_storage_class_info', 'get_pvc_rbd_image',
        'get_ceph_metrics_support', 'get_pvc_labels', 'get_pvc_specs', 'get_pvc_status', '_build_label_selector',
        'list_pods_full', 'list_pvcs_full', 'list_deployments_full', 'list_stateful_sets_full', 'list_services_full',
        'list_jobs_full', 'get_stateful_set_pods', 'pod_log', 'get_pod_restart_counts', 'get_terminated_containers',
        'get_pod_waiting_reasons', 'get_pod_unschedulable', 'get_pod_containers', 'get_service_endpoints')),
    'archive': (ClusterArchive, (
        'set_code', 'copy_manifest', '_pod_label', 'store_pod_description', 'store_job_description',
        'job_description_exists', 'pod_description_exists', 'store_pod_log', 'store_previous_pod_logs',
        'pod_log_exists')),
    'queue': (ClusterQueue, (
        '_messagequeue_pod', 'refill_messagequeue', 'fill_messagequeue', 'set_messagequeue_values',
        'set_pod_counter', 'get_pod_counter')),
    'jobs': (ClusterJobs, (
        'get_jobs', 'get_jobs_labels', 'get_job_status', 'get_job_failed', 'delete_job', 'delete_job_pods',
        'get_job_pods')),
    'components': (ClusterComponents, (
        'get_dashboard_name', 'get_dashboard_pod_name', 'is_dashboard_running', 'start_dashboard', 'restart_dashboard',
        'stop_dashboard', 'forward_dashboard_ports', 'get_messagequeue_name', 'is_messagequeue_running',
        'start_messagequeue', 'stop_messagequeue', 'is_monitoring_healthy', 'start_monitoring_cluster',
        'stop_monitoring', 'start_datadir', 'start_resultdir', 'stop_sut', 'stop_loading', 'stop_benchmarker',
        'find_free_local_port', 'forward_sut_port')),
    'exec': (ClusterExec, (
        'kubectl', 'kubectl_result', 'kubectl_checked', '_report_kubectl_error', 'execute_command_in_pod',
        'execute_command_in_pod_api', '_take_exec_client', '_return_exec_client', '_exec_clients_current',
        'upload_file', 'upload_files', '_remote_dirs', '_ensure_remote_dir', 'download_file', 'download_folder',
        'pod_description', 'job_description', '_port_forward')),
}

#: Methods removed without a successor (no caller in the repository).
REMOVED = ('add_to_messagequeue', 'delete_messagequeue_key', 'set_pod_config')


class ComponentsTest(unittest.TestCase):

    def test_methods_live_on_their_component(self):
        for attribute, (component, methods) in COMPONENTS.items():
            for name in methods:
                with self.subTest(component=attribute, method=name):
                    self.assertTrue(callable(getattr(component, name, None)))
                    self.assertFalse(hasattr(Kubernetes, name))
                    self.assertFalse(hasattr(AWS, name))

    def test_removed_methods_stay_removed(self):
        for name in REMOVED:
            with self.subTest(method=name):
                self.assertFalse(hasattr(Kubernetes, name))
                for component, _ in COMPONENTS.values():
                    self.assertFalse(hasattr(component, name))

    def test_stopping_jobs_goes_through_the_jobs(self):
        """cluster.components.stop_loading()/stop_benchmarker() use cluster.jobs."""
        for method, component in (('stop_loading', 'loading'), ('stop_benchmarker', 'benchmarker')):
            with self.subTest(method=method):
                cluster = Kubernetes.__new__(Kubernetes)
                cluster.exec = ClusterExec(cluster)
                cluster.api = ClusterApi(cluster)
                cluster.appname = 'bexhoma'
                cluster.jobs = mock.Mock()
                cluster.jobs.get_jobs.return_value = ['job-1']
                cluster.jobs.get_job_status.return_value = True
                cluster.jobs.get_job_pods.return_value = ['pod-1']
                cluster.api.get_pod_status = mock.Mock(return_value='Succeeded')
                cluster.delete_pod = mock.Mock()
                cluster.components = ClusterComponents(cluster)
                with contextlib.redirect_stdout(io.StringIO()):
                    getattr(cluster.components, method)(experiment='42', configuration='pg-1')
                cluster.jobs.get_jobs.assert_called_once_with('bexhoma', component, '42', 'pg-1')
                cluster.jobs.delete_job.assert_called_once_with('job-1')
                cluster.jobs.get_job_pods.assert_called_once_with('bexhoma', component, '42', 'pg-1')
                cluster.delete_pod.assert_called_once_with('pod-1')

    def test_cluster_object_has_its_components(self):
        cluster = Kubernetes(os.path.join(_REPO, 'k8s-cluster.config'), context='none', connect=False)
        for attribute, (component, _) in COMPONENTS.items():
            with self.subTest(component=attribute):
                self.assertIsInstance(getattr(cluster, attribute), component)
        self.assertIs(cluster.archive._cluster, cluster)
        self.assertIs(cluster.queue._cluster, cluster)
        self.assertIs(cluster.jobs._cluster, cluster)
        self.assertIs(cluster.components._cluster, cluster)
        self.assertIs(cluster.exec._cluster, cluster)
        self.assertIs(cluster.api._cluster, cluster)
        self.assertFalse(hasattr(cluster, '_storage_class_info'))
        self.assertEqual(cluster.api._storage_class_info, {})
        self.assertEqual(cluster.calls_failed, [])
        self.assertFalse(hasattr(cluster, 'code'))
        self.assertFalse(hasattr(cluster, 'monitor_cluster_exists'))
        self.assertFalse(cluster.components.monitor_cluster_exists)
        self.assertIsNone(cluster.archive.code)
        self.assertEqual(cluster.archive.logs_not_stored, [])


if __name__ == '__main__':
    unittest.main()
