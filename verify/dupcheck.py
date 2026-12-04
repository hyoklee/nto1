#!/usr/bin/env python3
"""Do two sessions share the same Variable.mat / PRQ.mat content?"""
import glob
import hashlib
import os

import numpy as np

import mat_table

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "mat_cte")
seen = {}
for p in sorted(glob.glob(os.path.join(RES, "*_Variable.mat"))):
    d = os.path.basename(p)[:8]
    V = mat_table.read_table(p)
    for col in V:
        h = hashlib.sha256(np.ascontiguousarray(np.asarray(V[col], float)).tobytes()).hexdigest()
        seen.setdefault((col, h), []).append(d)
dups = {}
for (col, h), ds in seen.items():
    if len(ds) > 1:
        dups.setdefault(tuple(ds), []).append(col)
for ds, cols in dups.items():
    print("identical columns %s in sessions %s" % (cols, list(ds)))
if not dups:
    print("no two sessions share a Variable.mat column")
files = {}
for p in sorted(glob.glob(os.path.join(RES, "*.mat"))):
    files.setdefault(hashlib.sha256(open(p, "rb").read()).hexdigest(), []).append(os.path.basename(p))
for h, names in files.items():
    if len(names) > 1:
        print("byte-identical files:", names)
