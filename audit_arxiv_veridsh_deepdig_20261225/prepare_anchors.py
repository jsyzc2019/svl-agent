#!/usr/bin/env python3.11
"""Deep-dig verbatim anchors: paper HTML paragraphs + new first-hand repo sources."""
import hashlib
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
PAPER = ROOT.parent / "audit_arxiv_veridsh_20261225"

# (id, paragraph_index, exact_substring) — paper_paragraphs.json from first round
PAPER_SPECS = [
    ("P01", 53, "per-call atomicity inside the kernel does not make an external multi-call turn atomic"),
    ("P02", 59, "permanently retires the slot at 255"),
    ("P03", 61, "vHarness allocates a private continuation slot in its arena that advances through three states"),
    ("P04", 63, "services locate candidate byte offsets [ s , e ) [s,e) heuristically while kernel verifies exact span matching"),
    ("P05", 63, "services locate candidate byte offsets [ s , e ) [s,e) heuristically while kernel verifies exact span matching and splices replacements on a private in-kernel file buffer"),
    ("P06", 63, "stages the patched buffer to a same-directory temporary file with fdatasync and re-verifies target (inode, SHA-256) right before an atomic rename"),
    ("P07", 68, "flushes length- and checksum-framed records to disk only before irreversible transitions"),
    ("P08", 68, "recovery truncates any partially written tail record to the last intact synced entry and replays the log"),
    ("P09", 80, "S com S_{\\text{com}} holds settled prompt spans, settled quotas, and active plugin graphs"),
    ("P10", 81, "without wildcard catch-all arms, so failed calls never drop state silently"),
    ("P11", None, "𝛼 (recover(journal(𝑘𝑟 ))) = 𝛼 (𝑘𝑟 )"),
    ("P12", 82, "retiring a ticket’s arena generation on use prevents duplicate settlement even within a live origin"),
    ("P13", 87, "settled plus reserved usage across all five quota dimensions (turns, tokens, cost, calls, and children) respects session and epoch limits"),
    ("P14", 87, "Verus proves 3 3 - and 4 4 -step reactivation traces returning Pending and Disposed plugins to Active"),
    ("P15", 91, "Composition narrows the host shim’s responsibility to 13 13 local adapter safety rules across four roles"),
    ("P16", 91, "enforcing disposer timeout quarantine ( D1 ), length- and checksum-framed journal recovery ( D2 ), and conditional CAS file rename ( D3"),
    ("P17", 91, "consumed seals retained across modeled crashes to prevent post-crash replay"),
    ("P18", 92, "closed spec fn visibility firewalls"),
    ("P19", 95, "LLMs draft local proofs well, yet often weaken postconditions just to pass checks."),
    ("P20", 95, "using AI only for coding, proof hints, and prose polishing under line-by-line review"),
    ("P21", 127, "Without modifying a single test assertion"),
    ("P22", 128, "63 63 executable failure-reproduction scenarios spanning G1"),
]

REPO_SPECS = [
    ("S01", "first_hand/scripts_sedsh_runtime.mjs", "const pin = 'd6754cef915a348c56d2dfd98a1f6fe36d0146f0fccc17219b83f55b93a09c46'"),
    ("S02", "first_hand/scripts_sedsh_runtime.mjs", "if (sha(lock) !== pin) throw new Error('Unexpected veriDSH runtime inventory')"),
    ("S03", "first_hand/scripts_sedsh_runtime.mjs", "if (!info.isFile() || !allowed.delete(path)) throw new Error('Unexpected runtime file ' + path)"),
    ("S04", "first_hand/scripts_sedsh_runtime.mjs", "if (data.includes('sourceMappingURL') || data.includes('sourcesContent')) throw new Error('Embedded source map in ' + path)"),
    ("S05", "first_hand/scripts_sedsh_runtime.mjs", "if (allowed.size) throw new Error('Missing runtime files ' + [...allowed].join(', '))"),
    ("S06", "first_hand/scripts_sedsh_runtime.mjs", "if (manifest.format !== 1 || manifest.endpoint !== 'vh_dsh' || bytes.length !== manifest.bytes || sha(bytes) !== manifest.sha256)"),
    ("S07", "first_hand/scripts_sedsh_runtime.mjs", "if (WebAssembly.Module.imports(module).length) throw new Error('Unexpected Wasm imports')"),
    ("S08", "first_hand/scripts_sedsh_runtime.mjs", "for (const name of ['input_clear', 'input_byte', 'execute', 'output_byte'])"),
    ("S09", "first_hand/scripts_sedsh_runtime.mjs", "if (!lstatSync(dist).isDirectory() || existsSync(join(dist, '../vharness'))) throw new Error('Unexpected SDK checkout')"),
    ("S10", "first_hand/packages_util_file-operations_tests_verified-publish.spec.ts", "it.each(['replace', 'modify', 'wrong digest'])('refuses a changed edit basis before publication (%s)'"),
    ("S11", "first_hand/packages_util_file-operations_tests_verified-publish.spec.ts", "}, { ...env, hooks: { inspectTemp } })).rejects.toMatchObject({ code: 'FS_STALE_VERSION' })"),
    ("S12", "first_hand/packages_util_file-operations_tests_verified-publish.spec.ts", "expect(await fs.readdir(cwd)).toEqual(['target'])"),
    ("S13", "first_hand/scripts_sedsh_spill.spec.ts", "it('authorizes only the issuing session to read the saved spill through the tool pipeline'"),
    ("S14", "first_hand/scripts_sedsh_spill.spec.ts", "expect((await call(owner)).isError).toBe(false)"),
    ("S15", "first_hand/scripts_sedsh_spill.spec.ts", "expect((await call(other)).isError).toBe(true)"),
    ("S16", "first_hand/scripts_sedsh_spill.spec.ts", "expect((await call(owner, 'write')).isError).toBe(true)"),
    ("S17", "first_hand/scripts_sedsh_spill.spec.ts", "expect((await call(owner, 'read', locator + '.other')).isError).toBe(true)"),
    ("S18", "first_hand/scripts_sedsh_spill.spec.ts", "await symlink(locator + '.other', locator)"),
    ("S19", "first_hand/.github_workflows_veridsh-ci.yml", "- run: pnpm vh:smoke"),
    ("S20", "first_hand/.github_workflows_veridsh-ci.yml", "upstream_suite:"),
    ("S21", "first_hand/.github_workflows_veridsh-ci.yml", "packages/util/file-operations/tests/verified-publish.spec.ts"),
    ("S22", "first_hand/packages_core_session-store_src_tool-history.ts", "Tracks historical tool declarations independently of loaded capabilities. Transitions mutate a private"),
    ("S23", "first_hand/packages_session_session-persistence-jsonl_src_generation.ts", "Durable whole-generation publication for JSONL Session artifacts."),
    ("S24", "first_hand/packages_session_session-persistence-jsonl_src_generation.ts", "historical session generation changed during migration"),
]


def norm(s: str) -> str:
    s = " ".join(s.split())
    s = re.sub(r"\s+([,.;:()\[\]{}])", r"\1", s)
    s = re.sub(r"([,.;:()\[\]{}])\s+", r"\1", s)
    return s


def main():
    paras = json.loads((PAPER / "paper_paragraphs.json").read_text(encoding="utf-8"))
    html_text = BeautifulSoup((PAPER / "html_v1.html").read_text(encoding="utf-8"), "html.parser").get_text(" ", strip=True)
    html_norm = norm(html_text)
    anchors = []
    pdf_text = (ROOT / "paper_v1.txt").read_text(encoding="utf-8")
    for aid, idx, quote in PAPER_SPECS:
        if idx is None:
            assert quote in pdf_text, f"{aid}: substring not in PDF text"
            anchors.append({"id": aid, "source": "pdf", "locator": "paper_v1.txt", "quote": quote})
            continue
        assert quote in paras[idx]["text"], f"{aid}: substring not in paragraph {idx}"
        assert norm(quote) in html_norm, f"{aid}: normalized quote not in HTML"
        anchors.append({"id": aid, "source": "paper", "locator": f"paper_paragraphs.json[{idx}]", "quote": quote})
    for aid, fname, quote in REPO_SPECS:
        txt = (ROOT / fname).read_text(encoding="utf-8")
        assert quote in txt, f"{aid}: substring not in {fname}"
        anchors.append({"id": aid, "source": "repo", "locator": fname, "quote": quote})
    (ROOT / "anchors.json").write_text(json.dumps(anchors, ensure_ascii=False, indent=2), encoding="utf-8")
    digest = hashlib.sha256((ROOT / "anchors.json").read_bytes()).hexdigest()
    (ROOT / "anchors.json.sha256").write_text(digest + "  anchors.json\n", encoding="utf-8")
    print(f"DEEPDIG ANCHORS VERIFIED {len(anchors)}/{len(PAPER_SPECS)+len(REPO_SPECS)} sha8={digest[:8]}")


if __name__ == "__main__":
    main()
