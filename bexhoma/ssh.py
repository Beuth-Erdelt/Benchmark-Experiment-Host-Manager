"""
SSH key pair for a SUT: one ed25519 key pair per SUT in a Secret.

Some SUTs are driven by their benchmarker over SSH: the benchmarker runs its tools on the SUT that way.
No key is built into an image: bexhoma creates one key pair per SUT, the SUT authorizes the public
key, and the benchmarking jobs get the private key.

Templates declare where the Secret goes with a volume named :data:`SSH_VOLUME`; :func:`apply_ssh_volume`
fills in the Secret name, or removes the volume and its mounts when the SUT uses no SSH key.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

from typing import Optional

__all__ = ['SSH_VOLUME', 'SSH_COMPONENT', 'SSH_KEYS', 'build_ssh_secret', 'apply_ssh_volume']

#: Name of the pod volume that carries the SSH Secret in a template.
SSH_VOLUME = 'bexhoma-ssh'
#: ``component`` label of the Secret (cleanup selects it by this label).
SSH_COMPONENT = 'ssh'
#: Keys of the Secret: the private key (for the benchmarker) and the public key (for the SUT).
SSH_KEYS = ('id_ed25519', 'authorized_keys')


def build_ssh_secret(name: str, comment: str = 'bexhoma', labels: Optional[dict] = None) -> dict:
    """Generate an ed25519 key pair and return it as a Secret document.

    :param name: Name of the Secret.
    :param comment: Comment appended to the public key, e.g. the SUT's name.
    :param labels: Labels of the Secret.
    :return: Secret document with ``stringData`` keys :data:`SSH_KEYS`, both in OpenSSH format.
    :rtype: dict
    """
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519

    key = ed25519.Ed25519PrivateKey.generate()
    private = key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.OpenSSH,
        serialization.NoEncryption()).decode('ascii')
    public = key.public_key().public_bytes(
        serialization.Encoding.OpenSSH, serialization.PublicFormat.OpenSSH).decode('ascii')
    return {
        'apiVersion': 'v1',
        'kind': 'Secret',
        'type': 'Opaque',
        'metadata': {'name': name, 'labels': dict(labels or {})},
        'stringData': {
            'id_ed25519': private,
            'authorized_keys': f'{public} {comment}\n',
        },
    }


def apply_ssh_volume(pod_spec: dict, secret_name: Optional[str]) -> bool:
    """Point the template's SSH volume at the Secret, or remove it.

    With a ``secret_name``, every volume named :data:`SSH_VOLUME` gets ``secret.secretName``.
    Without one, those volumes are removed, together with their mounts.

    :param pod_spec: ``spec.template.spec`` of a Deployment, StatefulSet or Job.
    :param secret_name: Name of the Secret, or ``None``/``''`` when the SUT uses no SSH key.
    :return: True iff the pod spec mounts the Secret afterwards.
    :rtype: bool
    """
    volumes = pod_spec.get('volumes') or []
    ssh_volumes = [v for v in volumes if isinstance(v, dict) and v.get('name') == SSH_VOLUME]
    if not ssh_volumes:
        return False
    if secret_name:
        for v in ssh_volumes:
            if not isinstance(v.get('secret'), dict):
                v['secret'] = {}
            v['secret']['secretName'] = secret_name
        return True
    pod_spec['volumes'] = [v for v in volumes if v not in ssh_volumes]
    for key in ('containers', 'initContainers'):
        for c in pod_spec.get(key) or []:
            mounts = c.get('volumeMounts') or []
            if any(m.get('name') == SSH_VOLUME for m in mounts):
                c['volumeMounts'] = [m for m in mounts if m.get('name') != SSH_VOLUME]
    return False
