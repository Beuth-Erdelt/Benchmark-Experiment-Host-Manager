# Publishing Results

This page sets out what may be published from experiments run with Bexhoma, in the repository, in the documentation, in papers and in archives such as Zenodo.

## What may be published

* **Experiment specifications** for every DBMS: configurations in `cluster.config` and `experiments/`, entry scripts and their command lines, Kubernetes manifests, catalog contracts and schema files.
  They describe how to run an experiment and contain no results.
* **Results** only for DBMS whose licence allows disclosing benchmark results, and only after the checks below.
  Results are logs and their summaries, result folders, evaluations, reports, plots and numbers in texts.

Results obtained with Bexhoma are not TPC benchmark results, see the [note on TPC](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/THIRD_PARTY.md#note-on-tpc).

## DBMS whose results are kept internal

For these DBMS the repository describes how to deploy and run them, but holds no results.

| DBMS | Configuration key | Reason | Details |
|---|---|---|---|
| Microsoft SQL Server Developer | `SQLServer` | The licence requires Microsoft's prior written approval to disclose results of benchmark tests (#834). | [SQL Server](DBMS.md#sql-server) |
| Oracle Database Free | `OracleDB` | The terms of the database have no benchmark clause; the results are kept internal by decision of the maintainer (#828). | [Oracle Database Free](DBMS.md#oracle-database-free) |
| IBM Db2 Community Edition | `DB2` | Information about the Technology Preview Code in the image, including benchmarks, is IBM confidential (#829). | [IBM Db2](DBMS.md#ibm-db2-community-edition) |
| CedarDB Community Edition | `CedarDB` | Kept internal by decision of the maintainer. | [CedarDB](DBMS.md#cedardb) |

### How this is enforced

* The test scripts of these DBMS write their logs to `logs_tests/local`, which is git-ignored. So such a script must not run published DBMS as well: their logs would end up there too.
* Their entries in `k8s-cluster.config` have `'publish_results': False`, so `bexhoma publish` refuses their result folders; `tests/test_unpublished_results.py` checks that exactly these DBMS have it. Add it to their entries in your own `cluster.config`, too.
* `tests/test_unpublished_results.py` runs in CI on every pull request. It fails if a committed log names one of these DBMS, if a page under `docs/` or a top-level Markdown file contains one of their result markers (configuration or pod names, links to logs, `Experiment is limited to DBMS [...]`), or if a test script runs one of them without writing to `logs_tests/local`.
* Images do not contain software whose terms forbid passing it on: the Db2 driver and Microsoft's SQL Server tools are installed when a container starts, and no derived CedarDB image is built (see [THIRD_PARTY.md](https://github.com/Beuth-Erdelt/Benchmark-Experiment-Host-Manager/blob/master/THIRD_PARTY.md)).

## Adding a DBMS

Before the first result of a new DBMS is committed or published:

1. Read its licence terms, including those of the edition and image used, for clauses on benchmarks, on disclosing performance results, and on preview or evaluation features that must not be discussed.
2. If there is such a clause, or the terms are unclear, keep the results internal: add the DBMS to `UNPUBLISHED` in `tests/test_unpublished_results.py`, set `'publish_results': False` in its entry of `k8s-cluster.config`, let its test script write to `logs_tests/local`, and note the reason in its section of [DBMS](DBMS.md) and in the table above.
3. Otherwise note the licence and the absence of a benchmark clause in its section of [DBMS](DBMS.md).

## Before publishing a result folder

Result folders and logs contain more than results. Before a result folder or a log leaves the cluster (in a paper's artifact, on Zenodo, in an issue):

* Publish a copy written by `bexhoma publish -e <code>` (see [Bexhoma Tool](Tool.md#publish)), not the result folder itself. It refuses the DBMS of the table above, leaves out the pod describes (`*.describe.log`, which name every node with its address), replaces credentials, node names, namespaces, addresses and local paths, checks the copy before writing it, and describes it by an RO-Crate (`ro-crate-metadata.json`).
* Read its `PUBLISHING.md` and look through the copy; name further terms to replace with `-rd` (e.g. names of the infrastructure from `cluster.config`, storage classes, names of buckets with fewer than 6 characters).
* Do not publish the mapping of the pseudonyms (`<code>.mapping.json`), which is written next to the copy.
* Do not publish the RO-Crate written by `-ex rocrate` into the result folder itself: it describes the folder before cleaning.
* Keep the experiment specification with the results, so that they can be repeated, and name the versions of Bexhoma and DBMS-Benchmarker (both are recorded in the result folder).

## Zenodo community

The Zenodo community [Bexhoma: DBMS Benchmark Experiments](https://zenodo.org/communities/bexhoma) collects experiments run with Bexhoma, so that others can find, cite and repeat them.
A record holds the specification of an experiment, and its results if the licences of the DBMS allow it. Results without a specification are not accepted.

A specification contains:

* the commands that ran the experiment, with all options (e.g. `bexhoma-call.json` from the result folder),
* the configuration that differs from the Bexhoma release: DBMS entries of `cluster.config`, schema files, queries and manifests,
* the versions of Bexhoma, DBMS-Benchmarker and each DBMS, with the container images,
* the workload, its scale factor and the number of repetitions,
* the hardware and storage the experiment needs or was run on,
* a README with the purpose of the experiment and how to repeat it.

Before submitting a record:

* For the DBMS of the [table above](#dbms-whose-results-are-kept-internal), submit the specification only. In the community, this holds for all editions of SQL Server, Oracle Database, Db2 and CedarDB.
* Add results only as a copy written by `bexhoma publish`, see [Before publishing a result folder](#before-publishing-a-result-folder).
* Check configuration files and manifests by hand for passwords, keys, host names, addresses and user names: `bexhoma publish` cleans result folders only.
* Leave out generated benchmark data; name the generator and the scale factor instead.
* Give the record an open licence, CC BY 4.0 is recommended for your own material. Files taken from Bexhoma or other projects keep their licence, which must be named.
* Link the Bexhoma version by its DOI (v0.14.3 and later) and any related publication.

The curators check the scope and these rules, not the results or the licence terms; the authors are responsible for both.
