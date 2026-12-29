"""
Jobs of a cluster object: listing, status, pods and deletion.

The loading and benchmarking jobs of the experiments, read and deleted through
the Kubernetes API. A failed API call is retried by the handler itself
(:func:`~bexhoma.cluster_calls.bounded_api_retry`, with the cluster's
:meth:`~bexhoma.clusters.Kubernetes._retry_after_api_error`).

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from kubernetes import client as kubernetes_client
from kubernetes.client.rest import ApiException

from ..cluster_calls import bounded_api_retry

if TYPE_CHECKING:
    from ..clusters import Kubernetes

__all__ = ['ClusterJobs']


class ClusterJobs:
    """Jobs of the experiments (``cluster.jobs``), through the Kubernetes API of the cluster object.

    :param cluster: The cluster object.
    """

    def __init__(self, cluster: Kubernetes) -> None:
        self._cluster = cluster

    @bounded_api_retry
    def get_jobs(self, app='', component='', experiment='', configuration='', client=''):
        """
        Return names of Jobs matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy, may be unused).
        :return: List of Job names, or ``None`` on a 404 error.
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
        if client:
            label += ',client=' + client
        self._cluster.logger.debug(f'getJobs({label})')
        try:
            api_response = self._cluster.v1batches.list_namespaced_job(self._cluster.namespace, label_selector=label)
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            if e.status != 404:
                self._cluster._retry_after_api_error("list_namespaced_job", e, 'get_jobs')
                return self.get_jobs(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )

    @bounded_api_retry
    def get_jobs_labels(self, app='', component='', experiment='', configuration='', client=''):
        """
        Return a dict mapping Job name to label dict for Jobs matching the given selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy).
        :return: Dict ``{job_name: labels_dict}``, or ``[]`` if no Jobs found.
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
        if client:
            label += ',client=' + client
        self._cluster.logger.debug('get_jobs_labels ' + label)
        job_labels = {}
        try:
            api_response = self._cluster.v1batches.list_namespaced_job(self._cluster.namespace, label_selector=label)
            if api_response.items:
                for item in api_response.items:
                    job_labels[item.metadata.name] = item.metadata.labels
                return job_labels
            else:
                return []
        except ApiException as e:
            if e.status != 404:
                self._cluster._retry_after_api_error("list_namespaced_job", e, 'get_jobs_labels')
                return self.get_jobs_labels(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )

    @bounded_api_retry
    def get_job_status(self, jobname='', app='', component='', experiment='', configuration='', client=''):
        """
        Return the completion status of a Job.

        If ``jobname`` is empty, the first Job matching the given selectors is used.
        Returns ``True`` if the completion count has been reached, ``0`` if
        in-progress or on error, ``"no job"`` if no matching Job was found.

        :param jobname: Name of the Job (optional).
        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy).
        :return: ``True``, ``0``, or ``"no job"``.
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
        if client:
            label += ',client=' + client
        self._cluster.logger.debug('getJobStatus ' + label)
        try:
            if not jobname:
                jobs = self.get_jobs(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )
                if not jobs:
                    return "no job"
                jobname = jobs[0]
            api_response = self._cluster.v1batches.read_namespaced_job_status(jobname, self._cluster.namespace)
            self._cluster.logger.debug(f"api_response.spec.completions {api_response.spec.completions}")
            self._cluster.logger.debug(f"api_response.status.succeeded {api_response.status.succeeded}")
            if (
                api_response.status.succeeded is not None
                and api_response.spec.completions <= api_response.status.succeeded
            ):
                self._cluster.logger.debug("Number of completions reached")
                return True
            if (
                api_response.status.succeeded is not None
                and api_response.status.succeeded > 0
                and api_response.status.conditions is not None
                and api_response.status.conditions
            ):
                self._cluster.logger.debug(api_response.status.conditions[0].type)
                return api_response.status.conditions[0].type == 'Complete'
            else:
                return 0
        except ApiException as e:
            if e.status != 404:
                self._cluster._retry_after_api_error("read_namespaced_job_status", e, 'get_job_status')
                return self.get_job_status(
                    jobname=jobname, app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )
            else:
                return 0

    @bounded_api_retry
    def get_job_failed(self, jobname: str) -> bool:
        """Return whether a Job has reached Kubernetes' terminal Failed condition.

        :param jobname: Name of the Job to inspect.
        :return: ``True`` only for a terminal ``Failed=True`` condition.
        :rtype: bool
        """
        try:
            response = self._cluster.v1batches.read_namespaced_job_status(
                jobname, self._cluster.namespace
            )
            conditions = getattr(response.status, 'conditions', None) or []
            return any(
                condition.type == 'Failed'
                and condition.status in (True, 'True')
                for condition in conditions
            )
        except ApiException as error:
            if error.status != 404:
                self._cluster._retry_after_api_error("read_namespaced_job_status for get_job_failed", error, 'get_job_failed')
                return self.get_job_failed(jobname)
            return False

    @bounded_api_retry
    def delete_job(self, jobname='', app='', component='', experiment='', configuration='', client=''):
        """
        Delete a Job by name or by matching label selectors.

        If ``jobname`` is empty, the first Job matching the given selectors is deleted.

        :param jobname: Name of the Job to delete (optional).
        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy).
        :return: ``True`` on success, or ``None`` if the Job was not found.
        """
        self._cluster.logger.debug('ClusterJobs.delete_job()')
        try:
            if not jobname:
                jobs = self.get_jobs(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )
                jobname = jobs[0]
            self._cluster.logger.debug(f'ClusterJobs.delete_job({jobname})')
            # The API default for Jobs is to orphan their pods (kubectl cascades, the
            # client does not): e.g. a completed cluster-init pod outlived its SUT.
            self._cluster.v1batches.delete_namespaced_job(
                jobname, self._cluster.namespace, propagation_policy='Background')
            return True
        except ApiException as e:
            if e.status != 404:
                self._cluster._retry_after_api_error("delete_namespaced_job", e, 'delete_job')
                return self.delete_job(
                    jobname=jobname, app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )

    @bounded_api_retry
    def delete_job_pods(self, jobname='', app='', component='', experiment='', configuration='', client=''):
        """
        Delete all Pods of a Job identified by name or by matching label selectors.

        If ``jobname`` is empty, all Pods matching the given selectors are deleted
        individually by recursing with their names.

        :param jobname: Pod or Job name (optional).
        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy).
        """
        self._cluster.logger.debug('ClusterJobs.delete_job_pods()')
        body = kubernetes_client.V1DeleteOptions()
        try:
            if not jobname:
                pods = self.get_job_pods(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )
                if pods:
                    for pod in pods:
                        self.delete_job_pods(
                            jobname=pod, app=app, component=component, experiment=experiment,
                            configuration=configuration, client=client
                        )
                # never go on without a name: that would delete all pods of the namespace
                return
            self._cluster.logger.debug(f'ClusterJobs.delete_job_pods({jobname})')
            self._cluster.v1core.delete_namespaced_pod(jobname, self._cluster.namespace, body=body)
        except ApiException as e:
            if e.status != 404:
                self._cluster._retry_after_api_error("delete_namespaced_pod", e, 'delete_job_pods')
                return self.delete_job_pods(
                    jobname=jobname, app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client
                )

    @bounded_api_retry
    def get_job_pods(self, app='', component='', experiment='', configuration='', client='', jobname=''):
        """
        Return names of Pods belonging to Jobs matching the given label selectors.

        :param app: ``app`` label value.  Defaults to ``self._cluster.appname``.
        :param component: ``component`` label value.
        :param experiment: ``experiment`` label value.
        :param configuration: ``configuration`` label value.
        :param client: ``client`` label value (legacy).
        :param jobname: Only the pods of this Job (``job-name`` label, set by Kubernetes).
        :return: List of Pod names, or ``None`` on a 404 error.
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
        if client:
            label += ',client=' + client
        if jobname:
            label += ',job-name=' + jobname
        self._cluster.logger.debug('getJobPods ' + label)
        try:
            api_response = self._cluster.v1core.list_namespaced_pod(self._cluster.namespace, label_selector=label)
            if api_response.items:
                return [p.metadata.name for p in api_response.items]
            else:
                return []
        except ApiException as e:
            if e.status != 404:
                self._cluster._retry_after_api_error("list_namespaced_pod for getJobPods", e, 'get_job_pods')
                return self.get_job_pods(
                    app=app, component=component, experiment=experiment,
                    configuration=configuration, client=client, jobname=jobname
                )
