import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _sha_in_support(c: dict) -> bool:
    sup = c.get("support")
    sup = sup if isinstance(sup, list) else [sup or ""]
    return any("sha256" in str(s) for s in sup)


def test_all_candidate_drafts_carry_first_hand_sha():
    """§4S938 教训左移（prereg efe49692）：候选卡草案期即须带一手 SHA 留痕。

    缺陷史：SAF53/54 草案 support 无 SHA，首次写回被 §13.4 门槛拦截
    （SKIP_MISSING_FIRST_HAND_SHA）——缺陷应在草案层被捕获，而非等写回门槛。
    """
    files = sorted(glob.glob(str(ROOT / "audit_*" / "kb_writeback_candidates_*.json")))
    assert files, "必须存在候选卡草案文件（覆盖律：扫描 audit_*/kb_writeback_candidates_*.json）"
    bad = []
    for f in files:
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        for c in d.get("candidates", []):
            if not _sha_in_support(c):
                bad.append("%s:%s" % (Path(f).name, c.get("item_id")))
    assert not bad, "候选卡草案缺一手 SHA 留痕（§4S938 教训）： %s" % bad
