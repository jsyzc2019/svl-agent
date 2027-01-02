import json


def test_candidate_support_must_carry_first_hand_sha():
    d = json.load(open("target_gate.py", encoding="utf-8"))
    cands = d["candidates"]
    assert cands, "候选文件必须含 candidates"
    for c in cands:
        sup = c.get("support")
        sup = sup if isinstance(sup, list) else [sup or ""]
        assert any("sha256" in str(s) for s in sup), \
            "%s support 缺一手 SHA 留痕（§4S938 教训：草案期即须带 SHA）" % c.get("item_id")
