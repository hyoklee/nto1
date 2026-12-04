#!/usr/bin/env python3
"""Print how one ingested session sits in CTE (tags, description, blobs)."""
import os, sys, time
import clio_cte_core_ext as cte

date = sys.argv[1]
t0 = time.time()
print("clio_init:", cte.clio_init(cte.RuntimeMode.kClient, False))
print("initialize_cte:", cte.initialize_cte(os.environ["CLIO_SERVER_CONF"], cte.PoolQuery.Dynamic()))
print("init s:", round(time.time() - t0, 3))
client = cte.get_cte_client()
t0 = time.time()
tags = client.TagQuery("handcycling/%s/.*" % date)
print("TagQuery s:", round(time.time() - t0, 3), "n:", len(tags), type(tags[0]) if tags else None)
for t in tags:
    print("TAG", t)
for name in tags:
    tag = cte.Tag(str(name))
    blobs = tag.GetContainedBlobs()
    line = "%s : %d blobs %s" % (name, len(blobs), sorted(blobs)[:4])
    if "description" in blobs:
        d = tag.GetBlob("description", tag.GetBlobSize("description"), 0)
        line += " desc=%r" % d
    if "attributes" in blobs:
        a = tag.GetBlob("attributes", tag.GetBlobSize("attributes"), 0)
        line += " attrs=%r" % a[:200]
    sizes = {b: tag.GetBlobSize(b) for b in sorted(blobs)[:3]}
    print(line, sizes)
