"""
Bexhoma's own S3 operations: a program that runs in the dashboard pod.

Bexhoma sends the text of this file to the dashboard pod and runs it there, because the endpoint of
a store may be reachable from pods only (:mod:`bexhoma.cluster.object_storage`). It uses boto3 and the
standard library only, and must not import bexhoma.

It reads **one line of JSON from standard input** - the request, with the keys - and prints one line
of JSON. The keys are never part of the command line, a file or the output. Fields of the request:
``op``, ``endpoint``, ``region``, ``path_style``, ``tls_verify``, ``ca`` (PEM text), ``access_key``,
``secret_key``, ``bucket``, and those of the operation:

``check``
    Put, get, list and delete one object below ``prefix``.
``read``
    The marker of ``prefix`` and whether there are other objects.
``create``
    Write the ``marker`` of ``prefix``; refused if there are objects.
``size``
    Number and bytes of the objects below ``prefix`` (without the marker).
``purge``
    Delete the objects below ``prefix``, the marker last. Only if the marker is there and carries
    ``name`` and ``pair``. Stops after ``seconds`` with ``done: false``; run it again to go on.
``markers``
    The markers one level below ``prefix``.

A failure prints ``{"ok": false, "step": ..., "error": ...}``. Every operation can be repeated.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
import json
import os
import socket
import sys
import tempfile
import time
import uuid
from urllib.parse import urlsplit

#: Same as ``bexhoma.object_storage.MARKER``.
MARKER = '.bexhoma.json'
#: S3 deletes at most this many objects per request.
DELETE_BATCH = 1000

#: Error codes of S3 that name the cause.
_STEPS = {
    'InvalidAccessKeyId': 'credentials', 'SignatureDoesNotMatch': 'credentials', 'InvalidToken': 'credentials',
    'ExpiredToken': 'credentials', 'AccessDenied': 'permission', '403': 'permission',
    'NoSuchBucket': 'bucket', 'PermanentRedirect': 'region', 'AuthorizationHeaderMalformed': 'region',
}


class Failure(Exception):
    """An operation that failed at a named step."""

    def __init__(self, step, message):
        super().__init__(message)
        self.step = step


def below(prefix):
    """Start of the keys below a prefix: ``''`` for the whole bucket, else with one slash at the end."""
    prefix = (prefix or '').strip('/')
    return prefix + '/' if prefix else ''


def objects(client, bucket, prefix):
    """Yield ``(key, size)`` of all objects below a prefix."""
    token = None
    while True:
        arguments = {'Bucket': bucket, 'Prefix': below(prefix)}
        if token:
            arguments['ContinuationToken'] = token
        page = client.list_objects_v2(**arguments)
        for entry in page.get('Contents', []):
            yield entry['Key'], entry.get('Size', 0)
        token = page.get('NextContinuationToken')
        if not page.get('IsTruncated') or not token:
            return


def read_marker(client, bucket, prefix):
    """Content of the marker of a prefix, or None if there is none."""
    try:
        body = client.get_object(Bucket=bucket, Key=below(prefix) + MARKER)['Body'].read()
    except Exception as error:
        if error_code(error) in ('NoSuchKey', '404'):
            return None
        raise
    try:
        marker = json.loads(body)
    except ValueError:
        marker = None
    if not isinstance(marker, dict):
        raise Failure('marker', f'{below(prefix)}{MARKER} was not written by bexhoma')
    return marker


def error_code(error):
    """The S3 error code of a botocore ClientError, else ''."""
    return str(((getattr(error, 'response', None) or {}).get('Error') or {}).get('Code', ''))


def op_check(client, request):
    """Put, get, list and delete one object."""
    bucket = request['bucket']
    key = below(request.get('prefix')) + f'.bexhoma-check-{uuid.uuid4().hex}'
    content = uuid.uuid4().hex.encode('ascii')
    step = 'put'
    try:
        client.put_object(Bucket=bucket, Key=key, Body=content)
        step = 'get'
        if client.get_object(Bucket=bucket, Key=key)['Body'].read() != content:
            raise Failure('get', 'the object read differs from the object written')
        step = 'list'
        page = client.list_objects_v2(Bucket=bucket, Prefix=key)
        if key not in [entry['Key'] for entry in page.get('Contents', [])]:
            raise Failure('list', 'the object written is not listed')
        step = 'delete'
        client.delete_object(Bucket=bucket, Key=key)
    except Failure:
        raise
    except Exception as error:
        raise Failure(step_of(error) or step, f'{step}: {error}') from error
    return {}


def op_read(client, request):
    """Marker of the prefix, and whether it holds other objects."""
    marker = read_marker(client, request['bucket'], request['prefix'])
    marker_key = below(request['prefix']) + MARKER
    other = any(key != marker_key for key, _ in objects(client, request['bucket'], request['prefix']))
    return {'marker': marker, 'objects': other}


def op_create(client, request):
    """Write the marker of an empty prefix."""
    require_prefix(request)
    found = op_read(client, request)
    if found['marker'] == request['marker']:
        return {}   # repeated after an interrupted connection
    if found['marker'] or found['objects']:
        raise Failure('create', f"{below(request['prefix'])} is not empty")
    client.put_object(Bucket=request['bucket'], Key=below(request['prefix']) + MARKER,
                      Body=json.dumps(request['marker']).encode('utf-8'))
    return {}


def op_size(client, request):
    """Number and bytes of the objects below the prefix."""
    marker_key = below(request.get('prefix')) + MARKER
    sizes = [size for key, size in objects(client, request['bucket'], request.get('prefix')) if key != marker_key]
    return {'objects': len(sizes), 'bytes': sum(sizes)}


def op_markers(client, request):
    """Markers one level below the prefix."""
    markers = []
    token = None
    while True:
        arguments = {'Bucket': request['bucket'], 'Prefix': below(request['prefix']), 'Delimiter': '/'}
        if token:
            arguments['ContinuationToken'] = token
        page = client.list_objects_v2(**arguments)
        for entry in page.get('CommonPrefixes', []):
            try:
                marker = read_marker(client, request['bucket'], entry['Prefix'])
            except Failure:
                continue
            if marker:
                markers.append(marker)
        token = page.get('NextContinuationToken')
        if not page.get('IsTruncated') or not token:
            return {'markers': markers}


def require_prefix(request):
    """Refuse the empty prefix: it is the whole bucket."""
    if not below(request.get('prefix')):
        raise Failure('prefix', 'refused without a prefix')


def op_purge(client, request):
    """Delete the objects below the prefix, if its marker names this pair; the marker last."""
    require_prefix(request)
    if not request.get('pair') or not request.get('name'):
        raise Failure('purge', 'refused without name and pair')
    bucket, prefix = request['bucket'], request['prefix']
    marker_key = below(prefix) + MARKER
    marker = read_marker(client, bucket, prefix)
    if marker is None:
        if any(True for _ in objects(client, bucket, prefix)):
            raise Failure('purge', f'refused: {below(prefix)} has objects, but no marker of bexhoma')
        return {'done': True, 'deleted': 0}
    if marker.get('pair') != request['pair'] or marker.get('name') != request['name']:
        raise Failure('purge', f'refused: the marker of {below(prefix)} names another pair')
    end = time.monotonic() + float(request.get('seconds', 60))
    deleted = 0
    batch = []

    def delete(keys):
        answer = client.delete_objects(
            Bucket=bucket, Delete={'Objects': [{'Key': key} for key in keys], 'Quiet': True})
        errors = answer.get('Errors') or []
        if errors:
            raise Failure('purge', f"{len(errors)} objects not deleted, first: {errors[0].get('Code')}")
        return len(keys)

    for key, _ in objects(client, bucket, prefix):
        if key == marker_key:
            continue
        batch.append(key)
        if len(batch) == DELETE_BATCH:
            deleted += delete(batch)
            batch = []
            if time.monotonic() > end:
                return {'done': False, 'deleted': deleted}
    if batch:
        deleted += delete(batch)
    abort_uploads(client, bucket, prefix)
    client.delete_object(Bucket=bucket, Key=marker_key)
    return {'done': True, 'deleted': deleted}


def abort_uploads(client, bucket, prefix):
    """Abort unfinished multipart uploads below the prefix: they are not listed, but take space."""
    try:
        for upload in client.list_multipart_uploads(Bucket=bucket, Prefix=below(prefix)).get('Uploads', []):
            client.abort_multipart_upload(Bucket=bucket, Key=upload['Key'], UploadId=upload['UploadId'])
    except Exception as error:
        # not every store lists uploads; the objects are gone either way
        if not error_code(error):
            raise


OPERATIONS = {'check': op_check, 'read': op_read, 'create': op_create, 'size': op_size, 'purge': op_purge,
              'markers': op_markers}


def step_of(error):
    """The step an error of boto3 belongs to, or '' if it does not say."""
    name = type(error).__name__
    if name in ('EndpointConnectionError', 'ConnectTimeoutError', 'ReadTimeoutError', 'ConnectionClosedError',
                'ConnectionError', 'ProxyConnectionError'):
        return 'connection'
    if name == 'SSLError':
        return 'TLS'
    return _STEPS.get(error_code(error), '')


def make_client(request, ca_file):
    """The boto3 client of a request.

    :param ca_file: Path of the CA certificate, or None.
    """
    try:
        import boto3
        from botocore.config import Config
    except ImportError as error:
        raise Failure('boto3', 'boto3 is not installed') from error
    host = urlsplit(request['endpoint'])
    try:
        socket.getaddrinfo(host.hostname, host.port or (443 if host.scheme == 'https' else 80))
    except OSError as error:
        raise Failure('name resolution', f'{host.hostname}: {error}') from error
    verify = ca_file or True
    if not request.get('tls_verify', True):
        verify = False
    return boto3.client(
        's3', endpoint_url=request['endpoint'], region_name=request.get('region') or 'us-east-1',
        aws_access_key_id=request['access_key'], aws_secret_access_key=request['secret_key'], verify=verify,
        config=Config(signature_version='s3v4', connect_timeout=10, read_timeout=60,
                      retries={'max_attempts': 3, 'mode': 'standard'},
                      s3={'addressing_style': 'path' if request.get('path_style', True) else 'virtual'}))


def run(request, client=None):
    """Run a request and return the answer; never raises, and never repeats a key.

    :param request: The request.
    :param client: S3 client, for tests.
    """
    ca_file = None
    try:
        operation = OPERATIONS.get(request.get('op'))
        if operation is None:
            raise Failure('request', f"unknown operation {request.get('op')!r}")
        if request.get('ca'):
            handle, ca_file = tempfile.mkstemp(suffix='.crt')
            with os.fdopen(handle, 'w') as file:
                file.write(request['ca'])
        answer = {'ok': True, **operation(client or make_client(request, ca_file), request)}
    except Failure as error:
        answer = {'ok': False, 'step': error.step, 'error': str(error)}
    except Exception as error:
        answer = {'ok': False, 'step': step_of(error) or str(request.get('op')),
                  'error': f'{type(error).__name__}: {error}'}
    finally:
        if ca_file:
            os.unlink(ca_file)
    if not answer['ok']:
        for key in ('access_key', 'secret_key'):
            if request.get(key):
                answer['error'] = answer['error'].replace(request[key], '***')
    return answer


def main():
    """Read the request from standard input and print the answer."""
    # one line, not until the end of input: an exec through the Kubernetes API cannot close it
    try:
        request = json.loads(sys.stdin.readline())
    except ValueError:
        print(json.dumps({'ok': False, 'step': 'request', 'error': 'the request is not JSON'}))
        return
    print(json.dumps(run(request)))


if __name__ == '__main__':
    main()
