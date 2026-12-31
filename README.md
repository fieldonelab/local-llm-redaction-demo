[English](README.en.md) | [한국어](README.md)

# local-llm-redaction-demo (`krredact`)

[저장소 구조도](docs/구조도.md)

[![test](https://github.com/fieldonelab/local-llm-redaction-demo/actions/workflows/test.yml/badge.svg)](https://github.com/fieldonelab/local-llm-redaction-demo/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)

로컬 LLM(Ollama)에 글을 보내기 전에 **한국어 개인정보를 가리고**, 답변의 표지를 **되돌리는** 데모입니다. 의존 라이브러리 없이(표준 라이브러리만) 동작하고, **Ollama 없이도 가짜 모델로 전체 흐름을 돌려 볼 수 있습니다.**

> 필드원랩이 직접 만든 **견본**입니다. 시험·예제의 번호는 모두 **검증식만 맞춘 가짜 생성값**이며 특정인과 무관합니다.

![원문(왼쪽)과 모델이 받는 글(오른쪽): 개인정보만 표지로 바뀜 — 모든 값은 가짜](docs/redaction-flow.png)

**3줄로 재현**

```sh
pip install -e ".[dev]"
pytest -q --cov=krredact   # 시험 + 커버리지
python examples/demo_fake_model.py   # Ollama 없이 전체 흐름
```

```
 글 ──► detect(찾기) ──► redact(표지로 바꾸기) ──► [모델] ──► restore(표지→원문) ──► 답변
        검증식·맥락        [이름_1] [주민번호_1]     Ollama / 가짜        PC 안의 매핑으로만
```

## 무엇을 찾나

| 종류 | 근거 | 변형 표기 |
|---|---|---|
| 주민번호 | 생년월일 달력 검사 + 검증 숫자. 검증 숫자가 안 맞아도 하이픈·생년월일이 맞으면 `medium`(2020-10 이후 발급분 대비), `--strict-rrn` 이면 제외 | `000101-3991234`, `000101 3991234`, `0001013991234` |
| 사업자번호 | 검증 숫자 | `999-12-34561`, `9991234561` |
| 카드번호 | Luhn + 15·16자리 | `4111 1111 1111 1111`, `-` 구분, 붙여쓰기 |
| 전화번호 | 형식(휴대폰·지역·070·+82) | `010-1234-5678`, 공백·점, 붙여쓰기, `+82 10-…`, `(02) 123-4567` |
| 이메일 | 형식 | |
| 계좌번호 | 숫자 형식 **+ 앞의 맥락**(계좌·입금·은행 이름) | `국민은행 000-000000-00-000` |
| 이름 | 라벨(성명·담당자·예금주…) 뒤 또는 호칭(님·씨·팀장·고객님…) 앞 + 흔한 성. 조사 허용 | `담당자: 김민수입니다`, `박지훈 팀장님께도` |

**찾지 않는 것(오탐 방지):** 날짜·시각, 금액(쉼표), 버전, IP, 유닉스 시각, 해시·UUID, 13자리 일련번호처럼 검증식·맥락이 맞지 않는 숫자. `tests/test_false_positives.py` 에 목록이 있습니다.

## 써 보기

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest -q                                          # 78개
python examples/demo_fake_model.py                 # Ollama 없이 전체 흐름
krredact scan examples/sample_inquiry.txt          # 무엇이 걸렸는지(원문 값 없이)
krredact redact examples/sample_inquiry.txt        # 가린 글
krredact chat --model fake --show-sent examples/sample_inquiry.txt
ollama pull llama3.2 && krredact chat --model ollama:llama3.2 examples/sample_inquiry.txt   # Ollama 가 켜져 있을 때
```

예제 출력(가짜 모델, 일부):

```
안녕하세요. 담당자: [이름_1]입니다. (모든 값은 검증식만 맞춘 가짜입니다.)
2024-12-28 발주 건 1,234,567원 입금 확인 부탁드립니다. 입금계좌: 국민은행 [계좌번호_1]
사업자등록번호 [사업자번호_1], 연락처 [전화번호_1] / [전화번호_1], 메일 [이메일_1]
[이름_2] 팀장님께도 전달 부탁드립니다. 서버는 192.168.0.1, 버전 v1.2.3 입니다.
```

날짜·금액·IP·버전은 그대로, 개인정보만 표지로 바뀝니다. 같은 번호의 다른 표기(`010-…`·`+82 10-…`)는 같은 표지입니다.

## 파이썬에서

```python
from krredact import redact, ask, FakeModel, OllamaClient
red = redact("담당자: 김민수 010-1234-5678")
red.text                       # '담당자: [이름_1] [전화번호_1]'
red.restore("[이름_1] 님께 회신")   # '김민수 님께 회신'
reply, sent, red = ask(FakeModel(), text)   # 가림 → 모델 → 되돌리기. 보내기 전 원문이 남았는지 확인(assert_no_leak)
```

## 한계 — 꼭 읽으세요

- **완전한 비식별이 아닙니다.** 이름은 휴리스틱(라벨·호칭·흔한 성 목록)이라 **놓치는 경우가 많습니다**(예: 호칭 없는 이름, 성만 있는 「김 대리」, 외자 이름의 일부, 영문 이름). 주소·생년월일 단독·여권·운전면허·외국인등록번호·IP/위치는 다루지 않습니다.
- 계좌번호는 은행마다 형식이 달라 **맥락이 없으면 찾지 않습니다**. 주민번호는 2020-10 이후 검증 숫자가 보장되지 않아 `medium` 후보가 섞일 수 있습니다.
- 모델이 표지를 바꿔 쓰거나 지우면 되돌리기가 안 됩니다. 매핑(`--mapping`)은 원문을 담고 있으므로 PC 안에서만 보관하세요.
- 법적 적합성(개인정보 보호법 등)을 보증하지 않습니다. 실제 업무에 쓰기 전에 자체 자료로 시험하고 검토하세요.
- `OllamaClient` 는 로컬 주소를 쓰는 것을 전제로 합니다(원격 주소를 주면 가려진 글이 그곳으로 갑니다).

## 구성

`src/krredact/` — `validators.py`(공개 검증식) · `detectors.py`(찾기·우선순위) · `redactor.py`(가림·되돌리기·누출 확인) · `models.py`(FakeModel·OllamaClient) · `cli.py`. 벤치마킹과 라이선스: [docs/benchmark.md](docs/benchmark.md).

## 라이선스

[MIT](LICENSE)(적용 범위 안내: [NOTICE](NOTICE)). 문의: contact@fieldonelab.com · https://fieldonelab.com

한국어 README를 고치면 README.en.md도 함께 고칩니다.
