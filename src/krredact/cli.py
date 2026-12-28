"""명령줄: krredact scan|redact|chat"""
from __future__ import annotations

import argparse
import json
import sys

from .models import FakeModel, OllamaClient, ask
from .redactor import redact


def _read(path: str) -> str:
    return sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()


def _common(p):
    p.add_argument("file", nargs="?", default="-", help="입력 파일(기본: 표준 입력)")
    p.add_argument("--names", choices=["context", "off"], default="context", help="이름 후보 찾기(기본 context)")
    p.add_argument("--strict-rrn", action="store_true", help="주민번호는 검증 숫자가 맞을 때만")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="krredact", description="한국어 개인정보 가림 처리 데모")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="무엇이 걸리는지만 본다(원문 값은 출력하지 않음)"); _common(s)
    r = sub.add_parser("redact", help="가린 글을 출력한다"); _common(r)
    r.add_argument("--style", choices=["token", "mask"], default="token")
    r.add_argument("--mapping", help="표지→원문 매핑을 이 파일에 저장(PC 안에서만 보관)")
    c = sub.add_parser("chat", help="가려서 모델에 보내고 답변을 되돌린다"); _common(c)
    c.add_argument("--model", default="fake", help="fake | ollama:<모델이름>  (예: ollama:llama3.2)")
    c.add_argument("--show-sent", action="store_true", help="모델이 실제로 받은 글을 stderr 에 보인다")
    a = ap.parse_args(argv)
    text = _read(a.file)
    kw = dict(names=a.names, strict_rrn=a.strict_rrn)
    if a.cmd == "scan":
        rep = redact(text, **kw).report()
        json.dump(rep, sys.stdout, ensure_ascii=False, indent=2); print()
        return 0
    if a.cmd == "redact":
        red = redact(text, style=a.style, **kw)
        sys.stdout.write(red.text)
        if a.mapping:
            with open(a.mapping, "w", encoding="utf-8") as f:
                json.dump(red.mapping, f, ensure_ascii=False, indent=2)
        return 0
    model = FakeModel() if a.model == "fake" else OllamaClient(a.model.split(":", 1)[1]) if a.model.startswith("ollama:") else None
    if model is None:
        print("--model 은 fake 또는 ollama:<이름>", file=sys.stderr); return 2
    reply, sent, _ = ask(model, text, **kw)
    if a.show_sent:
        print("--- 모델이 받은 글 ---", file=sys.stderr); print(sent, file=sys.stderr); print("---", file=sys.stderr)
    print(reply)
    return 0
