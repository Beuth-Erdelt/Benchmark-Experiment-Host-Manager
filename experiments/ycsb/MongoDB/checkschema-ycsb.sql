// Benchmark-Experiment-Host-Manager | experiments/ycsb/MongoDB
// Authors: Patrick K. Erdelt
// Copyright (C) 2026 Patrick K. Erdelt
// SPDX-License-Identifier: AGPL-3.0-or-later
// See LICENSE for details.
// Purpose: Shows number of documents, sizes and indexes of usertable after the
//          load, and the members if the server belongs to a replica set.
//          JavaScript, run by mongosh through loadData.

// the count comes from the metadata of the collection, nothing is scanned
const stats = db.usertable.stats();
printjson({
    version: db.version(),
    documents: stats.count,
    size: stats.size,
    storageSize: stats.storageSize,
    indexSizes: stats.indexSizes
});

const hello = db.hello();
if (hello.setName) {
    printjson({replicaSet: hello.setName, primary: hello.primary, me: hello.me, hosts: hello.hosts});
}
