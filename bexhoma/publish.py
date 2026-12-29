"""
A cleaned copy of a result folder, ready to be published (``bexhoma publish -e <code>``, #1131).

A result folder holds more than results: names and addresses of the nodes, the namespace, user names and passwords,
paths of the local user and caches. :func:`publish_result_folder` never changes the folder. It

1. refuses an experiment with a DBMS whose results are kept internal (``'publish_results': False`` in its docker
   entry of ``cluster.config``),
2. collects the identifiers from the folder and its environment (:func:`collect_identifiers`),
3. copies the folder without pod describes and caches, and replaces the identifiers in every text file and file
   name by pseudonyms: every node keeps its own (``node-1``, ``node-2``, ...), so results stay comparable,
4. scans the copy for every identifier, private keys and addresses (:func:`verify_folder`); a find aborts, and
   nothing is written,
5. writes ``PUBLISHING.md`` and the RO-Crate of the copy (``ro-crate-metadata.json``, CC BY 4.0) into the copy,
   the copy and a zip of it, and, outside the copy, the mapping from pseudonyms to the real names for the author.
   A crate of the original folder (``-ex rocrate``) is not copied.

Hardware facts (CPU, cores, memory, kernel), images and versions stay: they are results.

Authors: Patrick K. Erdelt
Copyright (C) 2026 Patrick K. Erdelt
SPDX-License-Identifier: AGPL-3.0-or-later
See LICENSE for details.
"""
from __future__ import annotations

import datetime
import ipaddress
import json
import os
import re
import shutil
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

import yaml

from .export import rocrate
from .literal_files import read_config_file

__all__ = [
    'PublishError', 'PublishRefused', 'Identifiers', 'PublishResult',
    'DROPPED_SUFFIXES', 'unpublishable_dockers', 'collect_identifiers', 'clean_text', 'verify_folder',
    'publish_result_folder',
]

#: Files left out of the copy: pod describes (node details, addresses, events), pickles and the parsed copies of
#: the logs (caches the evaluation rebuilds from the logs).
DROPPED_SUFFIXES = ('.describe.log', '.pickle', '.df.parquet')
#: Name of the description written into the copy.
PUBLISHING_FILE = 'PUBLISHING.md'
#: Placeholders.
PASSWORD = '<password>'
HOME = '<home>'
RESULTFOLDER = '<resultfolder>'
REDACTED = '<redacted>'
#: Namespaces and node names too common to be replaced wherever they occur; they are replaced in their contexts only.
COMMON_WORDS = frozenset({
    'default', 'test', 'tests', 'bench', 'benchmark', 'benchmarks', 'bexhoma', 'dev', 'prod', 'kube-system',
    'local', 'localhost', 'node', 'master', 'worker', 'data', 'database', 'public', 'monitor', 'monitoring',
    'prometheus', 'cert-manager', 'ingress-nginx', 'kube-node-lease',
})
#: Address ranges that are always replaced, wherever they occur.
_PRIVATE_NETWORKS = tuple(ipaddress.ip_network(n) for n in (
    '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '100.64.0.0/10'))
_KEEP_ADDRESSES = frozenset({'0.0.0.0', '127.0.0.1', '255.255.255.255'})
#: Start of a value: an escape such as ``%22`` (the URL-encoded queries of the metrics logs) counts as a separator.
_ESCAPED = r'(?<=%[0-9A-Fa-f]{2})'
_ADDRESS_START = r'(?:' + _ESCAPED + r'|(?<![\w.]))'

_IPV4 = re.compile(_ADDRESS_START + r'((?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3})(?![\w.])')
#: Addresses named as such: describes, node status, kubectl output.
_ADDRESS_CONTEXT = re.compile(
    r'(?:\bIPs?:\s+|\bIP:\s+|InternalIP\S*\s+|hostIPs?\S*\s+|podIPs?\S*\s+|\bNode:\s+[\w.-]+/)'
    r'((?:\d{1,3}\.){3}\d{1,3})')
_SVC_NAMESPACE = re.compile(r'\.([a-z0-9][a-z0-9-]*)\.svc\b')
_NAMESPACE_CONTEXT = re.compile(
    r'''(?:\bNamespace:\s+|\bnamespace:\s*['"]?|\bnamespace=['"]|--namespace[= ]|\s-n\s+)([a-z0-9][a-z0-9-]*)''')
_NODE_CONTEXT = re.compile(
    r'''(?:\bNode:\s+|\bnodeName:\s*['"]?|kubernetes\.io/hostname[=:]\s*['"]?|['"]node['"]\s*:\s*['"])'''
    r'''([a-z0-9][a-z0-9.-]*[a-z0-9])''')
#: Shorter names of buckets and prefixes are words that occur anywhere; they are only replaced on request (``-rd``).
MIN_BUCKET_TERM = 6
#: What the name of a variable with a password or a key contains.
_PASSWORD_NAME = r'[A-Z0-9_]*(?:PASSWORD|SECRET|ACCESS_KEY)[A-Z0-9_]*'
#: A value set for a variable named like a password: env of manifests and job describes, lines of the logs.
#: Not the reference to a Secret in the describe of a pod (``<set to the key ... in secret ...>``).
_PASSWORD_ASSIGNMENT = re.compile(
    r'''\b(''' + _PASSWORD_NAME + r'''['"]?[ \t]*[:=][ \t]*)(['"]?)(?!<set to the key )([^\s'",;}\]]+)''')
#: The env entry of a manifest: name and value on one line or on two.
_PASSWORD_ENV = re.compile(
    r'''(name:\s*['"]?''' + _PASSWORD_NAME + r'''['"]?\s*,?\s*(?:\r?\n\s*)?value:[ \t]*)(['"]?)([^'"\s},]+)''')
_PASSWORD_URL = re.compile(r'''([?&;]password=)([^&;\s'"]+)''', re.IGNORECASE)
#: The second entry of ``'auth': [user, password]`` of a connection, in JSON or as a Python literal.
_PASSWORD_AUTH = re.compile(r'''(['"]auth['"]\s*:\s*\[\s*(['"])[^'"]*\2\s*,\s*)(['"])([^'"]+)\3''')
# -{5}, not the dashes spelled out: tests/test_ssh_secret.py refuses that marker in bexhoma/
_PRIVATE_KEY = re.compile(r'-{5}BEGIN [A-Z ]*PRIVATE KEY-{5}')


class PublishError(Exception):
    """The copy could not be made or did not pass the verification; nothing was written."""


class PublishRefused(PublishError):
    """The experiment uses a DBMS whose results are kept internal."""


@dataclass
class Identifiers:
    """Everything that must not leave the cluster, collected from a result folder and its environment."""

    namespaces: set = field(default_factory=set)
    nodes: set = field(default_factory=set)
    addresses: set = field(default_factory=set)
    paths: dict = field(default_factory=dict)       # path -> placeholder
    terms: set = field(default_factory=set)

    def mapping(self) -> dict:
        """Pseudonym -> real name, for the author; deterministic for the same identifiers."""
        result = {}
        result.update(_numbered(self.namespaces, 'namespace'))
        result.update(_numbered(self.nodes, 'node'))
        result.update(_numbered(self.addresses, 'ip', key=_address_key))
        return {pseudonym: real for real, pseudonym in result.items()}


@dataclass
class PublishResult:
    """What :func:`publish_result_folder` wrote and did."""

    folder: str
    zip_file: Optional[str]
    mapping_file: str
    dropped: dict
    replaced: dict
    warnings: list


def _natural_key(name: str):
    return [int(part) if part.isdigit() else part for part in re.split(r'(\d+)', name)]


def _address_key(address: str):
    return tuple(int(part) for part in address.split('.'))


def _numbered(values: Iterable[str], prefix: str, key=_natural_key) -> dict:
    """Real name -> pseudonym; a single namespace is just ``namespace``."""
    values = sorted(set(values), key=key)
    if prefix == 'namespace' and len(values) == 1:
        return {values[0]: 'namespace'}
    return {value: f'{prefix}-{i}' for i, value in enumerate(values, 1)}


def _is_private(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    return any(ip in network for network in _PRIVATE_NETWORKS)


def _read_text(path: str) -> Optional[str]:
    """The content of a text file, or None for a binary file."""
    with open(path, 'rb') as f:
        raw = f.read()
    if b'\0' in raw[:8192]:
        return None
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        return None


def _files(folder: str):
    """Relative paths of all files below ``folder``, sorted."""
    for root, _dirs, files in os.walk(folder):
        for name in sorted(files):
            yield os.path.relpath(os.path.join(root, name), folder).replace(os.sep, '/')


def _dropped(relpath: str) -> bool:
    return relpath.endswith(DROPPED_SUFFIXES)


def _connections(folder: str) -> list:
    path = os.path.join(folder, 'connections.config')
    if not os.path.isfile(path):
        return []
    connections = read_config_file(path)
    return [c for c in connections if isinstance(c, dict)] if isinstance(connections, list) else []


def unpublishable_dockers(folder: str, dockers: dict) -> list:
    """The DBMS of the experiment whose results are kept internal (``'publish_results': False``), sorted."""
    used = {c.get('docker') for c in _connections(folder)}
    return sorted(d for d in used if d and (dockers.get(d) or {}).get('publish_results', True) is False)


def _kubeconfig_terms(kubeconfig: Optional[str]) -> set:
    """Host names and addresses of the API servers, and the names of clusters, contexts and users."""
    path = kubeconfig or os.environ.get('KUBECONFIG', '').split(os.pathsep)[0] or os.path.expanduser('~/.kube/config')
    try:
        with open(path, encoding='utf-8') as f:
            config = yaml.safe_load(f) or {}
    except (OSError, yaml.YAMLError):
        return set()
    terms = set()
    for item in config.get('clusters') or []:
        server = ((item or {}).get('cluster') or {}).get('server', '')
        host = re.sub(r'^\w+://', '', server).split('/')[0].rsplit(':', 1)[0]
        if host and host not in ('localhost', '127.0.0.1'):
            terms.add(host)
    for key in ('clusters', 'contexts', 'users'):
        for item in config.get(key) or []:
            name = (item or {}).get('name')
            if name:
                terms.add(name)
    return terms


def _environment_identifiers(folder: str, ids: Identifiers) -> None:
    """Context, namespace and all node names of ``environment.yml``."""
    path = os.path.join(folder, 'environment.yml')
    if not os.path.isfile(path):
        return
    try:
        with open(path, encoding='utf-8') as f:
            environment = yaml.safe_load(f) or {}
    except yaml.YAMLError:
        return
    cluster = environment.get('cluster') or {}
    if cluster.get('namespace'):
        ids.namespaces.add(str(cluster['namespace']))
    if cluster.get('context'):
        ids.terms.add(str(cluster['context']))
    # every list of nodes (nodes, excluded_nodes, ...): the names of its entries
    for key, entries in environment.items():
        if 'node' in str(key).lower() and isinstance(entries, list):
            ids.nodes.update(str(e['name']) for e in entries if isinstance(e, dict) and e.get('name'))


def _sibling_pattern(nodes: Iterable[str]) -> Optional[re.Pattern]:
    """
    Regex of other names that follow the naming scheme of the known nodes.

    ``cl-worker17`` gives the scheme ``cl-<letters><digits>``, which also finds ``cl-master1``: nodes that ran nothing
    of the experiment but are named in its environment. Only schemes with a prefix ending in ``-`` of at least two
    characters count, so that a plain name such as ``minikube`` does not turn into a pattern.
    """
    families = set()
    for node in nodes:
        match = re.fullmatch(r'([a-z0-9]{2,}-)[a-z]*\d+', node.lower())
        if match:
            families.add(match.group(1))
    if not families:
        return None
    return re.compile(_WHOLE_START + '((?:' + '|'.join(re.escape(f) for f in sorted(families)) + r')[a-z]*\d+)'
                      + _WHOLE_END)


def _object_storage_terms(record: dict) -> set:
    """Endpoint host, bucket and prefix of a connection's object store, unless too short or common to replace."""
    terms = {str(record.get('endpoint') or '').rsplit(':', 1)[0], str(record.get('bucket') or ''),
             str(record.get('prefix') or '')}
    return {t for t in terms if len(t) >= MIN_BUCKET_TERM and t.lower() not in COMMON_WORDS}


def collect_identifiers(folder: str, namespaces: Iterable[str] = (), contexts: Iterable[str] = (),
                        extra_terms: Iterable[str] = (), kubeconfig: Optional[str] = None,
                        home: Optional[str] = None, resultfolder: Optional[str] = None) -> Identifiers:
    """
    Collect the identifiers of a result folder and its environment.

    :param folder: The result folder of the experiment.
    :param namespaces: Namespaces known from ``cluster.config``.
    :param contexts: Names of the contexts of ``cluster.config``.
    :param extra_terms: Further terms to redact (``-rd``).
    :param kubeconfig: Path of the kubeconfig; default ``$KUBECONFIG`` or ``~/.kube/config``.
    :param home: Home folder of the local user; default the current user's.
    :param resultfolder: Path of the local result folder (parent of ``folder``); default its parent.
    """
    ids = Identifiers()
    ids.namespaces.update(n for n in namespaces if n)
    ids.terms.update(t for t in contexts if t)
    ids.terms.update(t for t in extra_terms if t)
    ids.terms.update(_kubeconfig_terms(kubeconfig))
    _environment_identifiers(folder, ids)
    for connection in _connections(folder):
        node = (connection.get('hostsystem') or {}).get('node')
        if node:
            ids.nodes.add(str(node))
        ids.terms.update(_object_storage_terms(connection.get('object_storage') or {}))
    siblings = _sibling_pattern(ids.nodes)
    for relpath in _files(folder):
        text = _read_text(os.path.join(folder, relpath))
        if text is None:
            continue
        if siblings:
            ids.nodes.update(siblings.findall(text))
        ids.namespaces.update(_SVC_NAMESPACE.findall(text))
        if relpath.endswith('.describe.log') or relpath.endswith('.describe.job.log'):
            ids.namespaces.update(m for m in _NAMESPACE_CONTEXT.findall(text))
        ids.nodes.update(_NODE_CONTEXT.findall(text))
        ids.addresses.update(_ADDRESS_CONTEXT.findall(text))
        ids.addresses.update(a for a in _IPV4.findall(text) if _is_private(a))
    ids.namespaces -= {'default', 'kube-system', 'kube-public'}
    ids.nodes = {n for n in ids.nodes if not re.fullmatch(r'[\d.]+', n)}
    ids.addresses -= _KEEP_ADDRESSES
    # a name that is a node or the namespace gets its pseudonym, not <redacted>
    lowered = {n.lower() for n in ids.nodes | ids.namespaces}
    ids.terms = {t for t in ids.terms if t.lower() not in lowered}
    home = home if home is not None else os.path.expanduser('~')
    resultfolder = resultfolder if resultfolder is not None else os.path.dirname(os.path.abspath(folder))
    for path, placeholder in ((resultfolder, RESULTFOLDER), (home, HOME)):
        if path and len(path) > 3:
            for variant in {path, path.replace('\\', '/'), path.replace('/', '\\'), path.replace('\\', '\\\\')}:
                ids.paths[variant] = placeholder
            if re.match(r'^[A-Za-z]:', path):
                ids.paths[path[2:].replace('\\', '/')] = placeholder
    # longer terms first, so that a host name is replaced before a shorter term inside it
    ids.terms = {t for t in ids.terms if len(t) >= 3}
    return ids


#: What precedes a namespace or a node name where it is named as such.
_NAMESPACE_PREFIX = (r'''(?:\.(?=[a-z0-9-]+\.svc\b)|\bNamespace:\s+|\bnamespace:\s*['"]?|\bnamespace=['"]'''
                     r'''|--namespace[= ]|\s-n\s+)''')
_NODE_PREFIX = r'''(?:\bNode:\s+|\bnodeName:\s*['"]?|kubernetes\.io/hostname[=:]\s*['"]?|['"]node['"]\s*:\s*['"])'''
#: A name as a whole, not part of a longer name (``node-1`` is not in ``node-12``, nor in ``node-1-data``).
#: A whole name: not inside a longer word; a hyphen separates (``sut-PostgreSQL-cl-worker11.yml``).
_WHOLE_START = r'(?:' + _ESCAPED + r'|(?<![A-Za-z0-9_]))'
_WHOLE_END = r'(?![A-Za-z0-9_])'


def _alternation(values: Iterable[str]) -> str:
    """Regex alternation of the values, longest first, so that no value matches inside a longer one."""
    return '|'.join(re.escape(v) for v in sorted(set(values), key=len, reverse=True))


def _rule(kind: str, pattern: str, lookup: dict, flags: int = 0, group: int = 0, fold: bool = False):
    """One rule: ``pattern`` finds the values, ``lookup`` gives their replacement; ``group`` holds the value."""
    compiled = re.compile(pattern, flags)

    def replace(match):
        value = match.group(group)
        new = lookup[value.lower() if fold else value]
        if group == 0:
            return new
        start, end = match.span(group)
        return match.group(0)[:start - match.start(0)] + new + match.group(0)[end - match.start(0):]
    return kind, compiled, replace


def _replacements(ids: Identifiers) -> list:
    """(kind, compiled pattern, replacement function) in the order they are applied; one pattern per kind."""
    pseudonyms = {real: pseudonym for pseudonym, real in ids.mapping().items()}
    rules = []
    if ids.terms:
        rules.append(_rule('terms', _alternation(ids.terms), {t.lower(): REDACTED for t in ids.terms},
                           re.IGNORECASE, fold=True))
    if ids.paths:
        rules.append(_rule('paths', _alternation(ids.paths), {p.lower(): v for p, v in ids.paths.items()},
                           re.IGNORECASE, fold=True))
    for kind, values, prefix in (('nodes', ids.nodes, _NODE_PREFIX), ('namespaces', ids.namespaces, _NAMESPACE_PREFIX)):
        distinctive = {v for v in values if v.lower() not in COMMON_WORDS}
        common = set(values) - distinctive
        if distinctive:
            rules.append(_rule(kind, _WHOLE_START + '(' + _alternation(distinctive) + ')' + _WHOLE_END,
                               pseudonyms, group=1))
        if common:
            # too common to be replaced wherever they occur: only where they name a node or the namespace
            rules.append(_rule(kind, prefix + r'(' + _alternation(common) + r')(?![A-Za-z0-9-])', pseudonyms, group=1))
    if ids.addresses:
        rules.append(_rule('addresses', _ADDRESS_START + r'(' + _alternation(ids.addresses) + r')(?![\w.]*\d)',
                           pseudonyms, group=1))
    return rules


def _clean_passwords(text: str, counts: dict) -> str:
    def blank(match, group):
        if match.group(group) in ('', PASSWORD):
            return match.group(0)
        counts['passwords'] = counts.get('passwords', 0) + 1
        start, end = match.span(group)
        offset = match.start(0)
        whole = match.group(0)
        return whole[:start - offset] + PASSWORD + whole[end - offset:]
    text = _PASSWORD_AUTH.sub(lambda m: blank(m, 4), text)
    text = _PASSWORD_ENV.sub(lambda m: blank(m, 3), text)
    text = _PASSWORD_ASSIGNMENT.sub(lambda m: blank(m, 3), text)
    text = _PASSWORD_URL.sub(lambda m: blank(m, 2), text)
    return text


def clean_text(text: str, rules: list, counts: dict) -> str:
    """Apply the replacements and blank the passwords; ``counts`` gets the number of replacements per kind."""
    for kind, pattern, replacement in rules:
        text, n = pattern.subn(replacement, text)
        if n:
            counts[kind] = counts.get(kind, 0) + n
    return _clean_passwords(text, counts)


def _leftover_passwords(text: str) -> list:
    found = []
    for pattern, group in ((_PASSWORD_AUTH, 4), (_PASSWORD_ENV, 3), (_PASSWORD_ASSIGNMENT, 3), (_PASSWORD_URL, 2)):
        found += [m.group(group) for m in pattern.finditer(text) if m.group(group) not in ('', PASSWORD)]
    return found


def _checks(ids: Identifiers) -> list:
    """(label, compiled pattern) of every identifier, for :func:`verify_folder`."""
    checks = []
    if ids.terms:
        checks.append(('term', re.compile(_alternation(ids.terms), re.IGNORECASE)))
    if ids.paths:
        checks.append(('path', re.compile(_alternation(ids.paths), re.IGNORECASE)))
    for kind, values in (('node', ids.nodes), ('namespace', ids.namespaces)):
        distinctive = {v for v in values if v.lower() not in COMMON_WORDS}
        # stricter than the replacement: a long name anywhere, also inside a longer word
        anywhere = {v for v in distinctive if len(v) >= 5}
        if anywhere:
            checks.append((kind, re.compile(_alternation(anywhere), re.IGNORECASE)))
        if distinctive - anywhere:
            checks.append((kind, re.compile(_WHOLE_START + '(?:' + _alternation(distinctive - anywhere) + ')'
                                            + _WHOLE_END)))
    if ids.addresses:
        checks.append(('address', re.compile(_ADDRESS_START + r'(?:' + _alternation(ids.addresses) + r')(?![\w.]*\d)')))
    return checks


def _verify_file(folder: str, relpath: str, checks: list, problems: list, warnings: list) -> None:
    """Scan one file of a cleaned copy; appends to ``problems`` and ``warnings``."""
    path = os.path.join(folder, relpath)
    if _dropped(relpath):
        problems.append(f'{relpath}: should have been left out')
    text = _read_text(path)
    if text is None:
        with open(path, 'rb') as f:
            text = f.read().decode('latin-1')
    for label, pattern in checks:
        match = pattern.search(text) or pattern.search(relpath)
        if match:
            problems.append(f'{relpath}: {label} {match.group(0)!r}')
    if _PRIVATE_KEY.search(text):
        problems.append(f'{relpath}: private key')
    for address in _IPV4.findall(text):
        if address in _KEEP_ADDRESSES:
            continue
        if _is_private(address):
            problems.append(f'{relpath}: private address {address}')
        elif relpath.endswith(('.log', '.yml', '.yaml', '.json', '.config')):
            warnings.append(f'{relpath}: {address}')
    if _leftover_passwords(text):
        problems.append(f'{relpath}: password')


def verify_folder(folder: str, ids: Identifiers) -> tuple:
    """
    Scan a cleaned copy: every identifier, passwords, private keys and private addresses.

    :return: (problems, warnings): a problem aborts the publication; a warning names an address outside the
             private ranges that may also be a version number, to be checked by hand.
    """
    problems: list = []
    warnings: list = []
    checks = _checks(ids)
    for relpath in _files(folder):
        _verify_file(folder, relpath, checks, problems, warnings)
    return problems, sorted(set(warnings))


def _workload(folder: str) -> dict:
    """The workload of the experiment (``queries.config``) for the crate; empty if there is none."""
    path = os.path.join(folder, 'queries.config')
    if not os.path.isfile(path):
        return {}
    try:
        workload = read_config_file(path)
    except (OSError, ValueError, SyntaxError):
        return {}
    return workload if isinstance(workload, dict) else {}


def _write_crate(staging: str, code: str, ids: Identifiers) -> None:
    """
    Write the RO-Crate of the cleaned copy (D4 of ``dev/plan-summary-export.md``), after ``PUBLISHING.md``, so
    that it lists it. Built from the cleaned files, so sizes, hashes and names are those of the copy; checked like
    the other files. No status of the run: ``bexhoma publish`` builds no summary.
    """
    crate = rocrate.build_crate(Path(staging), code, _workload(staging), None, published=True)
    rocrate.write_crate(Path(staging), crate)
    problems: list = []
    _verify_file(staging, rocrate.METADATA_FILE, _checks(ids), problems, [])
    if problems:
        raise PublishError('the RO-Crate of the cleaned copy still contains identifiers:\n  '
                           + '\n  '.join(problems[:50]))


def _publishing_md(code: str, version: str, dropped: dict, replaced: dict, warnings: list) -> str:
    lines = [
        f'# Result folder {code}, cleaned for publication',
        '',
        f'Made with `bexhoma publish` of Bexhoma {version} on {datetime.date.today().isoformat()}.',
        'The original result folder is unchanged; this copy differs from it as follows.',
        '',
        '## Left out',
        '',
        '| Files | Number |',
        '|---|---|',
    ]
    lines += [f'| `*{suffix}` | {n} |' for suffix, n in sorted(dropped.items())] or ['| none | 0 |']
    lines += [
        '',
        'Pod describes name the nodes with their addresses and labels; pickles and `*.df.parquet` are caches that the',
        'evaluation rebuilds from the logs.',
        '',
        '## Replaced',
        '',
        '| What | By | Number |',
        '|---|---|---|',
    ]
    by = {
        'nodes': '`node-1`, `node-2`, ... (each node keeps its own pseudonym)',
        'namespaces': '`namespace`',
        'addresses': '`ip-1`, `ip-2`, ...',
        'passwords': f'`{PASSWORD}`',
        'paths': f'`{HOME}`, `{RESULTFOLDER}`',
        'terms': f'`{REDACTED}` (names of the cluster, its API servers and contexts, and given terms)',
    }
    lines += [f'| {kind} | {by[kind]} | {replaced.get(kind, 0)} |' for kind in by]
    lines += [
        '',
        'Hardware facts (CPU, cores, memory, kernel), images and versions are kept: they are results.',
        '',
        '## RO-Crate',
        '',
        f'`{rocrate.METADATA_FILE}` describes this copy: every file with size, format and SHA-256, and the run with',
        'its software, inputs, results and container images. The result data is under CC BY 4.0. A crate of the',
        'original folder (`-ex rocrate`) is not copied: it describes the folder before cleaning.',
    ]
    if warnings:
        lines += ['', '## Checked by hand', '',
                  'Numbers that look like public addresses; they may also be version numbers:', '']
        lines += [f'* {w}' for w in warnings]
    return '\n'.join(lines) + '\n'


def publish_result_folder(folder: str, output: str, dockers: dict, ids: Identifiers, version: str = '',
                          make_zip: bool = True, overwrite: bool = False) -> PublishResult:
    """
    Write a cleaned copy of a result folder to ``output/<code>``, a zip of it and the mapping of the pseudonyms.

    :param folder: The result folder of the experiment; never changed.
    :param output: Folder to write to; gets ``<code>/``, ``<code>.zip`` and ``<code>.mapping.json``.
    :param dockers: The ``dockers`` section of ``cluster.config`` (for ``publish_results``).
    :param ids: The identifiers, from :func:`collect_identifiers`.
    :param version: Version of Bexhoma, for ``PUBLISHING.md``.
    :param make_zip: Also write ``<code>.zip``.
    :param overwrite: Replace an existing copy.
    :raises PublishRefused: The experiment uses a DBMS whose results are kept internal.
    :raises PublishError: The copy exists already, or did not pass the verification.
    """
    folder = os.path.abspath(folder)
    code = os.path.basename(folder.rstrip('/\\'))
    refused = unpublishable_dockers(folder, dockers)
    if refused:
        raise PublishRefused(f'the results of {", ".join(refused)} are kept internal (publish_results: False); '
                             'see docs/Publishing-Results.md')
    target = os.path.join(output, code)
    if os.path.exists(target) and not overwrite:
        raise PublishError(f'{target} exists already')
    rules = _replacements(ids)
    dropped: dict[str, int] = {}
    replaced: dict[str, int] = {}
    os.makedirs(output, exist_ok=True)
    staging = tempfile.mkdtemp(prefix=f'.{code}-', dir=output)
    try:
        for relpath in _files(folder):
            if relpath == rocrate.METADATA_FILE:
                # the crate of -ex rocrate describes the folder before cleaning; the copy gets its own
                continue
            if _dropped(relpath):
                suffix = next(s for s in DROPPED_SUFFIXES if relpath.endswith(s))
                dropped[suffix] = dropped.get(suffix, 0) + 1
                continue
            target_rel = clean_text(relpath, [r for r in rules if r[0] != 'paths'], {})
            destination = os.path.join(staging, target_rel)
            os.makedirs(os.path.dirname(destination), exist_ok=True)
            text = _read_text(os.path.join(folder, relpath))
            if text is None:
                shutil.copyfile(os.path.join(folder, relpath), destination)
                continue
            with open(destination, 'w', encoding='utf-8', newline='') as f:
                f.write(clean_text(text, rules, replaced))
        problems, warnings = verify_folder(staging, ids)
        if problems:
            raise PublishError('the cleaned copy still contains identifiers:\n  ' + '\n  '.join(problems[:50]))
        with open(os.path.join(staging, PUBLISHING_FILE), 'w', encoding='utf-8') as f:
            f.write(_publishing_md(code, version, dropped, replaced, warnings))
        _write_crate(staging, code, ids)
        if os.path.exists(target):
            shutil.rmtree(target)
        os.replace(staging, target)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    zip_file = None
    if make_zip:
        zip_file = os.path.join(output, f'{code}.zip')
        with zipfile.ZipFile(zip_file, 'w', zipfile.ZIP_DEFLATED) as archive:
            for relpath in _files(target):
                archive.write(os.path.join(target, relpath), f'{code}/{relpath}')
    mapping_file = os.path.join(output, f'{code}.mapping.json')
    with open(mapping_file, 'w', encoding='utf-8') as f:
        json.dump({'note': 'pseudonyms of the published copy -> real names; keep private, do not publish',
                   'mapping': ids.mapping(), 'redacted_terms': sorted(ids.terms),
                   'paths': dict(sorted(ids.paths.items()))},
                  f, indent=2)
    return PublishResult(folder=target, zip_file=zip_file, mapping_file=mapping_file,
                         dropped=dropped, replaced=replaced, warnings=warnings)
