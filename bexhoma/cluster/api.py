"""
Reads of a cluster object through the Kubernetes API, with kubectl as fallback.

Names, labels and full objects of pods, deployments, StatefulSets, services,
PVCs and jobs; the state of a pod (phase, readiness, restarts, containers,
waiting reasons, scheduling); pod logs; storage classes, Ceph RBD images and
whether Prometheus has a pool's Ceph metrics; endpoints of a service.

A handler that lists objects retries after an API error itself
(:func:`~bexhoma.cluster_calls.bounded_api_retry`, with the cluster's
:meth:`~bexhoma.clusters.Kubernetes._retry_after_api_error`). A single request
goes through :meth:`ClusterApi._call_api`, which renews the access token and
otherwise returns :data:`API_NOT_CALLED`, so the caller asks kubectl
(``cluster.exec``).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import re
from typing import TYPE_CHECKING

from kubernetes import client as kubernetes_client
from kubernetes.client.rest import ApiException

from bexhoma import console
from .. import ceph_storage, object_storage
from ..cluster_calls import ClusterUnreachable, bounded_api_retry
from .process import _is_not_found, decode_output

if TYPE_CHECKING:
    from ..clusters import Kubernetes

__all__ = ['ClusterApi', 'API_NOT_CALLED', 'POD_NOT_READ']

#: Returned by :meth:`ClusterApi._call_api` when a request could not be
#: answered through the API (no client, or the API keeps failing): the caller
#: then asks kubectl as before.
API_NOT_CALLED = object()

#: Returned by :meth:`ClusterApi._read_pod` when the Pod could not be read
#: through the API; the same sentinel as :data:`API_NOT_CALLED`.
POD_NOT_READ = API_NOT_CALLED


class ClusterApi:
    """Reads of the cluster (``cluster.api``), through the Kubernetes API clients of the cluster object.

    Caches what does not change during a run: storage classes and whether
    Prometheus has the Ceph metrics of a pool.

    :param cluster: The cluster object.
    """

    def __init__(self, cluster: Kubernetes) -> None:
        self._cluster = cluster
        # Ceph monitoring lookups, cached per run (see get_storage_class_info()
        # and get_ceph_metrics_support())
        self._storage_class_info: dict = {}
        self._ceph_metrics_support: dict = {}
        # answer of get_ceph_gateway_metrics_support() (None: Prometheus could not be asked)
        self._ceph_gateway_support: bool | None = None
        self._ceph_gateway_support_known = False

    @bounded_api_retry
    def get_deployments(self, app='', component='', experiment='', configuration=''):
        """
        Return names of Deployments matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value (e.g. ``sut``, ``monitoring``).
        :param experiment: ``experiment`` label value (experiment code).
        :param configuration: ``configuration`` label value (DBMS config name).
        :return: List of Deployment names.
        """
        if not app:
            app = self._cluster.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self._cluster.logger.debug(f'ClusterApi.get_deployments({label})')
        try:
            api_response = self._cluster.v1apps.list_namespaced_deployment(self._cluster.namespace, label_selector=label)
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_deployment", e, 'get_deployments')
            return self.get_deployments(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def get_pods(self, app='', component='', experiment='', configuration='', dbms='', status=''):
        """
        Return names of Pods matching the given label selectors and optional phase.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param dbms: ``dbms`` label value (DBMS type, e.g. ``MonetDB``).
        :param status: Pod phase to filter by (e.g. ``Running``, ``Succeeded``).
        :return: List of Pod names.
        """
        self._cluster.logger.debug('ClusterApi.get_pods()')
        if not app:
            app = self._cluster.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        if dbms:
            label += ',dbms=' + dbms
        field_selector = 'status.phase=' + status if status else ''
        self._cluster.logger.debug(f'get_pods label({label})')
        try:
            api_response = self._cluster.v1core.list_namespaced_pod(
                self._cluster.namespace, label_selector=label, field_selector=field_selector
            )
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_pod for get_pods", e, 'get_pods')
            return self.get_pods(
                app=app, component=component, experiment=experiment,
                configuration=configuration, dbms=dbms, status=status
            )

    @bounded_api_retry
    def get_stateful_sets(self, app='', component='', experiment='', configuration=''):
        """
        Return names of StatefulSets matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :return: List of StatefulSet names.
        """
        self._cluster.logger.debug('ClusterApi.get_stateful_sets()')
        if not app:
            app = self._cluster.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self._cluster.logger.debug('get_stateful_sets' + label)
        try:
            api_response = self._cluster.v1apps.list_namespaced_stateful_set(self._cluster.namespace, label_selector=label)
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_stateful_set", e, 'get_stateful_sets')
            return self.get_stateful_sets(
                app=app, component=component, experiment=experiment, configuration=configuration
            )

    def _call_api(self, name, call, client='v1core', definitive=(404,), attempts=3):
        """
        Send one request through the Kubernetes API; the caller falls back to kubectl.

        An API error is retried with a new access token. A status in
        ``definitive`` is the answer itself (e.g. 404: the object does not
        exist), on which kubectl would fail as well.

        :param name: API method, for messages.
        :param call: Function without arguments that sends the request; it
            looks the client up when called, so a retry uses the new one.
        :param client: Attribute holding the API client the request needs.
        :param definitive: HTTP statuses returned as ``None`` without a retry.
        :param attempts: API errors tolerated before giving up.
        :return: The reply; ``None`` for a status in ``definitive``;
            :data:`API_NOT_CALLED` if there is no API client or the API keeps
            failing, so the caller falls back to kubectl.
        """
        if getattr(self._cluster, client, None) is None:
            return API_NOT_CALLED
        try:
            return call()
        except ClusterUnreachable as e:
            # the client's retries are spent; kubectl waits for the cluster to come back
            self._cluster._report_api_error(name, e, action="falling back to kubectl")
            return API_NOT_CALLED
        except ApiException as e:
            if e.status in definitive:
                return None
            if attempts <= 1:
                self._cluster._report_api_error(name, e, action="falling back to kubectl")
                return API_NOT_CALLED
            self._cluster._report_api_error(name, e)
        except Exception as e:
            # a connection error the client's own retries did not overcome;
            # kubectl waits for the cluster to come back
            self._cluster._report_api_error(name, e, action="falling back to kubectl")
            return API_NOT_CALLED
        self._cluster.cluster_access()
        self._cluster.wait(2)
        return self._call_api(name, call, client=client, definitive=definitive, attempts=attempts - 1)

    def _read_pod(self, pod, attempts=3):
        """
        Read one Pod through the API.

        :param pod: Name of the Pod.
        :param attempts: API errors (other than 404) tolerated before giving up.
        :return: The ``V1Pod``; ``None`` if the Pod does not exist;
            :data:`POD_NOT_READ` if there is no API client or the API keeps
            failing, so the caller falls back to kubectl.
        """
        if not pod:
            return POD_NOT_READ
        return self._call_api(
            'CoreV1Api->read_namespaced_pod',
            lambda: self._cluster.v1core.read_namespaced_pod(name=pod, namespace=self._cluster.namespace),
            attempts=attempts)

    def get_pod_uid(self, pod) -> str:
        """
        Return the UID of a named Pod.

        A Pod that Kubernetes replaces (evicted, rescheduled) gets a new UID,
        also a StatefulSet Pod that keeps its name.

        :param pod: Name of the Pod.
        :return: The UID, or ``''`` if the Pod does not exist or cannot be read.
        :rtype: str
        """
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return ''
        if pod_object is not POD_NOT_READ:
            return pod_object.metadata.uid or ''
        result = self._cluster.exec.kubectl(f'get pod {pod} -o jsonpath="{{.metadata.uid}}"')
        return (result or '').strip().strip('"')

    @bounded_api_retry
    def get_pod_status(self, pod, app=''):
        """
        Return the phase of a named Pod.

        Reads the Pod itself; a Pod without the ``app`` label ``app`` counts
        as not found, as when all Pods of ``app`` were listed.

        :param pod: Pod name to look up.
        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :return: Phase string (e.g. ``Running``, ``Succeeded``) or ``""`` if not found.
        """
        self._cluster.logger.debug('ClusterApi.get_pod_status()')
        if not app:
            app = self._cluster.appname
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return ""
        if pod_object is not POD_NOT_READ:
            if (pod_object.metadata.labels or {}).get('app') != app:
                return ""
            return pod_object.status.phase or ""
        try:
            api_response = self._cluster.v1core.list_namespaced_pod(self._cluster.namespace, label_selector='app=' + app)
            if api_response.items:
                for item in api_response.items:
                    if item.metadata.name == pod:
                        return item.status.phase
                return ""
            else:
                return ""
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_pod for get_pod_status", e, 'get_pod_status')
            return self.get_pod_status(pod=pod, app=app)

    @bounded_api_retry
    def is_pod_ready(self, pod):
        """
        Return whether a Pod's ``Ready`` condition is ``True``.

        :param pod: Name of the Pod to check.
        :return: ``True`` if the Pod is ready, ``False`` otherwise.
        """
        self._cluster.logger.debug('ClusterApi.is_pod_ready()')
        try:
            api_response = self._cluster.v1core.read_namespaced_pod(name=pod, namespace=self._cluster.namespace)
            for condition in api_response.status.conditions:
                if condition.type == "Ready":
                    return condition.status == "True"
            return False
        except ApiException as e:
            self._cluster._retry_after_api_error("read_namespaced_pod for is_pod_ready", e, 'is_pod_ready')
            return self.is_pod_ready(pod=pod)

    @bounded_api_retry
    def get_pods_labels(self, app='', component='', experiment='', configuration=''):
        """
        Return a dict mapping Pod name to label dict for Pods matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :return: Dict ``{pod_name: labels_dict}``.
        """
        self._cluster.logger.debug('ClusterApi.get_pods_labels()')
        if not app:
            app = self._cluster.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        pod_labels = {}
        try:
            api_response = self._cluster.v1core.list_namespaced_pod(self._cluster.namespace, label_selector=label)
            if api_response.items:
                for item in api_response.items:
                    pod_labels[item.metadata.name] = item.metadata.labels
            return pod_labels
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_pod for get_pods_labels", e, 'get_pods_labels')
            return self.get_pods_labels(
                app=app, component=component, experiment=experiment, configuration=configuration
            )

    @bounded_api_retry
    def get_services(self, app='', component='', experiment='', configuration=''):
        """
        Return names of Services matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :return: List of Service names.
        """
        self._cluster.logger.debug('ClusterApi.get_services()')
        if not app:
            app = self._cluster.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self._cluster.logger.debug(f'get_services({label})')
        try:
            api_response = self._cluster.v1core.list_namespaced_service(self._cluster.namespace, label_selector=label)
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_service", e, 'get_services')
            return self.get_services(
                app=app, component=component, experiment=experiment, configuration=configuration
            )

    @bounded_api_retry
    def get_ports_of_service(self, app='', component='', experiment='', configuration=''):
        """
        Return the port numbers exposed by the first Service matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :return: List of port number strings from the first matched Service.
        """
        self._cluster.logger.debug('ClusterApi.get_ports_of_service()')
        if not app:
            app = self._cluster.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self._cluster.logger.debug('get_ports_of_service' + label)
        try:
            api_response = self._cluster.v1core.list_namespaced_service(self._cluster.namespace, label_selector=label)
            if api_response.items:
                return [str(p.port) for p in api_response.items[0].spec.ports]
            else:
                return []
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_service", e, 'get_ports_of_service')
            return self.get_ports_of_service(
                app=app, component=component, experiment=experiment, configuration=configuration
            )

    @bounded_api_retry
    def get_pvc(self, app='', component='', experiment='', configuration='', pvc=''):
        """
        Return names of PersistentVolumeClaims matching the given selectors.

        If ``pvc`` is provided, only the entry with that exact name is returned.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param pvc: Optional PVC name to filter by.
        :return: List of PVC names.
        """
        self._cluster.logger.debug('ClusterApi.get_pvc()')
        if not app:
            app = self._cluster.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self._cluster.logger.debug(f'get_pvc({label})')
        try:
            api_response = self._cluster.v1core.list_namespaced_persistent_volume_claim(
                self._cluster.namespace, label_selector=label
            )
            if pvc:
                return [p.metadata.name for p in api_response.items if p.metadata.name == pvc]
            else:
                return [p.metadata.name for p in api_response.items]
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_persistent_volume_claim", e, 'get_pvc')
            return self.get_pvc(
                app=app, component=component, experiment=experiment, configuration=configuration, pvc=pvc
            )

    @bounded_api_retry
    def pvc_exists(self, name):
        """
        Return whether a PVC with the given name exists in the namespace.

        :param name: Name of the PVC to check.
        :return: ``True`` if the PVC exists, ``False`` if not found (HTTP 404).
        """
        self._cluster.logger.debug('ClusterApi.pvc_exists()')
        try:
            self._cluster.v1core.read_namespaced_persistent_volume_claim(
                namespace=self._cluster.namespace, name=name
            )
            return True
        except ApiException as e:
            if e.status == 404:
                return False
            else:
                self._cluster._retry_after_api_error("read_namespaced_persistent_volume_claim", e, 'pvc_exists')
                return self.pvc_exists(name=name)

    def get_pvc_by_selector(self, label_selector):
        """
        Return names of PersistentVolumeClaims matching a raw label selector.

        Unlike :meth:`get_pvc` the selector is not bound to bexhoma's labels, so
        PVCs created by others (e.g. a Helm chart's ``app=yb-tserver``) are found.
        Never raises: an API error gives an empty list.

        :param label_selector: Kubernetes label selector, e.g. ``app=yb-tserver``.
        :return: List of PVC names.
        """
        self._cluster.logger.debug(f'ClusterApi.get_pvc_by_selector({label_selector})')
        try:
            api_response = self._cluster.v1core.list_namespaced_persistent_volume_claim(
                self._cluster.namespace, label_selector=label_selector)
            return [p.metadata.name for p in api_response.items]
        except Exception as e:
            console.warning(f"WARN: could not list PVCs with selector {label_selector} ({getattr(e, 'status', e)})")
            return []

    @bounded_api_retry
    def get_pvc_storage_class(self, name):
        """
        Return the storage class a PVC was provisioned on.

        :param name: Name of the PVC.
        :return: Its ``spec.storageClassName``, or ``None`` if the PVC does not
            exist (HTTP 404) or names no class.
        """
        self._cluster.logger.debug('ClusterApi.get_pvc_storage_class()')
        try:
            pvc = self._cluster.v1core.read_namespaced_persistent_volume_claim(
                namespace=self._cluster.namespace, name=name
            )
            return pvc.spec.storage_class_name
        except ApiException as e:
            if e.status == 404:
                return None
            self._cluster._retry_after_api_error("read_namespaced_persistent_volume_claim", e, 'get_pvc_storage_class')
            return self.get_pvc_storage_class(name=name)

    def get_storage_class_info(self, name):
        """
        Return a StorageClass's provisioner and, for Ceph CSI, its pool.

        Used to fill the ``{pool}`` monitoring placeholder. Never raises and
        never retries: any API error (missing class, no permission) is a
        warning and an empty result, so monitoring is switched off instead of
        failing the run. Cached per class.

        :param name: StorageClass name.
        :return: ``{'provisioner', 'pool', 'kind'}`` (``kind`` is ``'rbd'``,
            ``'cephfs'`` or ``''``), or ``{}`` when the class cannot be read.
        :rtype: dict
        """
        self._cluster.logger.debug('ClusterApi.get_storage_class_info()')
        if not name:
            return {}
        if name in self._storage_class_info:
            return self._storage_class_info[name]
        info = {}
        try:
            if self._cluster.v1storage is None:
                self._cluster.v1storage = kubernetes_client.StorageV1Api(api_client=self._cluster._new_api_client())
            storage_class = self._cluster.v1storage.read_storage_class(name=name)
            pool, kind = ceph_storage.ceph_pool_of(storage_class.provisioner, storage_class.parameters)
            info = {'provisioner': storage_class.provisioner or '', 'pool': pool, 'kind': kind}
        except Exception as e:
            status = getattr(e, 'status', None)
            console.warning(f"WARN: could not read StorageClass {name} for storage monitoring "
                            f"({status if status is not None else e})")
        self._storage_class_info[name] = info
        return info

    def get_pvc_rbd_image(self, name):
        """
        Return the Ceph RBD image behind a PVC.

        Follows PVC ``spec.volumeName`` to the PV's
        ``spec.csi.volumeAttributes.imageName``. Never raises: an unbound PVC,
        a PV that is not CSI, a missing ``imageName`` (e.g. CephFS) or an API
        error give ``None``.

        :param name: PVC name in the current namespace.
        :return: Image name (``csi-vol-<uuid>``), or ``None``.
        :rtype: str or None
        """
        self._cluster.logger.debug('ClusterApi.get_pvc_rbd_image()')
        try:
            pvc = self._cluster.v1core.read_namespaced_persistent_volume_claim(namespace=self._cluster.namespace, name=name)
            volume_name = pvc.spec.volume_name
            if not volume_name:
                return None
            pv = self._cluster.v1core.read_persistent_volume(name=volume_name)
        except Exception as e:
            status = getattr(e, 'status', None)
            console.warning(f"WARN: could not read the volume of PVC {name} for storage monitoring "
                            f"({status if status is not None else e})")
            return None
        csi = pv.spec.csi if pv.spec is not None else None
        image = (csi.volume_attributes or {}).get('imageName') if csi is not None else None
        return image if ceph_storage.is_valid_image_name(image) else None

    def get_ceph_metrics_support(self, pool):
        """
        Check once per pool whether Prometheus has the pool's Ceph metrics.

        Two instant queries through the dashboard pod: does the Ceph exporter
        report the pool (``ceph_pool_metadata``), and does it keep per-image
        RBD statistics for it (``ceph_rbd_write_bytes``)? A cluster without
        Ceph metrics thereby switches the Ceph monitoring metrics off instead
        of logging them as missing. Cached per pool.

        :param pool: Ceph pool name.
        :return: ``{'pool_metrics': bool, 'volume_metrics': bool}``, or ``None``
            when Prometheus could not be asked.
        :rtype: dict or None
        """
        self._cluster.logger.debug('ClusterApi.get_ceph_metrics_support()')
        if pool in self._ceph_metrics_support:
            return self._ceph_metrics_support[pool]
        # reuses environment.yml's Prometheus access (curl in the dashboard pod)
        from bexhoma import environment
        support = None
        url = environment._prometheus_url(self._cluster)
        pod = self._cluster.components.get_dashboard_pod_name() if url else ''
        if url and pod:
            try:
                pools = environment._query_prometheus(self._cluster, pod, url, ceph_storage.promql_pool_check([pool]))
                volumes = environment._query_prometheus(self._cluster, pod, url, ceph_storage.promql_volume_check([pool]))
                support = {
                    'pool_metrics': any(series.get('metric', {}).get('name') == pool for series in pools),
                    'volume_metrics': any(series.get('metric', {}).get('pool') == pool for series in volumes),
                }
            except Exception as e:
                console.warning(f"WARN: could not check Ceph metrics of pool {pool} in Prometheus ({e})")
        self._ceph_metrics_support[pool] = support
        return support

    def get_ceph_gateway_metrics_support(self):
        """
        Check once whether Prometheus has the counters of the Ceph object gateways.

        One instant query through the dashboard pod. Never raises.

        :return: True or False, or ``None`` when Prometheus could not be asked.
        :rtype: bool or None
        """
        self._cluster.logger.debug('ClusterApi.get_ceph_gateway_metrics_support()')
        if self._ceph_gateway_support_known:
            return self._ceph_gateway_support
        from bexhoma import environment
        support = None
        url = environment._prometheus_url(self._cluster)
        pod = self._cluster.components.get_dashboard_pod_name() if url else ''
        if url and pod:
            try:
                support = bool(environment._query_prometheus(
                    self._cluster, pod, url, object_storage.PROMQL_GATEWAY_CHECK))
            except Exception as e:
                console.warning(f"WARN: could not check the metrics of the Ceph object gateways in Prometheus ({e})")
        self._ceph_gateway_support = support
        self._ceph_gateway_support_known = True
        return support

    @bounded_api_retry
    def get_pvc_labels(self, app='', component='', experiment='', configuration='', pvc=''):
        """
        Return label dicts of PVCs matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param pvc: Optional PVC name to filter by.
        :return: List of label dicts.
        """
        self._cluster.logger.debug('ClusterApi.get_pvc_labels()')
        if not app:
            app = self._cluster.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self._cluster.logger.debug('get_pvc' + label)
        try:
            api_response = self._cluster.v1core.list_namespaced_persistent_volume_claim(
                self._cluster.namespace, label_selector=label
            )
            if api_response.items:
                if pvc:
                    return [p.metadata.labels for p in api_response.items if p.metadata.name == pvc]
                else:
                    return [p.metadata.labels for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_persistent_volume_claim", e, 'get_pvc_labels')
            return self.get_pvc_labels(
                app=app, component=component, experiment=experiment,
                configuration=configuration, pvc=pvc
            )

    @bounded_api_retry
    def get_pvc_specs(self, app='', component='', experiment='', configuration='', pvc=''):
        """
        Return spec objects of PVCs matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param pvc: Optional PVC name to filter by.
        :return: List of PVC spec objects.
        """
        self._cluster.logger.debug('ClusterApi.get_pvc_specs()')
        if not app:
            app = self._cluster.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self._cluster.logger.debug('get_pvc' + label)
        try:
            api_response = self._cluster.v1core.list_namespaced_persistent_volume_claim(
                self._cluster.namespace, label_selector=label
            )
            if api_response.items:
                if pvc:
                    return [p.spec for p in api_response.items if p.metadata.name == pvc]
                else:
                    return [p.spec for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_persistent_volume_claim", e, 'get_pvc_specs')
            return self.get_pvc_specs(
                app=app, component=component, experiment=experiment,
                configuration=configuration, pvc=pvc
            )

    @bounded_api_retry
    def get_pvc_status(self, app='', component='', experiment='', configuration='', pvc=''):
        """
        Return status objects of PVCs matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param pvc: Optional PVC name to filter by.
        :return: List of PVC status objects.
        """
        self._cluster.logger.debug('ClusterApi.get_pvc_status()')
        if not app:
            app = self._cluster.appname
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        self._cluster.logger.debug('get_pvc' + label)
        try:
            api_response = self._cluster.v1core.list_namespaced_persistent_volume_claim(
                self._cluster.namespace, label_selector=label
            )
            if api_response.items:
                if pvc:
                    return [p.status for p in api_response.items if p.metadata.name == pvc]
                else:
                    return [p.status for p in api_response.items]
            else:
                return []
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_persistent_volume_claim", e, 'get_pvc_status')
            return self.get_pvc_status(
                app=app, component=component, experiment=experiment,
                configuration=configuration, pvc=pvc
            )

    # Bulk resource fetch: each method below issues exactly one API call and
    # returns the full objects (metadata, spec and status together), so that
    # callers needing many pods/PVCs/etc. can filter and read them in memory
    # instead of issuing one ``get_*``/``get_*_status`` round-trip each.
    def _build_label_selector(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> str:
        """
        Build a Kubernetes label selector string from app/component/experiment/configuration.

        :param app: ``app`` label value.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: Comma-separated label selector string.
        :rtype: str
        """
        label = 'app=' + app
        if component:
            label += ',component=' + component
        if experiment:
            label += ',experiment=' + experiment
        if configuration:
            label += ',configuration=' + configuration
        return label

    @bounded_api_retry
    def list_pods_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full Pod objects matching the given label selectors in a single API call.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1Pod`` objects.
        :rtype: list
        """
        if not app:
            app = self._cluster.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self._cluster.logger.debug(f'ClusterApi.list_pods_full({label})')
        try:
            api_response = self._cluster.v1core.list_namespaced_pod(self._cluster.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_pod for list_pods_full", e, 'list_pods_full')
            return self.list_pods_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def list_pvcs_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full PersistentVolumeClaim objects matching the given label selectors in a single API call.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1PersistentVolumeClaim`` objects.
        :rtype: list
        """
        if not app:
            app = self._cluster.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self._cluster.logger.debug(f'ClusterApi.list_pvcs_full({label})')
        try:
            api_response = self._cluster.v1core.list_namespaced_persistent_volume_claim(self._cluster.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_persistent_volume_claim for list_pvcs_full", e, 'list_pvcs_full')
            return self.list_pvcs_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def list_deployments_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full Deployment objects matching the given label selectors in a single API call.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1Deployment`` objects.
        :rtype: list
        """
        if not app:
            app = self._cluster.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self._cluster.logger.debug(f'ClusterApi.list_deployments_full({label})')
        try:
            api_response = self._cluster.v1apps.list_namespaced_deployment(self._cluster.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_deployment for list_deployments_full", e, 'list_deployments_full')
            return self.list_deployments_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def list_stateful_sets_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full StatefulSet objects matching the given label selectors in a single API call.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1StatefulSet`` objects.
        :rtype: list
        """
        if not app:
            app = self._cluster.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self._cluster.logger.debug(f'ClusterApi.list_stateful_sets_full({label})')
        try:
            api_response = self._cluster.v1apps.list_namespaced_stateful_set(self._cluster.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_stateful_set for list_stateful_sets_full", e, 'list_stateful_sets_full')
            return self.list_stateful_sets_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def list_services_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full Service objects matching the given label selectors in a single API call.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1Service`` objects.
        :rtype: list
        """
        if not app:
            app = self._cluster.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self._cluster.logger.debug(f'ClusterApi.list_services_full({label})')
        try:
            api_response = self._cluster.v1core.list_namespaced_service(self._cluster.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_service for list_services_full", e, 'list_services_full')
            return self.list_services_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def list_jobs_full(self, app: str = '', component: str = '', experiment: str = '', configuration: str = '') -> list:
        """
        Return full Job objects matching the given label selectors in a single API call.

        Each returned object already carries ``spec.completions`` and
        ``status.succeeded``/``status.conditions``, so callers can determine
        completion without a further ``read_namespaced_job_status`` call per Job.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :type app: str
        :param component: ``component`` label value.
        :type component: str
        :param experiment: ``experiment`` label value.
        :type experiment: str
        :param configuration: ``configuration`` label value.
        :type configuration: str
        :return: List of ``kubernetes.client.V1Job`` objects.
        :rtype: list
        """
        if not app:
            app = self._cluster.appname
        label = self._build_label_selector(app=app, component=component, experiment=experiment, configuration=configuration)
        self._cluster.logger.debug(f'ClusterApi.list_jobs_full({label})')
        try:
            api_response = self._cluster.v1batches.list_namespaced_job(self._cluster.namespace, label_selector=label)
            return api_response.items
        except ApiException as e:
            self._cluster._retry_after_api_error("list_namespaced_job for list_jobs_full", e, 'list_jobs_full')
            return self.list_jobs_full(app=app, component=component, experiment=experiment, configuration=configuration)

    @bounded_api_retry
    def get_stateful_set_pods(self, stateful_set=''):
        """
        Return names of Pods belonging to a given StatefulSet.

        Selects with the StatefulSet's own pod selector (``spec.selector``)
        and keeps the pods named ``<stateful_set>-<ordinal>``, in ordinal
        order. Works for StatefulSets bexhoma did not create (e.g. a Helm
        chart's ``yb-tserver``). The label ``statefulset.kubernetes.io/pod-name``
        carries the *pod's* name, so selecting it with the StatefulSet's name
        found nothing.

        :param stateful_set: Name of the StatefulSet.
        :return: List of Pod names; empty if the StatefulSet does not exist.
        """
        self._cluster.logger.debug(f'ClusterApi.get_stateful_set_pods({stateful_set})')
        if not stateful_set:
            return []
        try:
            stateful_set_object = self._cluster.v1apps.read_namespaced_stateful_set(stateful_set, self._cluster.namespace)
            match_labels = (stateful_set_object.spec.selector.match_labels or {}) if stateful_set_object.spec.selector else {}
            label = ','.join(f'{key}={value}' for key, value in sorted(match_labels.items()))
            api_response = self._cluster.v1core.list_namespaced_pod(self._cluster.namespace, label_selector=label)
        except ApiException as e:
            if e.status == 404:
                return []
            self._cluster._retry_after_api_error("list_namespaced_pod for get_stateful_set_pods", e, 'get_stateful_set_pods')
            return self.get_stateful_set_pods(stateful_set=stateful_set)
        ordinal = re.compile(re.escape(stateful_set) + r'-(\d+)$')
        pods = [(int(m.group(1)), p.metadata.name) for p in api_response.items
                for m in [ordinal.match(p.metadata.name)] if m]
        return [name for _, name in sorted(pods)]

    def pod_log(self, pod, container='', previous=False):
        """
        Return the whole log of a given Pod or container.

        Read through the API (``read_namespaced_pod_log``), with
        ``kubectl logs --tail=-1`` as fallback.

        :param pod: Name of the Pod.
        :param container: Container name within the Pod (optional).
        :param previous: Return the log of the container's previous,
            terminated instance (``--previous``) instead of the running one.
            Only that log says why a restarted container died.
        :return: The log; ``None`` if it cannot be read (Pod or container
            gone, no previous instance, or kubectl failed).
        """
        def read_log():
            kwargs = {'container': container} if container else {}
            # the raw reply, decoded here: the client would fail on a log that is not UTF-8
            return self._cluster.v1core.read_namespaced_pod_log(
                name=pod, namespace=self._cluster.namespace, previous=previous, _preload_content=False, **kwargs)

        response = self._call_api('CoreV1Api->read_namespaced_pod_log', read_log, definitive=(400, 404))
        if response is None:
            return None
        if response is not API_NOT_CALLED:
            return decode_output(response.data)
        if container:
            fullcommand = 'logs ' + pod + ' --container=' + container
        else:
            fullcommand = 'logs ' + pod
        if previous:
            fullcommand = fullcommand + ' --previous'
        fullcommand = fullcommand + ' --tail=-1'
        return self._cluster.exec.kubectl(fullcommand)

    def get_pod_restart_counts(self, pod):
        """
        Return the restart count of every regular container in a Pod.

        :param pod: Name of the Pod.
        :return: Container name to ``restartCount``; empty if the Pod is gone,
            ``None`` if the counts could not be read (unknown, not "no restarts").
        """
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return {}
        if pod_object is not POD_NOT_READ:
            statuses = (pod_object.status.container_statuses or []) if pod_object.status else []
            return {status.name: int(status.restart_count) for status in statuses
                    if status.restart_count is not None}
        names = self._cluster.exec.kubectl_result('get pods ' + pod + ' -o jsonpath="{.status.containerStatuses[*].name}"')
        counts = self._cluster.exec.kubectl_result('get pods ' + pod + ' -o jsonpath="{.status.containerStatuses[*].restartCount}"')
        if not names.ok or not counts.ok:
            if _is_not_found(names.stderr) or _is_not_found(counts.stderr):
                return {}
            # unknown, not "no restarts"
            return None
        container_names = names.stdout.split()
        container_counts = counts.stdout.split()
        if len(container_names) != len(container_counts):
            return None
        return {name: int(count) for name, count in zip(container_names, container_counts) if count.isdigit()}

    def get_terminated_containers(self, pod):
        """
        Return the regular containers of a Pod whose current instance has terminated.

        E.g. the container of a completed Job pod. The kubelet keeps only the
        last instance of a terminated container, so it has no previous
        instance whose log could be read.

        :param pod: Name of the Pod.
        :return: Set of container names; empty if the Pod is gone.
        """
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return set()
        if pod_object is not POD_NOT_READ:
            statuses = (pod_object.status.container_statuses or []) if pod_object.status else []
            return {status.name for status in statuses
                    if status.state is not None and status.state.terminated is not None}
        names = self._cluster.exec.kubectl('get pods ' + pod + ' -o jsonpath="{.status.containerStatuses[?(@.state.terminated)].name}"')
        return set(names.split()) if names else set()

    def get_pod_waiting_reasons(self, pod):
        """
        Return why containers of a Pod are waiting (e.g. ``ImagePullBackOff``).

        :param pod: Name of the Pod.
        :return: Waiting reasons of init and regular containers; empty if none wait or the Pod is gone.
        """
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return []
        if pod_object is not POD_NOT_READ:
            status = pod_object.status
            reasons = []
            for statuses in ((status.init_container_statuses, status.container_statuses) if status else ()):
                for container_status in statuses or []:
                    waiting = container_status.state.waiting if container_status.state else None
                    if waiting is not None and waiting.reason:
                        reasons.extend(waiting.reason.split())
            return reasons
        reasons = []
        for statuses in ('initContainerStatuses', 'containerStatuses'):
            output = self._cluster.exec.kubectl('get pods ' + pod + ' -o jsonpath="{.status.' + statuses + '[*].state.waiting.reason}"')
            reasons.extend(output.split() if output else [])
        return reasons

    def get_pod_unschedulable(self, pod):
        """
        Return since when and why the scheduler cannot place a Pod.

        Reads the Pod's ``PodScheduled`` condition: ``False`` with reason
        ``Unschedulable`` (e.g. "Too many pods", insufficient CPU, no node
        matches the selector).

        :param pod: Name of the Pod.
        :return: ``(since, message)`` with the condition's last transition time
            (timezone-aware) and the scheduler's message; ``None`` if the Pod is
            scheduled, gone, or could not be read.
        """
        pod_object = self._read_pod(pod)
        if pod_object is None or pod_object is POD_NOT_READ or pod_object.status is None:
            return None
        for condition in pod_object.status.conditions or []:
            if (condition.type == 'PodScheduled' and condition.status in (False, 'False')
                    and condition.reason == 'Unschedulable' and condition.last_transition_time is not None):
                return condition.last_transition_time, condition.message or ''
        return None

    def get_pod_containers(self, pod):
        """
        Return the names of all containers and init-containers in a Pod.

        :param pod: Name of the Pod.
        :return: List of container name strings (regular containers + init containers).
        """
        pod_object = self._read_pod(pod)
        if pod_object is None:
            return []
        if pod_object is not POD_NOT_READ:
            containers = [container.name for container in (pod_object.spec.containers or [])]
            init_containers = [container.name for container in (pod_object.spec.init_containers or [])]
            self._cluster.logger.debug(f"Pod {pod} has container {containers + init_containers}")
            return containers + init_containers
        fullcommand = 'get pods ' + pod + ' -o jsonpath="{.spec.containers[*].name}"'
        output = self._cluster.exec.kubectl(fullcommand)
        # kubectl() returns None when the Pod is already gone (e.g. diagnostics
        # captured after the Job was deleted); treat that as "no containers".
        containers = output.split(" ") if output else []
        fullcommand = 'get pods ' + pod + ' -o jsonpath="{.spec.initContainers[*].name}"'
        output = self._cluster.exec.kubectl(fullcommand)
        init_containers = output.split(" ") if output else []
        self._cluster.logger.debug(f"Pod {pod} has container {containers + init_containers}")
        return containers + init_containers

    def get_service_endpoints(self, service_name="bexhoma-service-monitoring-default"):
        """
        Return IP addresses of all endpoints for a named Service.

        Particularly useful for headless Services (e.g. to enumerate monitoring nodes).

        :param service_name: Name of the Service to query.
        :return: List of endpoint IP strings, or ``[]`` on error.
        """
        self._cluster.logger.debug(f"get_service_endpoints({service_name})")
        endpoints = self._call_api(
            'CoreV1Api->read_namespaced_endpoints',
            lambda: self._cluster.v1core.read_namespaced_endpoints(name=service_name, namespace=self._cluster.namespace))
        if endpoints is None:
            return []
        if endpoints is not API_NOT_CALLED:
            endpoints_list = [address.ip
                              for subset in (endpoints.subsets or [])
                              for address in (subset.addresses or [])]
            self._cluster.logger.debug(f"endpoints: {endpoints_list}")
            return endpoints_list
        endpoints_raw = self._cluster.exec.kubectl(
            "get endpoints -o jsonpath=\"{range .items[*]}{.metadata.name},"
            "{.subsets[*].addresses[*].ip}{'\\n'}{end}\""
        )
        try:
            for service_line in endpoints_raw.split("\n"):
                if service_line.startswith(service_name):
                    endpoints_string = service_line[service_line.find(",") + 1:]
                    endpoints_list = endpoints_string.split(" ")
                    self._cluster.logger.debug(f"endpoints: {endpoints_list}")
                    return endpoints_list
        except Exception as e:
            console.error("{:30s}: failure in reading endpoints of {} ({})".format("Experiment", service_name, e))
        return []
