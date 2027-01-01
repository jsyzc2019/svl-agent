import target_gate as MMR


def test_utc_ts_must_count_in_local_month():
    # 红判据：无时区折算时 2026-12-31T16:33:10Z 会被归入 2026-12（UTC 月）而非 2027-01（本地月）
    assert MMR._local_month("2026-12-31T16:33:10Z") == "2027-01"


def test_neg_finding_must_derive_from_count():
    assert "3 条" in MMR._shift_neg_finding(3) and "无" not in MMR._shift_neg_finding(3)
