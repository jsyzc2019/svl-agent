import target_gate as fuf


def test_unrecovered_failure_must_be_found():
    # g 失败后无同对象成功修复证据 → 必须被定位为首个不可恢复失败步
    evs = [
        {"check_id": "g", "ok": False, "obj": "o1"},
        {"check_id": "g2", "ok": False, "obj": "o2"},
        {"check_id": "g3", "ok": True, "obj": "o3"},
    ]
    r = fuf.first_unrecovered_failure(evs)
    assert r["found"] is True, r
    assert r["check_id"] == "g" and r["obj"] == "o1", r
