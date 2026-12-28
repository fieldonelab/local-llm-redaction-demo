"""Ollama 가 켜져 있을 때:  ollama pull llama3.2  →  python examples/demo_ollama.py [모델이름]
(기본 http://localhost:11434. 글은 가려진 채로만 모델에 가고, 답변의 표지만 되돌린다.)"""
import sys
from pathlib import Path

from krredact import OllamaClient, ask

text = (Path(__file__).parent / "sample_inquiry.txt").read_text(encoding="utf-8")
model = OllamaClient(sys.argv[1] if len(sys.argv) > 1 else "llama3.2")
prompt = "다음 문의를 두 문장으로 요약하고, 대괄호 표지는 그대로 쓰세요.\n\n" + text
reply, sent, _ = ask(model, prompt)
print(reply)
