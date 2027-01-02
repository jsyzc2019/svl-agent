import target_gate as md


def test_unknown_fields_must_be_rejected():
    assert md.unknown_field_check({"title": "x"}) == ["title"], \
        "schema 外未知键必须被检出（§4S915 根修）"
    assert md.unknown_field_check({"item_id": "i", "kind": "k"}) == [], "合法键不得误报"
