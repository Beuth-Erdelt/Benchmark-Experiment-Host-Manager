"""Host information of a pod with few calls (:class:`bexhoma.configurations.host.HostProbe`).

Moved from test_fewer_calls.py (#1059).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest import mock

from kubernetes import client as k8s

from bexhoma.cluster.api import POD_NOT_READ
from bexhoma.configurations.host import HostProbe, STATIC_HOST_INFO, _field

__all__ = []


def _pod(name='sut-0', app='bexhoma', phase='Running', uid='uid-1', node='cl-worker1',
         containers=('dbms', 'monitor'), init_containers=(), restarts=(0, 2), waiting=(None, None),
         init_waiting=()):
    """A V1Pod as the API returns it."""
    statuses = [
        k8s.V1ContainerStatus(
            name=container, image='i', image_id='i', ready=True, restart_count=count,
            state=k8s.V1ContainerState(waiting=k8s.V1ContainerStateWaiting(reason=reason) if reason else None))
        for container, count, reason in zip(containers, restarts, waiting)]
    init_statuses = [
        k8s.V1ContainerStatus(
            name=container, image='i', image_id='i', ready=False, restart_count=0,
            state=k8s.V1ContainerState(waiting=k8s.V1ContainerStateWaiting(reason=reason) if reason else None))
        for container, reason in zip(init_containers, init_waiting)]
    return k8s.V1Pod(
        metadata=k8s.V1ObjectMeta(name=name, uid=uid, labels={'app': app}),
        spec=k8s.V1PodSpec(
            node_name=node,
            containers=[k8s.V1Container(name=container) for container in containers],
            init_containers=[k8s.V1Container(name=container) for container in init_containers] or None),
        status=k8s.V1PodStatus(phase=phase, container_statuses=statuses,
                               init_container_statuses=init_statuses or None))



_HOST_OUTPUTS = {
    'cat /proc/meminfo': 'MemTotal:       2113450364 kB\nMemFree:        1000 kB\n'
                         'HugePages_Total:       4\nHugePages_Free:        3\nHugePages_Rsvd:        0\n',
    'head -n 30 /proc/cpuinfo': 'processor\t: 0\nmodel\t\t: 207\nmodel name\t: INTEL(R) XEON(R) PLATINUM 8570\n',
    'cat /proc/stat': 'cpu  1 2 3\n' + ''.join(f'cpu{i} 1 2 3\n' for i in range(224)) + 'intr 5 0\n',
    'uname -r': '6.8.0-137-generic\n',
    'df -m /': 'Filesystem     1M-blocks   Used Available Use% Mounted on\noverlay 1800943 856817 852572  51% /\n',
    'du -m': '1234\t/data\n',
    'df -hP /data': 'Filesystem Size Used Avail Use% Mounted on\n/dev/rbd0 100G 55G 46G 55% /data\n',
    'cat /proc/self/status': 'Name:\tcat\nCpus_allowed:\tff\nCpus_allowed_list:\t0-223\n',
}


def _probe(outputs: dict, pod_object=None):
    """A HostProbe whose commands answer from ``outputs`` (command prefix -> stdout)."""
    commands = []

    def run(command='', pod='', **_):
        commands.append(command)
        for prefix, stdout in outputs.items():
            if command.startswith(prefix):
                return '', stdout, ''
        return '', '', ''

    cluster = SimpleNamespace(api=SimpleNamespace(_read_pod=lambda pod: pod_object if pod_object is not None else POD_NOT_READ),
                              exec=SimpleNamespace(kubectl=mock.Mock(return_value='')))
    config = SimpleNamespace(
        logger=mock.Mock(), pod_sut='sut-0', execute_command_in_pod_sut=run,
        experiment=SimpleNamespace(cluster=cluster), sut_startup_args=['-c', 'x'],
        deployment_infos={'deployment': {'sut': {'data_path': '/data', 'mount_path': '/data'}}},
        dockertemplate={}, use_storage=lambda: True, use_ramdisk=lambda: False)
    return HostProbe(config), commands



class HostProbeTest(unittest.TestCase):
    """M7/M8: same host info, fewer calls."""

    def test_field_matches_awk(self) -> None:
        df = _HOST_OUTPUTS['df -m /']
        self.assertEqual(_field(df, 1, 2), '856817')          # awk 'NR == 2{print $3}'
        self.assertEqual(_field('9\t/etc\n', -1, 0), '9')     # awk 'END{print $1}'
        self.assertEqual(_field('', -1, 0), '')
        self.assertEqual(_field('only one line\n', 1, 2), '')

    def test_disk_values_parsed_without_awk(self) -> None:
        probe, commands = _probe(_HOST_OUTPUTS)
        self.assertEqual(probe.get_host_diskspace_used(), 856817)
        self.assertEqual(probe.get_host_diskspace_used_data('/data'), 1234)
        self.assertEqual(commands, ['df -m /', 'du -m -xLs /data'])
        self.assertFalse(any('$' in command for command in commands))

    def test_data_path_on_root_has_no_volume(self) -> None:
        # ephemeral storage: the data path is on the overlay, bexhoma-data is
        # mounted below it and must not be taken as the data volume
        probe, commands = _probe({
            'df -hP /cockroach/cockroach-data': 'Filesystem Size Used Avail Use% Mounted on\n'
                                                'overlay 879G 680G 155G 82% /\n',
            'df -hP': 'csi-cephfs-node@x=/volumes/csi/csi-vol-1/2 1000G 674G 327G 68% '
                                     '/cockroach/cockroach-data/extern/data\n',
        })
        self.assertEqual(probe.get_host_volume(mount_path='/cockroach/cockroach-data'), ('', ''))
        self.assertEqual(commands, ['df -hP /cockroach/cockroach-data'])

    def test_volume_fallback_only_without_path(self) -> None:
        probe, commands = _probe({'df -hP': 'Filesystem Size Used Avail Use% Mounted on\noverlay 879G 680G 155G 82% /\n'
                                            'dev/x 100G 55G 46G 55% /var/lib/kubelet/volumes/x\n'})
        probe._config.deployment_infos = {}
        self.assertEqual(probe.get_host_volume(), ('100G', '55G'))
        self.assertEqual(commands, ['df -hP'])

    def test_proc_values(self) -> None:
        """The files are searched here: the image of Trino has neither grep nor awk (#832)."""
        probe, commands = _probe(_HOST_OUTPUTS)
        self.assertEqual(probe.get_host_memory(), 2113450364 * 1024)
        self.assertEqual(probe.get_host_hugepages_total(), 4)
        self.assertEqual(probe.get_host_hugepages_free(), 3)
        self.assertEqual(probe.get_host_cpu(), 'INTEL(R) XEON(R) PLATINUM 8570')
        self.assertEqual(probe.get_host_cores(), 224)
        self.assertEqual(probe.get_host_cpulist(), '0-223')
        self.assertFalse([command for command in commands if 'grep' in command or 'awk' in command])

    def test_failed_probes_give_none(self) -> None:
        """A failed probe is unknown (None), not a size or count of 0 (#1003)."""
        probe, _ = _probe({})
        self.assertIsNone(probe.get_host_diskspace_used())
        self.assertIsNone(probe.get_host_diskspace_used_data('/data'))
        self.assertEqual(probe.get_host_volume(mount_path='/data'), (None, None))
        for name in ('get_host_memory', 'get_host_cores', 'get_host_system', 'get_host_cpulist',
                     'get_host_hugepages_total', 'get_host_hugepages_free'):
            with self.subTest(probe=name):
                self.assertIsNone(getattr(probe, name)())

    def test_raising_probes_give_none(self) -> None:
        """A command that raises is a failed probe, not an empty value (#1003)."""
        probe, _ = _probe({})
        probe._config.execute_command_in_pod_sut = mock.Mock(side_effect=RuntimeError('stream closed'))
        with mock.patch('logging.error'):
            self.assertEqual(probe.get_host_volume(mount_path='/data'), (None, None))
            probe._config.deployment_infos = {}
            self.assertEqual(probe.get_host_volume(), (None, None))
            self.assertIsNone(probe.get_host_cpulist())

    def test_no_volumes_line_is_no_volume(self) -> None:
        probe, _ = _probe({})
        probe._config.deployment_infos = {}
        self.assertEqual(probe.get_host_volume(), ('', ''))

    def test_node_from_kubectl(self) -> None:
        """Without the API object the node comes from kubectl; unreadable output is unknown (#1003)."""
        probe, _ = _probe({})
        kubectl = probe._config.experiment.cluster.exec.kubectl
        kubectl.return_value = '{"metadata": {"name": "sut-0"}, "spec": {"nodeName": "cl-worker3"}}'
        self.assertEqual(probe.get_host_node(), 'cl-worker3')
        kubectl.return_value = '{"metadata": {"name": "sut-1"}, "spec": {"nodeName": "cl-worker3"}}'
        self.assertIsNone(probe.get_host_node())
        kubectl.return_value = 'Error from server (NotFound)'
        self.assertIsNone(probe.get_host_node())

    def test_failed_volume_probe_keeps_the_labels(self) -> None:
        probe, _ = _probe({})
        probe._config.experiment.cluster.label_pvc = mock.Mock(return_value=True)
        probe._label_pvc('pvc-1', None, None)
        probe._label_pvc('pvc-1', '100G', None)
        probe._config.experiment.cluster.label_pvc.assert_not_called()

    def test_missing_data_path_is_no_data(self) -> None:
        """A data path the pod does not have (placeholder SUT, data in workers) is no data, not a failed probe."""
        probe, _ = _probe({})
        missing = {'du ': "du: cannot access '/cockroach/cockroach-data': No such file or directory\n",
                   'df ': 'df: /cockroach/cockroach-data: No such file or directory\n'}

        def run(command='', pod='', **_):
            for prefix, stderr in missing.items():
                if command.startswith(prefix):
                    return '', '', stderr
            return '', '', ''
        probe._config.execute_command_in_pod_sut = run
        self.assertEqual(probe.get_host_diskspace_used_data('/cockroach/cockroach-data'), 0)
        self.assertEqual(probe.get_host_volume(mount_path='/cockroach/cockroach-data'), ('', ''))

    def test_no_data_path_is_zero(self) -> None:
        """Without a known data path there is nothing to measure: 0, not a failed probe."""
        probe, commands = _probe({})
        probe._config.deployment_infos = {}
        self.assertEqual(probe.get_host_diskspace_used_data(''), 0)

    def test_host_info_once_per_pod_uid(self) -> None:
        pod = _pod(uid='uid-1', node='cl-worker7')
        probe, commands = _probe(_HOST_OUTPUTS, pod)
        first = probe.get_host_all()
        self.assertEqual(list(first), ['RAM', 'CPU', 'GPU', 'GPUIDs', 'Cores', 'host', 'node', 'disk',
                                       'datadisk', 'volume_size', 'volume_used', 'cuda', 'hugepages_total',
                                       'hugepages_free', 'cpu_list', 'args', 'pod_uid'])
        self.assertEqual(first['node'], 'cl-worker7')
        self.assertEqual(first['datadisk'], 1234)
        self.assertEqual((first['volume_size'], first['volume_used']), ('100G', '55G'))
        self.assertEqual(sum(command.startswith("nvidia-smi | grep") for command in commands), 1, 'cuda once')
        commands.clear()
        second = probe.get_host_all()
        self.assertEqual(second, first)
        self.assertEqual(commands, ['df -m /', 'du -m -xLs /data', 'df -hP /data',
                                    'cat /proc/meminfo'])
        # a recreated pod (same name, new uid) is measured again
        pod.metadata.uid = 'uid-2'
        commands.clear()
        probe.get_host_all()
        self.assertIn('uname -r', commands)
        self.assertEqual(set(STATIC_HOST_INFO) - set(first), set())

    def test_failed_first_measurement_is_not_reused(self) -> None:
        probe, commands = _probe({'df -m /': _HOST_OUTPUTS['df -m /']}, _pod(uid='uid-1'))
        probe.get_host_all()
        commands.clear()
        probe.get_host_all()
        self.assertIn('uname -r', commands)

    def test_volume_labels_reuse_the_measurement_and_skip_unchanged_values(self) -> None:
        probe, commands = _probe(_HOST_OUTPUTS)
        probe._config.configuration = 'PostgreSQL-1'
        probe._config.code = '42'
        probe._config.deployment_infos['deployment']['sut']['pvc'] = ['pvc-1']
        probe._config.experiment.cluster.api.get_pods = mock.Mock(return_value=['sut-0'])
        probe._config.experiment.cluster.label_pvc = mock.Mock(return_value=True)
        with mock.patch('builtins.print'):
            probe.check_volumes(measured={'sut-0': ('100G', '55G')})
            probe.check_volumes()
        self.assertEqual(commands, ['df -hP /data'])
        probe._config.experiment.cluster.label_pvc.assert_called_once_with(
            'pvc-1', {'volume_size': '100G', 'volume_used': '55G'})

    def test_restarts_from_already_read_counts(self) -> None:
        probe, _ = _probe({})
        self.assertEqual(probe.get_host_restarts('sut-0', counts={'dbms': 1, 'monitor': 0}), '1 0')
        probe._config.experiment.cluster.exec.kubectl.assert_not_called()


if __name__ == '__main__':
    unittest.main()
