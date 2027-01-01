#!/usr/bin/env python3
"""每日探测：拉取开源中转站数据集(MIT, adsorgcn/zzzlist) 的 547 家名单与价格，
再逐家实测官网可达性与延迟，合并输出 data/latest.json 供静态站渲染。
用法: python3 probe.py [--limit N] [--workers N] [--out PATH]
仅用标准库，GitHub Actions 里无需 pip install。
"""
import argparse, concurrent.futures, json, time, urllib.request, urllib.error
from datetime import datetime, timezone
from pathlib import Path

DATASET_URL = "https://raw.githubusercontent.com/adsorgcn/zzzlist/main/data/relays-index.json"
DEFAULT_OUT = Path(__file__).parent / "data" / "latest.json"
UA = {"User-Agent": "TokenRankProbe/0.2 (+daily uptime check)"}

# 静态站需要的字段（瘦身，避免 latest.json 过大）
KEEP_FIELDS = [
    "slug", "brand", "domain", "url", "region", "panel",
    "age_days", "cert_since", "model_count", "families",
    "has_public_pricing", "has_uncensored",
    "claude_in_usd", "claude_out_usd", "gpt_in_usd", "gpt_out_usd",
    "deepseek_in_usd", "sample_prices",
    "rank_score", "quality_score", "subscores",
    "probe_ok", "latency_ms", "global_rank",
]

def fetch_dataset(retries=3):
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(DATASET_URL, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # 网络抖动重试
            last_err = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"数据集拉取失败（重试 {retries} 次）: {last_err}")

def probe_one(relay):
    url = relay.get("url") or f"https://{relay['domain']}/"
    start = time.time()
    result = {"domain": relay["domain"], "probe_url": url}
    try:
        req = urllib.request.Request(url, headers=UA, method="GET")
        with urllib.request.urlopen(req, timeout=10) as r:
            r.read(2048)
            result.update(ok=True, status=r.status)
    except urllib.error.HTTPError as e:
        # 有 HTTP 响应说明站点活着（如 403 防爬），不算宕机
        result.update(ok=True, status=e.code)
    except Exception as e:
        result.update(ok=False, status=None, error=type(e).__name__)
    result["latency_ms"] = round((time.time() - start) * 1000, 1)
    result["probed_at"] = datetime.now(timezone.utc).isoformat()
    return result

def main():
    ap = argparse.ArgumentParser(description="AI中转站每日探测")
    ap.add_argument("--limit", type=int, default=0, help="只测前 N 家（0=全部 547 家）")
    ap.add_argument("--workers", type=int, default=32, help="并发数")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="输出路径")
    args = ap.parse_args()

    data = fetch_dataset()
    all_relays = data["relays"]
    relays = all_relays[: args.limit] if args.limit else all_relays
    print(f"数据集生成于 {data['generated_at']}，共 {len(all_relays)} 家，本次实测 {len(relays)} 家")

    started = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        probes = {p["domain"]: p for p in ex.map(probe_one, relays)}

    merged = []
    for relay in relays:
        slim = {k: relay.get(k) for k in KEEP_FIELDS}
        slim["our_probe"] = probes[relay["domain"]]
        merged.append(slim)
    merged.sort(key=lambda r: -(r.get("rank_score") or 0))

    ok = sum(1 for m in merged if m["our_probe"]["ok"])
    pricing = sum(1 for m in merged if m.get("has_public_pricing"))
    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_generated_at": data["generated_at"],
        "source": "adsorgcn/zzzlist open dataset (MIT) + our daily reachability probe",
        "total": len(merged),
        "reachable": ok,
        "pricing_public": pricing,
        "relays": merged,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"可达 {ok}/{len(merged)}，价格公开 {pricing} 家，耗时 {time.time()-started:.0f}s，已写入 {args.out}")

if __name__ == "__main__":
    main()
