#!/usr/bin/env python3.11
"""Extract verbatim anchors from first-hand paper HTML and repo sources, then byte-verify."""
import hashlib
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent

# (id, paragraph_index, exact_substring) — paragraph_index refers to paper_paragraphs.json
PAPER_SPECS = [
    ("A01", 1, "Preventing these failures requires async safety , a new correctness property we define for agent harnesses."),
    ("A02", 2, "motivating a microkernel-like split between unverified harness services and a formally verified harness kernel"),
    ("A03", 6, "across asynchronous events (e.g., cancellations, callbacks, reloads, and crashes), a harness must enforce"),
    ("A04", 7, "verifying monolithic harnesses in place is intractable"),
    ("A05", 12, "private kernel tables behind generation-checked descriptors across four OS-inspired abstractions"),
    ("A06", 13, "decouples immediate logical revocation from asynchronous cleanup and proves end-to-end safety via a three-layer verification architecture in Verus"),
    ("A07", 14, "split-kernel design pairing a shared common vHarness core with thin verified harness-specific kernels"),
    ("A08", 26, "Trustworthy operation under such contention requires async safety"),
    ("A09", 37, "harness services no longer hold or mutate safety-critical control state"),
    ("A10", 37, "all critical state resides inside private kernel memory, and a thin adapter layer (which we call the host shim ) interposes on external I/O boundaries to route control decisions through the kernel."),
    ("A11", 42, "AgentTask (OS process): Tracks an active run or child subagent, maintaining its phase, hierarchical turn/token/cost quotas, and a monotonic epoch counter"),
    ("A12", 44, "ContextSpace (address space): Separates append-only session history from an active prompt view"),
    ("A13", 46, "ActionCap (OS capability / file descriptor): Serves as a single-use, unforgeable token required to invoke any OS tool"),
    ("A14", 48, "ExtensionDomain (kernel module): Tracks dynamic plugin lifecycles, hooks, cleanup handlers, and service dependencies"),
    ("A15", 50, "the host shim redeems right before OS execution if the epoch and argument bytes match"),
    ("A16", 52, "per-session serialization reduces kernel proofs to sequential state-machine refinement in Verus rather than concurrent separation logic"),
    ("A17", 59, "exposes only integer descriptors packing a slot index, object kind, and an 8-bit generation counter"),
    ("A18", 60, "each kernel call runs atomically to completion and returns an explicit action describing the next external step"),
    ("A19", 60, "the host shim (§ 3.1 ) interposes at four external choke points"),
    ("A20", 61, "then reserves task quota and transitions the slot to Issued by returning a single-use ActionCap c bound to its slot generation"),
    ("A21", 63, "services locate candidate byte offsets [ s , e ) [s,e) heuristically while kernel verifies exact span matching and splices replacements on a private in-kernel file buffer"),
    ("A22", 66, "and drops it as a no-op"),
    ("A23", 67, "buffers incoming steering prompts in a private FIFO staging queue ( queue_steer )"),
    ("A24", 68, "flushes length- and checksum-framed records to disk only before irreversible transitions"),
    ("A25", 72, "prepares hot-reloads ( stage_reload ) in a separate shadow table without disturbing active turns"),
    ("A26", 75, "interrupt-safe causal refinement (§ 5.1 ) verify each call and crash recovery in veriPi and veriDSH"),
    ("A27", 81, "without wildcard catch-all arms, so failed calls never drop state silently"),
    ("A28", 86, "once any cancellation, turn boundary, or crash supersedes o e o_{e} between steps i i and j j"),
    ("A29", 87, "committed history grows as an append-only prefix"),
    ("A30", 90, "invoking claim_cap and spawning the OS tool without an intervening await executes as one atomic joint transition"),
    ("A31", 91, "consumed seals retained across modeled crashes to prevent post-crash replay"),
    ("A32", 92, "Our TCB includes Verus/Z3, the Rust-to-Wasm compiler, scalar ABI wrappers, and the checked host/OS boundary."),
    ("A33", 94, "module instantiated once per session over a narrow scalar byte-buffer ABI"),
]

# (id, file, exact_substring) — repo first-hand sources
REPO_SPECS = [
    ("R01", "docs_source/docs_sedsh_ARCHITECTURE.md", "Framed control records carry a byte length and CRC32."),
    ("R02", "docs_source/docs_sedsh_ARCHITECTURE.md", "A writer publishes a checkpoint only after the journal reaches the required sequence."),
    ("R03", "docs_source/docs_sedsh_ARCHITECTURE.md", "The tool pipeline validates the request, invokes hooks and binds the approved bytes to a single-use claim."),
    ("R04", "docs_source/docs_sedsh_ARCHITECTURE.md", "Disposal starts synchronously. Cleanup receipts guard the next generation and missed deadlines quarantine resources."),
    ("R05", "docs_source/docs_sedsh_ARCHITECTURE.md", "A staged replacement stays hidden until publication."),
    ("R06", "docs_source/docs_sedsh_ARCHITECTURE.md", "The kernel and adapter sources are private. This checkout can verify the pinned artifacts but cannot rerun the proofs."),
    ("R07", "docs_source/docs_sedsh_ARCHITECTURE.md", "A checksum detects mismatches within a checkout."),
    ("R08", "docs_source/docs_SECURITY_DIFFERENCES.md", "A cancelled turn loses authority to start new work. An operation already issued to the operating system may still complete."),
    ("R09", "docs_source/docs_SECURITY_DIFFERENCES.md", "Treat native plugins, shell commands and host credentials as trusted."),
    ("R10", "docs_source/docs_UPSTREAM_SYNC.md", "Accept only a compiled distribution with the approved Wasm digest and adapter inventory."),
    ("R11", "sources/apps_cli_src_kernel.ts", "if (digest !== kernelReceipt.sha256"),
    ("R12", "sources/vendor_vharness-dist_sdk_dsh_wasm-manifest.json", "4103c7928065dc27773b42233f013c89d9dd7a9775fdb740e01c7b454c4ff41e"),
    ("R13", "sources/packages_core_agent-loop_src_agent.ts", "cancelChildEpochs(this.session)"),
    ("R14", "sources/scripts_sedsh_prepare.mjs", "export function kernelBytes()"),
]


def norm(s: str) -> str:
    s = " ".join(s.split())
    s = re.sub(r"\s+([,.;:()\[\]{}])", r"\1", s)
    s = re.sub(r"([,.;:()\[\]{}])\s+", r"\1", s)
    return s


def main():
    paras = json.loads((ROOT / "paper_paragraphs.json").read_text(encoding="utf-8"))
    html_text = BeautifulSoup((ROOT / "html_v1.html").read_text(encoding="utf-8"), "html.parser").get_text(" ", strip=True)
    html_norm = norm(html_text)
    anchors = []
    for aid, idx, quote in PAPER_SPECS:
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
    print(f"ANCHORS VERIFIED {len(anchors)}/{len(PAPER_SPECS)+len(REPO_SPECS)} sha8={digest[:8]}")


if __name__ == "__main__":
    main()
