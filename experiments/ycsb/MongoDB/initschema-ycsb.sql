// Benchmark-Experiment-Host-Manager | experiments/ycsb/MongoDB
// Authors: Patrick K. Erdelt
// Copyright (C) 2026 Patrick K. Erdelt
// SPDX-License-Identifier: AGPL-3.0-or-later
// See LICENSE for details.
// Purpose: Creates the collection usertable in the database of the connection
//          (ycsb) as used by the mongodb binding of YCSB. JavaScript, run by
//          mongosh; the suffix .sql makes bexhoma run it through loadData.
//          On a replica set it must run against the primary.

// The binding stores the YCSB key as _id and reads, updates and scans by _id only.
// MongoDB always has a unique index on _id, so no other index is needed.
db.createCollection("usertable");
printjson(db.usertable.getIndexes());
