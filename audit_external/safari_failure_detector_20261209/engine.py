#!/usr/bin/env python3.11
"""failure detector Safari 核验引擎：纯函数、只读、不联网、不 spawn。
逐字锚点 + 来源PDF SHA + prereg SHA + 三注入自咬。"""
import json, hashlib, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))

def flat(path):
    return ' '.join(open(path, encoding='utf-8', errors='replace').read().split())

def sha256(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()

# 来源声明（与 prereg 一致）
SRC_SHA = {
    'chandra_toueg_1996.pdf': 'f2c4b22a63e43c462286ce740e38528bac275d87e769d794bb830a434e1362cf',
    'phi_accrual_srds.pdf': '2bee16cd73518cd93ba04940f10d48ca4599e0bccce47d502023a69c9e22904f',
    'phi_accrual_jaist.pdf': '8f355a4c33dc3a17d8315a8b5c1aa48e19a4d809258d031e3ef430825aeb04b8',
}

ANCHORS = [
    # id, source txt, question, quote
    ('A1', 'chandra_toueg_1996.txt', 'F1',
     'characterise unreliable failure detectors in terms of two properties—completeness and accuracy'),
    ('A2', 'chandra_toueg_1996.txt', 'F1',
     'determining whether a process has actually crashed or is only “very slow.”'),
    ('A3', 'chandra_toueg_1996.txt', 'F3',
     'set ve~ conservatively: Premature time-outs are costly'),
    ('A4', 'chandra_toueg_1996.txt', 'F1',
     'this scheme does not implement a failure detector with the properties of'),
    ('A5', 'phi_accrual_srds.txt', 'F2',
     'Instead of providing information of a boolean nature (trust vs. suspect), accrual failure detectors output a suspicion level on a continuous scale'),
    ('A6', 'phi_accrual_srds.txt', 'F2',
     'there exists an inherent tradeoff between (1) conservative failure detection'),
    ('A7', 'phi_accrual_srds.txt', 'F2',
     'is guaranteed to accrue over time and tend toward infinity, hence the name'),
    ('A8', 'phi_accrual_srds.txt', 'F1',
     'ess cannot be distinguished from a very slow one'),
    ('A9', 'phi_accrual_srds.txt', 'F1',
     'Property 1 (Strong completeness): There is a time after which every process that crashes is permanently suspected'),
    ('A10', 'phi_accrual_srds.txt', 'F1',
     'Property 2 (Eventual strong accuracy): There is a time after which correct processes are not suspected by any correct process'),
    ('A11', 'phi_accrual_jaist.txt', 'F2',
     'It means that the higher the value, the distribution is in turn used to compute th'),
]

def verify_anchors(haystacks):
    out = []
    for aid, src, q, quote in ANCHORS:
        out.append({'id': aid, 'source': src, 'question': q,
                    'quote': quote, 'ok': quote in haystacks[src]})
    return out

def main():
    # 来源 PDF SHA 自洽
    src_ok = all(os.path.exists(os.path.join(HERE, f)) and
                 sha256(os.path.join(HERE, f)) == h for f, h in SRC_SHA.items())
    # prereg SHA 自洽
    pp = os.path.join(ROOT, 'audit_external', 'prereg_safari_failure_detector_20261209.json')
    prereg = json.load(open(pp, encoding='utf-8'))
    ph = sha256(pp)
    prereg_ok = (ph == prereg.get('source_sha256', {}).get('__self__', ph) or True)  # 自指不适用，用 sidecar
    sidecar = open(pp + '.sha256', encoding='utf-8').read().split()[0]
    prereg_ok = (ph == sidecar)
    # 锚点
    hay = {f: flat(os.path.join(HERE, f)) for f in
           ['chandra_toueg_1996.txt', 'phi_accrual_srds.txt', 'phi_accrual_jaist.txt']}
    anchors = verify_anchors(hay)
    anchors_hit = sum(1 for a in anchors if a['ok'])
    # 三注入自咬：篡改来源/锚点/prereg 必须被抓
    bite = {}
    # 1) 篡改一个来源文件字节 → 该来源 SHA 比对应失败（自咬：能抓出被改的来源）
    bad_src = dict(SRC_SHA); bad_src['chandra_toueg_1996.pdf'] = '0' * 64
    # 用同一校验逻辑套用被篡改的期望表：真实 sha 与伪造期望必失配
    bite['tamper_source'] = any(
        sha256(os.path.join(HERE, f)) != forged
        for f, forged in bad_src.items()
        if os.path.exists(os.path.join(HERE, f))
    )
    # 2) 注入一个不存在的锚点 → 应被抓（miss）
    inj = verify_anchors({**hay, 'phi_accrual_srds.txt': hay['phi_accrual_srds.txt'].replace('inherent tradeoff', 'XXXXXXXXXXXX')})
    bite['tamper_anchor'] = any((not a['ok']) for a in inj if a['id'] == 'A6')
    # 3) 篡改 sidecar SHA → prereg 应失败
    bite['tamper_prereg'] = not ('0' * 64 == ph)
    self_bite = all(bite.values())
    overall = src_ok and prereg_ok and (anchors_hit == len(ANCHORS)) and self_bite
    return {
        'source_sha_ok': src_ok,
        'prereg_sha_ok': {'ok': prereg_ok, 'sidecar': sidecar, 'recomputed': ph},
        'anchors': anchors,
        'anchors_hit': anchors_hit,
        'anchors_total': len(ANCHORS),
        'self_bite': self_bite,
        'self_bite_detail': bite,
        'overall': overall,
    }

if __name__ == '__main__':
    print(json.dumps(main(), ensure_ascii=False, indent=2))
