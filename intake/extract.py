"""PDF の読み取り。Claude API(既定)と、API キーが無い人向けの Claude Code(claude -p)の2通り。"""
from __future__ import annotations

import base64
import json
import re
import subprocess
import tempfile
from pathlib import Path

from .schema import SCHEMA, SYSTEM, USER_TEXT

DEFAULT_MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class ExtractError(RuntimeError):
    pass


def extract_api(pdf_path: Path, client, model: str = DEFAULT_MODEL) -> dict:
    data = base64.standard_b64encode(Path(pdf_path).read_bytes()).decode("ascii")
    resp = client.beta.messages.create(
        model=model,
        max_tokens=16000,  # Opus 5.5 は思考を切れないので余裕を持たせる
        system=SYSTEM,
        betas=[FALLBACK_BETA],
        fallbacks="default",  # 安全側の判定で断られたとき、同じ呼び出しの中で別モデルに回す
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": [
            {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": data}},
            {"type": "text", "text": USER_TEXT},
        ]}],
    )
    if resp.stop_reason in ("refusal", "max_tokens"):
        raise ExtractError(f"読み取りが完了しませんでした(stop_reason={resp.stop_reason})")
    text = next((b.text for b in resp.content if getattr(b, "type", None) == "text"), None)
    if text is None:
        raise ExtractError("応答にテキストがありません")
    return json.loads(text)


def _parse_json_text(text: str) -> dict:
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    raw = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ExtractError(f"JSON として読めませんでした: {e}") from e


def extract_cli(pdf_path: Path, model: str = "opus", timeout: int = 300) -> dict:
    """Claude Code で読み取る。API キーが無くても、Claude Code にログインしていれば動く。"""
    pdf_path = Path(pdf_path).resolve()
    prompt = (f"{SYSTEM}\n\n読み取る PDF: {pdf_path}\n"
              f"Read ツールでこの PDF を開き、次の JSON スキーマに従う JSON オブジェクトだけを返してください。\n"
              f"{json.dumps(SCHEMA, ensure_ascii=False)}")
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--model", model,
           "--allowedTools", "Read", "--add-dir", str(pdf_path.parent),
           "--no-session-persistence"]  # 読み取った個人情報を会話履歴としてディスクに残さない
    # 作業ディレクトリの CLAUDE.md などを読み込ませないよう、一時ディレクトリから呼ぶ
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=tempfile.gettempdir())
    if proc.returncode != 0:
        raise ExtractError(f"claude -p が失敗しました(rc={proc.returncode}): {proc.stderr.strip()[:200]}")
    try:
        body = json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        raise ExtractError("claude -p の出力を読めませんでした") from e
    if body.get("is_error"):
        raise ExtractError(f"claude -p がエラーを返しました: {str(body.get('result'))[:200]}")
    return _parse_json_text(body.get("result") or "")
