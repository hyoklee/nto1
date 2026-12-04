"""Read the numeric columns of a MATLAB `table` saved in a v5 MAT-file.

scipy returns a table as an opaque MCOS object; its property values live in
the file's function workspace, which is itself a small MAT-file stream. The
table's data is the first 1xN cell of equally long numeric column vectors,
and its variable names the first 1xN cell of strings.
"""
import io
import numpy as np
import scipy.io
from scipy.io.matlab._mio5 import MatFile5Reader


def _cells(obj, out, depth=0):
    """Collect every object (cell) array reachable from obj."""
    if depth > 12:
        return
    if isinstance(obj, np.ndarray):
        if obj.dtype == object:
            out.append(obj)
            for x in obj.ravel():
                _cells(x, out, depth + 1)
        elif obj.dtype.names:
            for name in obj.dtype.names:
                for x in obj[name].ravel():
                    _cells(x, out, depth + 1)
    elif hasattr(obj, "_fieldnames"):
        for name in obj._fieldnames:
            _cells(getattr(obj, name), out, depth + 1)


def read_table(path_or_bytes):
    """-> {column name: 1-D float64 array} for a table of numeric columns."""
    src = io.BytesIO(path_or_bytes) if isinstance(path_or_bytes, bytes) else path_or_bytes
    ws = scipy.io.loadmat(src)["__function_workspace__"].tobytes()
    fake = b"MATLAB 5.0 MAT-file".ljust(116, b" ") + b"\x00" * 8 + ws[:4] + ws[8:]
    r = MatFile5Reader(io.BytesIO(fake), struct_as_record=False)
    r.initialize_read()
    r.read_file_header()
    hdr, _ = r.read_var_header()
    root = r.read_var_array(hdr, process=False)
    cells = []
    _cells(root, cells)

    def is_col(a):
        return (isinstance(a, np.ndarray) and a.dtype.kind in "fiu"
                and a.ndim == 2 and a.shape[1] == 1 and a.shape[0] >= 1)

    data = names = None
    for c in cells:
        items = list(c.ravel())
        if c.ndim == 2 and c.shape[0] == 1 and len(items) > 1:
            if data is None and all(is_col(x) for x in items) \
                    and len({x.shape[0] for x in items}) == 1:
                data = items
            elif names is None and all(isinstance(x, np.ndarray) and x.dtype.kind == "U"
                                       and x.size == 1 for x in items):
                names = [str(x.item()) for x in items]
    if data is None:
        return {}
    if names is None or len(names) != len(data):
        names = ["col%d" % i for i in range(len(data))]
    return {n: np.asarray(a, dtype=np.float64).ravel() for n, a in zip(names, data)}


def read_prq(path_or_bytes):
    src = io.BytesIO(path_or_bytes) if isinstance(path_or_bytes, bytes) else path_or_bytes
    m = scipy.io.loadmat(src)
    for k, v in m.items():
        if not k.startswith("__"):
            return np.asarray(v, dtype=np.float64).ravel()
    return np.array([])


if __name__ == "__main__":
    import sys
    for p in sys.argv[1:]:
        if p.endswith("PRQ.mat"):
            x = read_prq(p)
            print(p, len(x), x[:6].round(3).tolist())
        else:
            t = read_table(p)
            print(p, {k: (len(v), v[:4].round(2).tolist()) for k, v in t.items()})
