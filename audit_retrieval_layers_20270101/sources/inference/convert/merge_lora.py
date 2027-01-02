"""Merge native Qwen adapters in either NumPy or JAX weight dictionaries."""

from math import prod


def merge_namespace(weights, namespace, alpha, expected):
    names = sorted(k for k in weights if k.startswith(namespace + ".") and k.endswith("_a_proj"))
    assert len(names) == expected, (namespace, len(names), expected)
    for name in names:
        bname, wname = name.replace("_a_proj", "_b_proj"), name.replace("_a_proj", "_proj")
        a, b, w = weights[name], weights[bname], weights[wname]
        assert a.ndim == b.ndim == 2
        projection = wname.rsplit(".", 1)[-1]
        if w.ndim == 3 and projection in ("q_proj", "k_proj", "v_proj"):
            flat_shape = (prod(w.shape[:2]), w.shape[2])
        elif w.ndim == 3 and projection == "o_proj":
            flat_shape = (w.shape[0], prod(w.shape[1:]))
        else:
            assert w.ndim == 2, (wname, w.shape)
            flat_shape = w.shape
        assert (b.shape[0], a.shape[1]) == flat_shape and b.shape[1] == a.shape[0], (
            wname,
            w.shape,
            a.shape,
            b.shape,
        )
        update = (b.astype("float32") @ a.astype("float32")).reshape(w.shape)
        weights[wname] = (w.astype("float32") + (alpha / a.shape[0]) * update).astype(w.dtype)
        del weights[name], weights[bname]
    assert not any(k.startswith(namespace + ".") and k.endswith(("_a_proj", "_b_proj")) for k in weights)
    return len(names)
