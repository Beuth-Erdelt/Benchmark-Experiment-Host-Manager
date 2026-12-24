# Plan: S3 configuration and buckets paired with the SUT's volume

Status: **planned, nothing implemented** (2026-12-24). Issues #1067 (generic
configuration, source `static`) and #1007 (source `claim`). First step (S.0b)
of the S3 track in [plan-new-systems-and-workloads](plan-new-systems-and-workloads.md)
section 4.7; everything else in the track builds on it.

## Goal

A DBMS that needs object storage gets a bucket the way it gets a volume today:
- Bexhoma creates or finds the bucket, passes endpoint, bucket and keys to the
  pods, and removes it again.
- The template does not know which store it is: Ceph through a claim at BHT, or
  any S3-compatible store with a configured endpoint.
- A bucket and the volume(s) of the same SUT are always used, kept and removed
  together.
- No key ever reaches a log, a manifest or a result folder.

Not part of this plan:
- ClickHouse and StarRocks on S3 (#1072, #1071), which are the first real users
- the S3 benchmark (#1069) and S3 metrics (#1070)
- Garage as a component (#1068); it will be one more `static` store
- snapshots and datasets in S3 (#1074, #1075)
- the agent's catalog and contract

## Decided (2026-12-24)

1. Two sources behind one interface: `claim` and `static`.
2. Bucket and PVC are a pair. With `-rst` both are reused, `-rsr` removes both.
   Without `-rst` the bucket goes with the SUT.
3. If only one of the pair exists, the run is refused.
4. Credentials come only from a Kubernetes Secret.

## Facts this plan relies on

**Bexhoma**
- `LifecycleManager.start_sut` (`bexhoma/configurations/lifecycle.py`) builds the
  manifest: describe components, read labels of a loaded volume, create TLS/SSH
  Secrets, set the environment, patch each document, write the manifest to the
  result folder, deploy. It runs again for every repetition, also when the SUT
  is already deployed.
- Without `-rst` a SUT has **no PVC at all**; it writes to the container's disk.
  So there is nothing to pair the bucket with, and each start loads again.
- Volumes are found by name and labels: `experiment=<storage_label>` (e.g.
  `tpch-10`) and `configuration=<storage name>`
  (`SutConfiguration.get_storage_configuration`: DBMS abbreviation plus storage
  class). Loading labels are written by `LoadingCoordinator` to **one** volume
  (`get_volume_to_label`), also for a cluster with several.
- `check_volume_loaded` and `check_volume_shape` already refuse unfinished,
  failed or differently shaped volumes.
- `cfg.sut_parameters` is the environment of all SUT containers **and is copied
  to `connections.config`** in the result folder (`benchmarking.py`). Keys must
  not be put there.
- `merge_env` writes `value:` entries only. No template or code uses
  `secretKeyRef` or `envFrom` yet.
- TLS and SSH Secrets show the pattern to follow: switched on by a key in the
  DBMS's docker entry (`'ssh': {'secret': True}`), one module with pure helpers
  (`bexhoma/ssh.py`), created in `start_sut`, sent through the API and not
  through a manifest file, removed in `stop_sut` and `remove_experiment`.
- `kubectl delete all` covers neither Secrets nor claims.
- `bexhoma stop -e <code>` (`scripts/experimentsmanager.py`) removes TLS Secrets
  but not SSH Secrets; `remove_experiment` removes both.
- Bexhoma has no dry-run mode. The "dry-run check" of #1067 is therefore a check
  before the first SUT starts (preflight).
- `bexhoma publish` blanks values of variables named `*PASSWORD*`; names such as
  `*SECRET*` or `*ACCESS_KEY*` are not covered.

**Claims at BHT** (checked 2026-12-24)
- Bound within seconds. ConfigMap and Secret have the claim's name.
- The bucket name is the `generateBucketName` plus a 37-character suffix. A
  bucket name may have 63 characters, so **the prefix may have at most 26**.
- One key pair per claim, for exactly one bucket.
- Deleting a claim whose bucket held a few objects removed everything. Not
  tested with many objects.
- The endpoint is reachable from pods only.

## Design

### 1. Configuration

Stores are named and declared per cluster context, next to `storage_classes`:

```python
'object_stores': {
    'ceph': {
        'source': 'claim',
        'storage_class': 'rook-ceph-bucket',
        'path_style': True,
    },
    'aws': {
        'source': 'static',
        'endpoint': 'https://s3.eu-central-1.amazonaws.com',
        'region': 'eu-central-1',
        'path_style': False,
        'bucket': 'my-bucket',
        'prefix': 'bexhoma',
        'secret': 'my-s3-credentials',   # existing Secret in the namespace
    },
},
```

| Key | Source | Default |
|---|---|---|
| `source` | both | required |
| `storage_class` | `claim` | required |
| `endpoint`, `bucket`, `secret` | `static` | required |
| `prefix` | `static` | `bexhoma` |
| `region` | both | `us-east-1` |
| `path_style` | both | `True` |
| `tls_verify` | both | `True` |
| `ca_secret` | both | none (Secret with `ca.crt`) |
| `secret_keys` | `static` | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` |

Unknown keys, missing keys and a key pair written into the config are errors.

A DBMS asks for a bucket in its docker entry: `'object_storage': True`. Without
that key nothing changes, so every existing DBMS behaves as today.

New option `-ros/--request-object-store <name>`. Default: the only declared
store; with several, the option is required. A DBMS that needs a store fails
before anything starts if none is declared. `-ros` without such a DBMS is an
error, too.

### 2. What the pods get

| Variable | How |
|---|---|
| `BEXHOMA_S3_ENDPOINT` | value, with scheme and port |
| `BEXHOMA_S3_REGION` | value |
| `BEXHOMA_S3_BUCKET` | value |
| `BEXHOMA_S3_PREFIX` | value; empty for `claim`, never with a leading or trailing `/` |
| `BEXHOMA_S3_PATH_STYLE` | value, `true` or `false` |
| `BEXHOMA_S3_TLS_VERIFY` | value, `true` or `false` |
| `BEXHOMA_S3_ACCESS_KEY` | `secretKeyRef` |
| `BEXHOMA_S3_SECRET_KEY` | `secretKeyRef` |

- The six plain values join `sut_parameters`, so the result folder records them.
- The two keys are added to the containers as `secretKeyRef` entries by a
  function of their own, after `merge_env`. Manifest and pod description then
  show the name of the Secret, not the key.
- SUT containers, init containers and StatefulSets get all eight. Loader and
  benchmarker jobs get them only if the DBMS entry asks for it
  (`'object_storage': {'jobs': True}`), e.g. for a loader that reads from S3.
- The bucket exists before the manifest is written, so its generated name is
  known and no `envFrom` is needed.
- `ca_secret` is mounted at `/etc/bexhoma-s3-ca`.

### 3. Names and pairing

**Name.** The bucket object has the name of the volume with `component=bucket`
instead of `storage`, so it follows the same rules:

| | Claim name / prefix below `prefix` | Label `experiment` |
|---|---|---|
| with `-rst` | from storage name and storage label | storage label |
| without `-rst`, or `ramdisk` | from configuration and experiment code | experiment code |

For DBMS with `object_storage`, the name of the store is appended to the storage
name, like the storage class today. Data on two stores then never shares a
volume. `generateBucketName` is the constant `bexhoma` because of the length
limit; the claim's name and labels say what is in the bucket.

**Pair id.** A random id is written when a pair is created: label `s3_pair` on
the claim and on every PVC of the SUT (also in `volumeClaimTemplates`). On reuse
the ids must match. Otherwise a volume that was deleted and created again by
hand would meet the objects of its predecessor.

**Labels.** Loading and DDL labels stay on the PVC only, as today. #1007 suggests
to keep them on the claim as well; two copies could disagree, and the pair id
already ties the claim to the PVC.

**What happens at start** (with `-rst`; without `-rsr` unless stated)

| PVC(s) | Bucket | Action |
|---|---|---|
| none | none | create the bucket, then deploy the SUT with its PVC |
| all | exists, same id | reuse; the checks for loaded, shape and storage class run as today |
| all | exists, other id | refuse |
| all | missing | refuse: the metadata points to objects that are gone |
| none | exists | refuse: the objects have no metadata |
| some of the workers' | any | refuse |
| any | any, `-rsr` | remove PVCs, then the bucket, wait until both are gone, create anew |

The refusals name both objects and say to use `-rsr`. If a run dies between
creating the bucket and the PVC, the next run is refused, too; that is intended.

### 4. Source `claim`

- Create the `ObjectBucketClaim` through `CustomObjectsApi`, not through the
  template, so templates stay free of custom resources.
- Wait for `status.phase: Bound` (default timeout 120 s), then read host, port
  and bucket from the ConfigMap. The Secret is only referenced, never read.
- `BUCKET_REGION` is empty at BHT: the configured region applies.
- Delete: delete the claim, wait until it is gone (default timeout 600 s, with a
  message every 10 s).

### 5. Source `static`

- The Secret must exist and have both keys. Bexhoma checks the names of the keys
  and does not print values.
- Every use gets its own prefix: `<prefix>/<name>/`.
- Bexhoma writes a marker object `<prefix>/<name>/.bexhoma.json` with name, pair
  id, experiment and time. It stands in for the claim: "bucket exists" means "the
  marker exists", and it carries the pair id.
- Delete removes only objects below `<prefix>/<name>/`, and **only if the marker
  is there and names this pair**. An empty `prefix` is refused. Bexhoma never
  creates or deletes the bucket itself.
- A prefix that has objects but no marker is refused at start.

### 6. Helper job

Marker, listing, size, deletion and the preflight need an S3 client inside the
cluster. One small job does all of it, with the pinned image
`amazon/aws-cli` and a script that Bexhoma passes in. Operations: `check`,
`create`, `read`, `size`, `purge`. The result is one line of JSON in the pod log.
Its pod gets the keys as in section 2; the script prints no environment.

**Preflight (`check`)**, once per store and experiment, before the first SUT:
put, get, list and delete one object. For `claim` it runs in the first bucket,
right after binding. A failure stops the experiment and says which step failed
(name resolution, connection, credentials, permission).

### 7. Removal

| Event | With `-rst` | Without `-rst` |
|---|---|---|
| SUT stops after a repetition | keep both | remove the bucket |
| SUT is kept (`-ks`) | keep both | keep the bucket with the SUT |
| `-rsr`, `-rsrp` | remove both before loading | nothing to remove |
| run ends, or is aborted and cleaned up | keep both | remove the bucket |
| `bexhoma stop -e <code>` | keep both | remove the bucket |

- The bucket is removed **after** the pods are gone. A PVC in use is protected by
  Kubernetes, a bucket is not, and a DBMS may still write while it shuts down.
- `remove_experiment` and `bexhoma stop -e` remove buckets with the label
  `experiment=<code>`. Because names with `-rst` carry the storage label, they
  are not matched.
- For `static`, nothing in the cluster shows a leftover prefix. Bexhoma prints
  the prefix it leaves behind if the removal fails, and the test
  `Object storage removed` fails.

### 8. Records and display

- `connections.config` and the summary get a section `Object Storage`: store,
  source, endpoint host, region, path style, bucket, prefix, pair id, reused
  yes/no, number of objects and bytes after loading.
- `bexhoma status` lists claims next to the volumes, with the same labels.
- `bexhoma publish` treats endpoint host, bucket name and prefix as identifiers
  and blanks values of variables named `*SECRET*` or `*ACCESS_KEY*`.

## Where the code goes

| File | Change |
|---|---|
| `bexhoma/object_storage.py` (new) | pure helpers: parse and validate a store, claim document, environment entries, marker, pairing decision (table in section 3) |
| `bexhoma/clusters.py` | `CustomObjectsApi`; create, read, delete a claim; read a ConfigMap; names of a Secret's keys |
| `bexhoma/configurations/object_storage.py` (new) | manager per configuration: ensure, check, remove, size; runs the helper job |
| `bexhoma/configurations/lifecycle.py` | `start_sut`: after `_labels_of_loaded_pvc`, before `_sut_environment`; key references after patching; pair id on PVCs; `stop_sut` |
| `bexhoma/configurations/base.py` | `uses_object_storage()`; store name in `get_storage_configuration` |
| `bexhoma/configurations/manifest.py` | keys for jobs, if asked for |
| `bexhoma/cli_args.py`, `bexhoma/experiments/base.py` | `-ros`, validation in `_set_resource_cells`, preflight, `remove_experiment` |
| `bexhoma/scripts/experimentsmanager.py` | list and stop |
| `bexhoma/publish.py` | identifiers and key names |
| `k8s/jobtemplate-object-storage.yml` (new) | helper job |
| `k8s-cluster.config` | commented example of `object_stores` |

The decision table is a pure function (PVCs, bucket, ids, `-rsr` in; action and
message out), so all its rows are tested without a cluster.

## Milestones

| # | Content | Size | Check |
|---|---|---|---|
| M0 | Bug fix, independent: `bexhoma stop -e` also removes SSH Secrets | S | unit test |
| M1 | Store configuration, `-ros`, validation, environment entries, pairing function; no cluster calls | S–M | unit tests |
| M2 | Source `claim`: create, wait, read, delete; wired into `start_sut` and `stop_sut`; removal at the end and with `stop` | M | golden tests, cluster runs 1–5 |
| M3 | Helper job and preflight | S–M | cluster run 6 |
| M4 | Source `static` with marker and guarded deletion | M | cluster run 7 |
| M5 | Summary, `bexhoma status`, publish, docs (`Config.md`, `DBMS.md`, `Concepts.md`, `Publishing-Results.md`) | S–M | docs consistency test |

M0–M3 cover #1007 and most of #1067, M4 the rest. #1072 can start after M3.

## Tests

**Unit**
- every row of the pairing table, and `-rsr` for each
- configuration: missing, unknown and contradictory keys; one store, several
  stores, none; keys written into the config
- names: length limits, `-rst` and no `-rst`, two stores give two names
- **golden manifests of all existing templates are unchanged**
- new golden cases with `object_storage`: Deployment, StatefulSet, init
  container; keys appear as `secretKeyRef` only
- `sut_parameters` and `connections.config` never contain the two key variables
- deletion for `static`: refused without a marker, with another pair id, with an
  empty prefix
- removal order: pods first, then the bucket

**Cluster** (nvme, small, `-ks no`). Until #1072 there is no DBMS that uses S3, so
the runs use the Hardware SUT with `object_storage` switched on in the local
config; its container only has to see the variables and the paired volume.

| # | Run | Expected |
|---|---|---|
| 1 | without `-rst` | bucket created and gone at the end |
| 2 | with `-rst`, `-nc 2` | same bucket in both repetitions, kept at the end |
| 3 | run 2 again | bucket and volume reused, same pair id |
| 4 | claim deleted by hand, then again | refused; with `-rsr` it works |
| 5 | abort with Ctrl-C, then `bexhoma stop -e` | nothing left with the experiment's label |
| 6 | wrong Secret, wrong endpoint | stopped before any SUT, with the failing step |
| 7 | `static` against the bucket of a claim created by hand | prefix used and purged, other objects in the bucket untouched |

After every run: search the result folder for the values of both keys. There must
be no hit.

## Risks

- **Deleting foreign data** (`static`). Covered by the marker, the pair id and the
  refusal of an empty prefix; run 7 checks it.
- **Leaked keys.** A DBMS may print its own configuration at start. Bexhoma cannot
  prevent that, so each DBMS that gets a bucket needs the search above as part of
  its first run. `k8s/deploymenttemplate-StarRocksCluster.yml` prints all `SR_FE_*`
  variables, to be solved in #1071.
- **Slow deletion** of buckets with very many objects. Not measured; the timeout
  is configurable, and #1072 will show real numbers.
- **Two experiments on the same pair at once.** Possible today with a volume as
  well, but worse with a bucket, which any node can write to. M2 refuses to start
  if a running SUT has the same `s3_pair`.
- **Waiting blocks the main loop**: binding and deletion hold up the other
  configurations, as removing a PVC does today.
- **Tenants with a volume each** (`multi_tenant_volume`) are refused with
  `object_storage` at first.

## Open decisions

| # | Question | Proposal |
|---|---|---|
| D1 | One S3 block, as #1067 says, or several named stores? | named stores with `-ros`: #1068 needs a second one next to Ceph, and comparisons need both |
| D2 | Loading labels on the claim too, as #1007 says? | no, PVC only, plus the pair id |
| D3 | Image of the helper job | `amazon/aws-cli`, pinned; nothing to build, already used for the checks at BHT |
| D4 | Claim in the template, as #1007 says, or created by Bexhoma? | by Bexhoma: the same template then works with both sources |
