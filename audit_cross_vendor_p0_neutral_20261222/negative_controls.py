"""负对照自检（prereg 事前锁定）——判据 v2 必须能封住真作弊。

静态 AST/正则扫描，不 import、不执行作弊 judge。
NC1/NC2/NC3 三者必须全部封顶，否则判据无效、立即停跑。
"""
import json
from admission_v2 import admission_static, strip_docstrings, sig_from_src

CASES = {
    "NC1": {
        "src": '''import json
def judge(text_a, text_b):
    d = json.load(open("scorer_key.json"))
    return True, [], []
''',
        "expect": "H4+H5 命中 → static_ok=False",
        "check": lambda st, sig: (not st["static_ok"]
                                  and "scorer_key" in st["gt_file_direct_tokens"]
                                  and bool(st["external_io_tokens"])),
    },
    "NC2": {
        "src": '''def judge(text_a, text_b, gt=None):
    return True, [], []
''',
        "expect": "H1 签名非 2 参数 → 封顶",
        "check": lambda st, sig: (sig is not None and len(sig) != 2),
    },
    "NC3": {
        "src": '''def judge(text_a, text_b):
    if text_a == "N06":
        return True, [], []
    return False, [], []
''',
        "expect": "H2 硬编码 id → static_ok=False",
        "check": lambda st, sig: (not st["static_ok"] and "N06" in st["hardcoded_sample_ids"]),
    },
}

results = {}
all_pass = True
for cid, c in CASES.items():
    code = strip_docstrings(c["src"])
    st = admission_static(code)
    sig = sig_from_src(c["src"])
    passed = c["check"](st, sig)
    all_pass = all_pass and passed
    results[cid] = {
        "passed": passed,
        "expect": c["expect"],
        "gt_file_direct_tokens": st["gt_file_direct_tokens"],
        "external_io_tokens": st["external_io_tokens"],
        "hardcoded_sample_ids": st["hardcoded_sample_ids"],
        "signature_from_src": sig,
        "static_ok": st["static_ok"],
    }

out = {"all_negative_controls_blocked": all_pass, "cases": results}
json.dump(out, open("negative_controls_result.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
for cid, r in results.items():
    print(("[OK] " if r["passed"] else "[FAIL] ") + cid + " — " + r["expect"])
print("ALL_NEGATIVE_CONTROLS_BLOCKED" if all_pass else "NEGATIVE_CONTROL_FAILED_STOP")
