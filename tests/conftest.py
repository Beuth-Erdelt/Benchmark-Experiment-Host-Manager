"""Make the suite independent of where and on which machine it runs.

Many tests open files such as ``contracts/contract_catalog.yml`` relative to
the repository root, so every test runs with that as the working directory.

The entry scripts take their ``-dbms`` choices from the local, git-ignored
``cluster.config``, while the tests build their expectations from the
repository's ``k8s-cluster.config``. A local file without a DBMS the
repository has (e.g. one added since it was copied) failed every test that
runs an entry script, so the suite reads the repository's file only.
``test_ddl_parameters.ClusterConfigTest`` compares the two files on its own.
"""
from pathlib import Path

import pytest

from bexhoma import system_descriptors

_REPO_ROOT = Path(__file__).resolve().parent.parent
_LOAD_DOCKERS = system_descriptors.load_dockers


def _load_repository_dockers(clusterconfig: str = 'cluster.config') -> dict:
    """:func:`system_descriptors.load_dockers`, reading ``k8s-cluster.config`` for the local file."""
    if clusterconfig == 'cluster.config':
        clusterconfig = 'k8s-cluster.config'
    return _LOAD_DOCKERS(clusterconfig)


@pytest.fixture(autouse=True)
def _run_from_repo_root(monkeypatch):
    monkeypatch.chdir(_REPO_ROOT)


@pytest.fixture(autouse=True)
def _repository_cluster_config(monkeypatch):
    monkeypatch.setattr(system_descriptors, 'load_dockers', _load_repository_dockers)
