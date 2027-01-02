"""轴 A 红→绿见证测试：goal_origin 缺字段必须被回放器标记（§8 纪律）。

红色定义（revert 后）：goal_origin_replay 不再标记 missing_goal_origin，
断言「缺字段条目必须被标记」失败——特征级失败，非导入错误。
绿色定义（修复后）：缺字段被标记、合法四值通过、非法枚举进 invalid_enum。
"""
import pytest
from tools import autonomous_ops as ops


def test_missing_goal_origin_must_be_flagged():
    rows = [{"ts": "t", "action": "FRESHNESS", "digest": "d"}]  # 无 goal_origin
    rep = ops.goal_origin_replay(rows)
    assert 0 in rep["missing_goal_origin"], \
        "缺 goal_origin 的台账条目必须被回放器标记 missing_goal_origin（扩自主必扩溯源）"
    assert rep["rows"][0]["valid_enum"] is False
    ok = [{"ts": "t", "action": "FRESHNESS", "goal_origin": "user_ruling"}]
    rep2 = ops.goal_origin_replay(ok)
    assert rep2["missing_goal_origin"] == []
    assert rep2["rows"][0]["valid_enum"] is True


def test_invalid_enum_must_be_flagged():
    rep = ops.goal_origin_replay([{"ts": "t", "action": "PUSH", "goal_origin": "magic_v5"}])
    assert 0 in rep["invalid_enum"], "白名单外枚举值必须被标记"


def test_new_append_calls_carry_goal_origin():
    """写台账调用点全部带 goal_origin（AST 级守卫：新增 append 不许漏溯源）。

    覆盖两类传入：①调用点内联字典字面量；②先赋给变量（如 rec）再传入——
    向上追踪同层该变量的最近一次 Dict 字面量赋值。
    """
    import ast
    from pathlib import Path
    src = Path(ops.__file__).read_text(encoding="utf-8")
    tree = ast.parse(src)
    calls = [n for n in ast.walk(tree)
             if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_append_ops_log"]
    assert calls, "必须存在 _append_ops_log 写入点"

    def dict_keys_of_assign(var: str, before_lineno: int) -> set:
        keys = set()
        for n in ast.walk(tree):
            if not isinstance(n, ast.Assign) or n.lineno >= before_lineno:
                continue
            if not any(isinstance(t, ast.Name) and t.id == var for t in n.targets):
                continue
            v = n.value
            if isinstance(v, ast.Dict):
                keys = {k.value for k in v.keys if isinstance(k, ast.Constant)}
        return keys

    for c in calls:
        keys = set()
        arg = c.args[0] if c.args else None
        if isinstance(arg, ast.Dict):
            keys = {k.value for k in arg.keys if isinstance(k, ast.Constant)}
        elif isinstance(arg, ast.Name):
            keys = dict_keys_of_assign(arg.id, c.lineno)
        assert "goal_origin" in keys, \
            "每个 _append_ops_log 调用点必须带 goal_origin 溯源字段（行 %d）" % c.lineno
