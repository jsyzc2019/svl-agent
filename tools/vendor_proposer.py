#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S816 外部模型提议器（能力层；输出不进入判定链）。

纪律（继承 audit_*/call_vendor.py 范式）：
- 凭据仅从用户上传区的文件读入内存，绝不打印、绝不写盘、绝不入仓、绝不出现在提示词或留痕里；
- 干净 context：每次调用只发本次 prompt，不带历史；
- 失败记 failed/unavailable 与原因，绝不伪造建议，绝不阻塞确定性判定链；
- 留痕只含 prompt 哈希、模型、HTTP 状态、耗时与建议文本摘要，不含 key。

外部模型只提供"建议"，采纳由确定性验证 + 真实跨夜 held-out 差分决定。
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SCHEMA = "vendor-proposer/v1"
UPLOAD_DIR = Path("/root/uploads")
CHANNELS = {
    "deepseek": {
        "base": "https://api.deepseek.com/v1",
        "key_file": UPLOAD_DIR / "1796195399347339910-svl-ds-api.txt",
        "models": ("deepseek-chat", "deepseek-flash"),
    },
    "openrouter": {
        "base": "https://openrouter.ai/api/v1",
        "key_file": UPLOAD_DIR / "1796195399374543656-OpenRouter-api.txt",
        "models": ("deepseek/deepseek-chat", "qwen/qwen-2.5-72b-instruct"),
    },
}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _read_key(channel: str) -> str:
    path = CHANNELS[channel]["key_file"]
    return path.read_text(encoding="utf-8").strip()


def channel_status(channel: str = "deepseek", *, timeout: float = 30.0) -> dict:
    """一手探测通道可达性；失败如实返回状态，不伪造。"""
    try:
        key = _read_key(channel)
    except OSError as e:
        return {"channel": channel, "status": "NO_KEY", "detail": type(e).__name__}
    if not key:
        return {"channel": channel, "status": "NO_KEY", "detail": "empty_key_file"}
    body = json.dumps({"model": CHANNELS[channel]["models"][0],
                       "messages": [{"role": "user", "content": "ping"}],
                       "max_tokens": 4}).encode()
    req = urllib.request.Request(CHANNELS[channel]["base"] + "/chat/completions", data=body,
                                 headers={"Authorization": "Bearer " + key,
                                          "Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode())
            return {"channel": channel, "status": "AVAILABLE", "http": r.status,
                    "model": d.get("model"), "latency_sec": round(time.time() - t0, 3)}
    except urllib.error.HTTPError as e:
        detail = e.read()[:200].decode("utf-8", "replace")
        return {"channel": channel, "status": "UNAVAILABLE", "http": e.code,
                "detail": detail, "latency_sec": round(time.time() - t0, 3)}
    except Exception as e:
        return {"channel": channel, "status": "UNAVAILABLE",
                "detail": type(e).__name__ + ":" + str(e)[:120],
                "latency_sec": round(time.time() - t0, 3)}


def _extract_message_text(choice: dict) -> tuple | str:
    """从 choice 提取可读文本：content 优先，缺失时回退推理字段。

    DeepSeek 真实响应的推理字段名为 reasoning_content（§4S840 实测），部分厂商用
    reasoning；两者都兼容。返回 (text, source)；source in {"content","reasoning","none"}。
    """
    msg = choice.get("message") or {}
    content = msg.get("content")
    if isinstance(content, str) and content.strip():
        return content, "content"
    for field in ("reasoning_content", "reasoning"):
        val = msg.get(field)
        if isinstance(val, str) and val.strip():
            return val, "reasoning"
    return None, "none"


def propose(prompt: str, *, channel: str = "deepseek", model: str | None = None,
            purpose: str = "", timeout: float = 60.0, max_tokens: int = 700) -> dict:
    """向外部模型请求建议；返回结构化结果，失败不伪造。"""
    if channel not in CHANNELS:
        raise ValueError("未知通道: " + str(channel))
    models = CHANNELS[channel]["models"]
    use_model = model or models[0]
    t0 = time.time()
    out = {
        "schema": SCHEMA, "channel": channel, "model": use_model,
        "purpose": purpose, "prompt_sha256": _sha(prompt),
        "prompt_chars": len(prompt), "status": "failed", "text": None,
        "error": None, "http": None, "latency_sec": 0.0, "in_judgement_chain": False,
    }
    try:
        key = _read_key(channel)
    except OSError as e:
        out["status"] = "no_key"
        out["error"] = type(e).__name__
        return out
    if not key:
        out["status"] = "no_key"
        out["error"] = "empty_key_file"
        return out
    body = json.dumps({
        "model": use_model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens, "temperature": 0.0,
    }).encode()
    req = urllib.request.Request(CHANNELS[channel]["base"] + "/chat/completions", data=body,
                                 headers={"Authorization": "Bearer " + key,
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode())
            choice = (d.get("choices") or [{}])[0]
            out["finish_reason"] = choice.get("finish_reason")
            out["usage"] = {k: d.get("usage", {}).get(k) for k in
                            ("prompt_tokens", "completion_tokens", "total_tokens")
                            if isinstance(d.get("usage"), dict)}
            content, text_source = _extract_message_text(choice)
            out["text_source"] = text_source
            if text_source != "content":
                out["code_source"] = "reasoning_fallback"
            out["http"] = r.status
            out["text"] = content if isinstance(content, str) else None
            out["status"] = "ok" if out["text"] else "empty_response"
            out["model"] = d.get("model") or use_model
            out["usage_keys"] = sorted((d.get("usage") or {}).keys())
    except urllib.error.HTTPError as e:
        out["status"] = "unavailable"
        out["http"] = e.code
        out["error"] = e.read()[:200].decode("utf-8", "replace")
    except Exception as e:
        out["status"] = "unavailable"
        out["error"] = type(e).__name__ + ":" + str(e)[:120]
    out["latency_sec"] = round(time.time() - t0, 3)
    return out


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="外部模型提议器（能力层；不进入判定链）")
    ap.add_argument("--channel", default="deepseek", choices=sorted(CHANNELS))
    ap.add_argument("--status", action="store_true", help="只读探测通道可达性")
    ap.add_argument("--prompt-file", default=None)
    ap.add_argument("--prompt", default=None)
    ap.add_argument("--purpose", default="")
    args = ap.parse_args(argv)
    if args.status or not (args.prompt or args.prompt_file):
        print(json.dumps(channel_status(args.channel), ensure_ascii=False, indent=2))
        return 0
    prompt = args.prompt
    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    res = propose(prompt, channel=args.channel, purpose=args.purpose)
    print(json.dumps({k: v for k, v in res.items() if k != "text"}, ensure_ascii=False, indent=2))
    if res.get("text"):
        print("--- text ---")
        print(res["text"])
    return 0 if res["status"] == "ok" else 2


if __name__ == "__main__":
    sys.exit(main())
