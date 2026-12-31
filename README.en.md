[English](README.en.md) | [한국어](README.md)

# local-llm-redaction-demo (`krredact`)

[Repository diagram](docs/구조도.md)

[![test](https://github.com/fieldonelab/local-llm-redaction-demo/actions/workflows/test.yml/badge.svg)](https://github.com/fieldonelab/local-llm-redaction-demo/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)

This standard-library Python demo masks Korean personal information before sending text to a local LLM through Ollama. It restores the original values when the model returns the corresponding placeholders. A fake model runs the full workflow without Ollama. Field One Lab created this example. Test and example numbers are synthetic and have no connection to individuals.

![Original text and the masked input received by the model](docs/redaction-flow.png)

## Quick start

```sh
pip install -e ".[dev]"
pytest -q --cov=krredact
python examples/demo_fake_model.py
```

Detection uses checksums and context. Redaction replaces matches with tokens such as `[이름_1]`. After the model replies, restoration looks up each token in a mapping held on the PC.

## Detection rules

| Field | Matching criteria and supported formats |
|---|---|
| Resident registration number | Calendar-valid birth date and check digit. A hyphenated number with a valid date and a mismatched check digit is a `medium` candidate to accommodate numbers issued since October 2020. Use `--strict-rrn` to exclude it. The parser accepts hyphenated, spaced and unbroken numbers. |
| Business registration number | Check digit, with or without hyphens. |
| Card number | Luhn check on 15 or 16 digits, with spaces, hyphens or no separators. |
| Phone | Mobile, regional, 070 and +82 formats, including spaces, dots, parentheses and unbroken digits. |
| Email | Address format. |
| Bank account | Number pattern plus preceding context such as an account label, deposit instruction or bank name. |
| Name | A common surname after a label such as contact or account holder, or before a title or honorific. Korean particles are allowed. |

Dates, times, comma-separated amounts, versions, IP addresses, Unix timestamps, hashes, UUIDs and serial numbers without the required checksum or context are excluded to reduce false positives. See `tests/test_false_positives.py`.

## Run the demo

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest -q
python examples/demo_fake_model.py
krredact scan examples/sample_inquiry.txt
krredact redact examples/sample_inquiry.txt
krredact chat --model fake --show-sent examples/sample_inquiry.txt
ollama pull llama3.2 && krredact chat --model ollama:llama3.2 examples/sample_inquiry.txt
```

Excerpt from the fake model example (Korean placeholders are part of the output):

```
안녕하세요. 담당자: [이름_1]입니다. (모든 값은 검증식만 맞춘 가짜입니다.)
2024-12-28 발주 건 1,234,567원 입금 확인 부탁드립니다. 입금계좌: 국민은행 [계좌번호_1]
사업자등록번호 [사업자번호_1], 연락처 [전화번호_1] / [전화번호_1], 메일 [이메일_1]
[이름_2] 팀장님께도 전달 부탁드립니다. 서버는 192.168.0.1, 버전 v1.2.3 입니다.
```

Dates, amounts, IP addresses and versions remain visible. Different formats of the same phone number receive the same token.

## Python API

```python
from krredact import redact, ask, FakeModel, OllamaClient
red = redact("담당자: 김민수 010-1234-5678")
red.text  # '담당자: [이름_1] [전화번호_1]'
red.restore("[이름_1] 님께 회신")  # '김민수 님께 회신'
reply, sent, red = ask(FakeModel(), text)
```

## Limitations

- Name detection uses heuristics and frequently misses names without titles, surname-only references, some single-syllable given names and English names. Coverage excludes addresses, standalone birth dates, passport, driver’s license and foreign registration numbers, and IP/location information.
- Bank formats differ, so account numbers require context. Since October 2020 the resident number check digit has not been guaranteed, so medium-confidence candidates can include false positives.
- A token changed or removed by the model cannot be restored. The `--mapping` file contains original values and belongs on the local PC.
- This demo provides no guarantee of complete de-identification or legal compliance. Test it on your own data before operational use.
- `OllamaClient` assumes a local endpoint. A remote URL sends the redacted text to that address.

## Layout and license

Under `src/krredact/`, `validators.py` contains public checksum rules, `detectors.py` handles detection and priorities, `redactor.py` masks, restores and checks for leaks, `models.py` provides the fake model and Ollama client, and `cli.py` provides the command line. See the [benchmark and licensing notes](docs/benchmark.md).

[MIT License](LICENSE) · [Scope of license](NOTICE) · contact@fieldonelab.com · https://fieldonelab.com

When updating the Korean README, update README.en.md in the same change.
