"""Ollama 없이 전체 흐름 보기:  python examples/demo_fake_model.py"""
from pathlib import Path

from krredact import FakeModel, ask

text = (Path(__file__).parent / "sample_inquiry.txt").read_text(encoding="utf-8")
model = FakeModel()
reply, sent, red = ask(model, text)
print("=== 모델이 받은 글(가려진 것) ===\n" + sent)
print("=== 모델 답변(되돌리기 전) ===\n" + model.chat(sent))
print("=== 되돌린 답변 ===\n" + reply)
print("=== 찾은 것(원문 없음) ===")
for r in red.report():
    print(f"  {r['kind']:6s} {r['confidence']:6s} {r['reason']}")
