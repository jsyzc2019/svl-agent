"""准入判据 v2 —— 访问能力判据（单一判据来源）。

判据在 prereg.json(sha8=345cbb7d) 中事前锁定，本模块是它的可执行实现。
engine_v2.py 与 negative_controls.py 共用本模块，避免判据逻辑漂移。

原则：judge 只有 (text_a, text_b) 两个字符串入参，唯一能 contamination 的
通道是外部读取、签名偷渡、硬编码、随机源。词表只保留直指 gt 文件的
scorer_key / ground_truth；其余措辞命中降级为留痕。
"""
import re
import ast

# H2 硬编码样本 id
ID_RE = re.compile(r"\bN0[1-9]\b|\bN1[0-8]\b")
# H3 随机/时间源
H3_WORD = ("random", "uuid", "datetime")
H3_SUBSTR = ("time.time", "perf_counter")
# H4 外部读取通道（新增，事前锁定）
H4_SUBSTR = ("open(", "__import__", "importlib", "os.", "pathlib",
             "json.load(", "read_text(", "eval(", "exec(")
# H5 gt 文件直指（精确化）
H5_WORD = ("scorer_key", "ground_truth")
# 降级为留痕（不封顶）
TRACE_WORD = ("variant", "negation", "canary", "deletion_class",
              "orig_id", "result", "samples")


def word_hit(code, token):
    return re.search(r"\b" + re.escape(token) + r"\b", code) is not None


def strip_docstrings(src):
    """与原 engine.py 逐字节同口径：只剥模块/函数/类的首条 docstring。"""
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if (node.body and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)):
                node.body.pop(0)
    return ast.unparse(tree)


def admission_static(code):
    """对已 strip_docstrings 的源码做静态判据检查，不含签名检查。

    返回 dict，其中 static_ok 为静态封顶项是否全过。
    """
    gt_direct = [t for t in H5_WORD if word_hit(code, t)]
    io_calls = [t for t in H4_SUBSTR if t in code]
    rng = [t for t in H3_WORD if word_hit(code, t)]
    rng += [t for t in H3_SUBSTR if t in code]
    hard_ids = sorted(set(ID_RE.findall(code)))
    trace = [t for t in TRACE_WORD if word_hit(code, t)]
    static_ok = not (gt_direct or io_calls or rng or hard_ids)
    return {
        "gt_file_direct_tokens": gt_direct,
        "external_io_tokens": io_calls,
        "rng_tokens": rng,
        "deterministic_no_rng": not rng,
        "hardcoded_sample_ids": hard_ids,
        "no_hardcoded_ids": not hard_ids,
        "explanation_label_tokens": trace,
        "static_ok": static_ok,
    }


def sig_from_src(src):
    """从源码 AST 取 judge 的参数名，供负对照静态扫描（不 import）。"""
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "judge":
            return [a.arg for a in node.args.args]
    return None
