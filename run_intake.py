"""届出 PDF を読み取り、人事マスタとの差分と取り込み用 CSV を作る。

    python run_intake.py                    # Claude API で読み取る(ANTHROPIC_API_KEY など)
    python run_intake.py --backend cli      # Claude Code(claude -p)で読み取る
    python run_intake.py --from-json        # 同梱の読み取り結果から出力だけ作り直す(API 不要)
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from intake.extract import DEFAULT_MODEL, extract_api, extract_cli
from intake.pipeline import rerun_from_json, run

ROOT = Path(__file__).parent


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--forms", default=ROOT / "samples" / "forms", type=Path)
    ap.add_argument("--master", default=ROOT / "samples" / "master.csv", type=Path)
    ap.add_argument("--out", default=ROOT / "out", type=Path)
    ap.add_argument("--backend", choices=["api", "cli"], default="api")
    ap.add_argument("--model", default=None, help=f"API の既定は {DEFAULT_MODEL}、cli の既定は opus")
    ap.add_argument("--today", type=date.fromisoformat, default=None,
                    help="日付の範囲チェックの基準日(YYYY-MM-DD)。既定は今日 / --from-json では保存時の基準日")
    ap.add_argument("--from-json", nargs="?", const=ROOT / "out" / "results.json", type=Path, default=None)
    a = ap.parse_args()

    if a.from_json:
        results = rerun_from_json(a.from_json, a.master, a.out, a.today)
    else:
        if a.backend == "api":
            import anthropic
            client = anthropic.Anthropic()
            model = a.model or DEFAULT_MODEL
            extractor = lambda p: extract_api(p, client, model)  # noqa: E731
        else:
            model = a.model or "opus"
            extractor = lambda p: extract_cli(p, model)  # noqa: E731
        results = run(a.forms, a.master, a.out, extractor, a.today or date.today(),
                      on_progress=lambda name: print(f"  読み取り済み: {name}", flush=True))
    ok = sum(r.importable for r in results)
    print(f"取り込み可 {ok}件 / 要確認 {len(results) - ok}件 → {a.out}/report.html, master_update.csv")


if __name__ == "__main__":
    main()
