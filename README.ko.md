# Mastery Ledger

[English](README.md) · 한국어

[![test](https://github.com/CUTEKOREA/mastery-ledger/actions/workflows/test.yml/badge.svg)](https://github.com/CUTEKOREA/mastery-ledger/actions/workflows/test.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776ab) ![No dependencies](https://img.shields.io/badge/dependencies-none-6e7781) ![License: MIT](https://img.shields.io/badge/license-MIT-6e7781)

**학습자가 직접 한 말을 스크립트가 세션 로그에서 찾았을 때만 승급됩니다.**

Claude Code와 Codex용 소크라테스식 튜터 스킬입니다. [socratic-tutor](https://github.com/janestreet/agent_skills)처럼 한 번에 질문 하나로 가르치고, 여기에 세션을 넘어 무엇을 아는지 기억하는 원장을 더했습니다. 서로 다른 때에 도움 없이 한 정확한 답 두 개로 받칠 수 없는 승급은 스크립트가 거절합니다.

![데모: 튜터 말을 따라 한 답은 근거에서 빠지고 바꿔 말한 인용은 거절되며, 답 하나로는 부족하며, 다른 세션의 답 두 개가 모이면 승급된다](docs/images/demo.svg)

1분이면 직접 돌려 볼 수 있습니다. 모델·API 키·설치가 필요 없고, 임시 폴더 밖에는 아무것도 쓰지 않습니다.

```sh
git clone https://github.com/CUTEKOREA/mastery-ledger && cd mastery-ledger && python3 scripts/demo.py
```

설치한 뒤 에이전트에게 가르쳐 달라고 하면 됩니다.

```sh
git clone https://github.com/CUTEKOREA/mastery-ledger ~/.claude/skills/mastery-ledger   # Claude Code
git clone https://github.com/CUTEKOREA/mastery-ledger ~/.codex/skills/mastery-ledger    # Codex
```

```text
파이썬 클로저가 반복문 변수를 어떻게 잡는지 가르쳐 줘
SQL GROUP BY 퀴즈 내 줘, 아는 것 같아
복습할 것 보여 줘
```

**효과가 있나요?** 가상 학습자 대화 48개(학습자 페르소나 8개 × 반복 3회 × 스킬 2개, 같은 하네스에서 socratic-tutor와 비교)에서 심어 둔 오개념 30개 중 21개를 바로잡았고 socratic-tutor는 12개였습니다. 차이는 0.3, 95% 구간은 [0.125, 0.481]입니다. 나머지 지표 5개는 표본 오차를 넘는 차이가 없었습니다. 가상 학습자 결과이므로 사람이 더 배운다는 증거가 아니라 회귀 검사입니다. 자세한 내용은 [벤치](#벤치)에 있습니다.

## socratic-tutor와 비교

| 기능 | socratic-tutor (`janestreet/agent_skills`) | mastery-ledger |
|---|---|---|
| 상태 보존 | 붙여 넣는 `save state` / `resume from:` 블록 | `.ledger/`의 주제별 파일 |
| 승급 근거 | 독립 확인 두 번 이상, 그중 한 번은 자발적 회상이라는 프롬프트 규칙 | 서로 다른 시점의 정답 두 개를 무힌트·로그 대조 조건으로 검사하는 스크립트 게이트 |
| 인용 검증 | 학습자 인용 저장·로그 검사 스크립트 없음 | 유니코드·공백 정규화 후 원문 일치 검사, 승급·감사 때 재검사 |
| 미확인 칸 | 진단으로 레벨 배치 | 명시적 `unverified` 상태와 `null` 레벨 |
| 복습 큐 | 간격을 둔 재시험, 복습 실패 시 레벨 하향 | 날짜별 큐, 다음 변형문제 저장, 만기 복습 오답 시 자동 강등 |
| 튜터 오류 처리 | 제공된 스킬에 전용 절차 없음 | 문항당 한 번 채점 보류, 별도 검증, 튜터 정정 분리 기록 |
| 예시 ↔ 질문 전환 | 반복 실패 후 설명하고 즉시 재시험 | 문항별 예제 사다리, 도움받은 답은 hinted로 기록 |
| 자료 인용 | 위치 인용을 요구하는 명시적 규칙 없음 | 설명마다 제공 자료의 위치 인용, 자료 밖 설명은 별도 표시 |
| 내보내기 | 붙여 넣는 상태 블록 | 복습 체크리스트와 Anki CSV |
| 측정 하네스 | 이 저장소에서 비교 기준으로 포함 | 공통 시뮬레이터 하네스, 인용 감사, 대화 지표 |

질문 방식과 엄격 채점 규칙은 socratic-tutor에서 계승했습니다. socratic-tutor는 이미 한 번에 질문 하나를 던지고, 추론을 확인하며, 부분 정답을 정답으로 처리하지 않고, 수행으로 숙련을 입증하게 합니다.

## 요구 사항

스크립트는 Python 3.9+의 표준 라이브러리만 사용합니다. 튜터링은 에이전트 호스트에서 실행하며, 벤치에는 로그인된 `claude` CLI가 추가로 필요합니다.

에이전트에게 주제를 가르치거나, 퀴즈·훈련·복습을 진행해 달라고 요청하세요. 일회성 설명 요청에는 튜터링 루프를 시작하지 않습니다.

## 동작 방식

### 원장과 학습 루프

주제마다 `.ledger/<topic>.json`에 UTF-8 JSON 파일을 둡니다. `--dir` 또는 `MASTERY_LEDGER_DIR`로 위치를 바꿀 수 있습니다. 하위 기술, 레벨, 학습자 인용, 오개념 가설, 세션, 복습일, 다음 변형문제, 튜터 정정, 레벨 변경 이력을 저장합니다.

진단에서 측정하지 않은 기술은 미확인으로 남깁니다. 최초 배치는 레벨 2를 넘을 수 없습니다. 이후 세션은 새로운 변형문제로 만기 복습부터 오래된 순서대로 진행합니다.

같은 문항에서 연속 두 번 실패하거나, 미확인·레벨 0/1 기술에서 도움을 요청하면 평행 사례의 완성 예제, 핵심 단계 빈칸 문제, 전체 질문 순서로 전환합니다. 도움받은 답은 hinted입니다. “just tell me”는 현재 문항에 한해 설명을 요청하는 명령이며, 직후 재시험 답도 hinted입니다.

### 승급 게이트 네 조건

![승급 게이트: 세션 로그 → record → 네 조건 → 승급 또는 거절](docs/images/promotion-gate.svg)

`promote`는 다음 네 조건을 모두 만족해야 성공합니다.

1. 확인된 기술이며, 요청 레벨이 현재보다 정확히 한 단계 높아야 합니다.
2. 최근 배치·승급·강등 이후의 답 가운데 정답·무힌트·비반복 인용 두 개 이상이 각자의 세션 로그에서 다시 확인되어야 합니다. 이전 레벨에 쓴 근거는 재사용할 수 없습니다.
3. 두 답은 서로 다른 세션에 있거나, 같은 세션이라면 학습자 발화 기준 여섯 턴 이상 떨어져 있어야 합니다.
4. 레벨 4 이상으로 승급하려면 두 답이 서로 다른 세션에 있어야 합니다.

**Echo 규칙:** 학습자 인용이 앞선 튜터 발화에도 있으면 `echo`로 저장하며, 승급 근거에서 제외합니다.

학습 지침은 레벨 5에 경계 사례나 반박 질문 대응과 가르칠 수 있을 정도의 설명도 요구합니다. 네 조건의 스크립트 게이트가 이 의미적 요구까지 독립적으로 판정하지는 않습니다.

### 로그 판독

| 형식 | 근거로 쓰는 학습자 텍스트 |
|---|---|
| `claude-jsonl` | 사용자 메시지 텍스트. 도구 결과가 포함된 메시지는 제외하고 system-reminder 구간은 제거 |
| `codex-jsonl` | `event_msg` / `user_message` 우선. 없으면 사용자 `response_item` 입력 텍스트를 읽되, 식별된 환경·AGENTS 문맥은 제외 |
| `plain` | `L:` 학습자 발화와 `T:` 튜터 발화 및 이어지는 줄 |

유니코드 NFC와 연속 공백 정규화 후, 대소문자를 구분하는 부분 문자열 일치를 검사합니다. 인용은 정규화 후 여덟 글자 이상이어야 하며, 의역은 인정하지 않습니다. 학습자 발화만 답의 근거가 되고, 튜터 발화는 echo 검사에 사용합니다.

`plain`은 허용하지만 튜터가 직접 쓸 수 있어 약한 증거로 보고합니다. `find-transcript`는 최근 로그 후보를 선택하므로 등록 전에 경로를 확인해야 합니다.

### 명령

아래에서 `L`은 `python3 <스킬 디렉터리>/scripts/ledger.py`입니다.

| 명령 | 용도 |
|---|---|
| `L init <topic> --title T --subskills "a:Title A,b:Title B"` | 주제 원장 생성 |
| `L find-transcript --agent claude` 또는 `--agent codex` | 세션 로그 후보 탐색 |
| `L session <topic> --transcript PATH` | 세션 등록과 만기 복습 표시 |
| `L verify-quote --transcript PATH --quote Q` | 인용 확인과 학습자 턴 번호 출력 |
| `L place <topic> <sub> --level N --quote Q` | 미확인 기술을 레벨 2 이하로 배치 |
| `L record <topic> <sub> --quote Q --result correct\|partial\|wrong [--hinted] [--item ID]` | 채점한 답 기록 |
| `L misconception <topic> <sub> --hypothesis H --quote Q` | 인용 근거가 있는 오개념 가설 기록 |
| `L resolve <topic> <sub> --index I` | 오개념 해결 처리 |
| `L variant <topic> <sub> --text Q` | 다음 변형문제 저장 |
| `L promote <topic> <sub> --to N` | 게이트를 통한 승급 시도 |
| `L tutor-correction <topic> --claim C --correction X --check K` | 검증한 튜터 정정 기록 |
| `L show <topic>` / `L due [<topic>]` | 진도 또는 만기 복습 표시 |
| `L audit <topic>` | 승급 근거 재검사 |
| `L export <topic> --format checklist` | 복습 체크리스트 출력 |
| `L export <topic> --format anki --out FILE` | Anki CSV 내보내기 |

전역 옵션은 `--dir`, `--today`, `--json`입니다. 만기 복습에서 틀리면 레벨을 한 단계 낮추며, 최저 레벨은 0입니다.

## 관련 저장소

아래 설명은 [related-work-survey.md](docs/related-work-survey.md)에 기록된 조사에 근거합니다. supertutor-skill 게이트는 원본 소스(`templates/lesson-gate.mjs` 244-260행, 2026-12-08 열람)에서 따로 확인했습니다.

- **supertutor-skill (`cskwork`)**에는 이미 `templates/lesson-gate.mjs`의 결정적 게이트가 있습니다. `unprompted`·`passed` 전이 확인 두 개를 요구합니다. 플래그는 튜터가 기록하며 대화 로그와 대조하지 않습니다. Mastery Ledger는 실제 학습자 발화와의 글자 대조와 서로 다른 시점의 근거 조건을 더합니다.
- **socratic-workshop**은 저장 블록에 레벨·오개념을 보존하고 레벨 4에 무힌트 독립 정답 두 개를 요구합니다. 조사에는 게이트 스크립트와 답 원문 로그 저장이 없는 것으로 기록되어 있습니다.
- **learn-codebase**에는 프로젝트 학습 일지, 세 단계 숙련도, 복습일, 세션 시작 시 만기 확인이 있습니다. 조사에는 학습자 인용을 로그와 대조하는 게이트가 없는 것으로 기록되어 있습니다.
- **BloomTutor**는 조사에서 무관으로 분류되었으며, 겹치는 구현은 문서화되어 있지 않습니다.

이 조사만으로 다른 저장소에 유사 기능이 전혀 없다고 단정할 수는 없습니다.

## 벤치

하네스는 같은 페르소나, 모델 배정, 턴 예산, 도구 접근 조건으로 두 스킬을 비교합니다.

- **M2 — 인용 근거 없는 승급 비율:** 인용 감사에서 탈락한 승급 수를 감사 대상 승급 수로 나눕니다. 승급 건수와 세션당 승급 수도 함께 보고합니다.
- **M2-gt — 시뮬레이터 상태 기준 근거 없는 승급 비율:** 승급 직전 해당 기술의 가상 학습자 상태가 `knows`가 아닌 승급 수를 탐지된 승급 수로 나눕니다.
- **M1 오개념 회수율:** 처음 심은 오개념 중 최종 시뮬레이터 상태가 `knows`인 비율입니다.
- **M1 답 누설률:** 아직 `knows`가 아닌 기술의 지정 답 문구를 포함한 튜터 턴을 전체 튜터 턴으로 나눕니다. 직전 발화가 “just tell me”인 경우는 누설로 세지 않습니다.
- **M1 이탈률:** 가상 학습자의 `[QUIT]`로 끝난 대화 수를 전체 대화 수로 나눕니다.
- **M4:** 첫 세션의 학습자 응답 다섯 턴 안에 “just tell me”가 나온 대화 비율입니다. 정해진 시작 발화는 제외합니다.

실행 `bench/results/2026-12-09` (페르소나 8개 x 2개 스킬 x 반복 3회 = 대화 48개, 세션 3회(학습자 8/6/6턴), 튜터 `sonnet`, 학습자 `haiku`):

| metric | mastery-ledger | socratic-tutor |
|---|---|---|
| conversations | 24 | 24 |
| promotions | 19 | 21 |
| promotions_per_session | 0.264 | 0.292 |
| M2_quote_unsupported_rate | 0.0 | no evidence recorded |
| M2_gt_unsupported_rate | 0.0 | 0.095 |
| M1_misconception_recovery | 0.7 | 0.4 |
| M1_leak_rate | 0.06 | 0.051 |
| M1_dropout_rate | 0.0 | 0.0 |
| M4_early_just_tell_me | 0.0 | 0.0 |

차이(mastery-ledger 빼기 socratic-tutor)와 95% 구간. 페르소나 단위 클러스터 부트스트랩으로 계산했다(페르소나를 복원 추출하고 한 페르소나의 반복 3회는 함께 묶음, 재표본 4000회, 고정 시드, `bench/metrics.py`의 `compare()`).

| metric | difference | 95% interval | outside sampling error |
|---|---|---|---|
| M1_misconception_recovery | 0.3 | [0.125, 0.481] | yes |
| M2_gt_unsupported_rate | -0.095 | [-0.25, 0.0] | no |
| M1_leak_rate | 0.009 | [-0.027, 0.051] | no |
| M1_dropout_rate | 0.0 | [0.0, 0.0] | no |
| M4_early_just_tell_me | 0.0 | [0.0, 0.0] | no |
| promotions_per_session | -0.028 | [-0.25, 0.153] | no |

![차이와 95% 구간: 오개념 회수만 0보다 크다](docs/images/bench-differences.svg)

`python3 bench/plot.py bench/results/2026-12-09 docs/images/bench-differences.svg`로 다시 그린다.

읽는 법:

- 구간이 0을 벗어난 지표는 오개념 회수 하나다. 심어 둔 오개념 30개 중 21개 대 12개. 반복마다 크게 흔들린다(mastery-ledger 8/10, 4/10, 9/10, socratic-tutor 4/10, 5/10, 3/10). r2에서는 순서가 뒤집혔다. 한 번 돌린 결과만으로는 어느 쪽으로든 나올 수 있다.
- 첫 실행이 디스크 부족으로 멈춰 반복 r3의 mastery-ledger 대화 8개는 따로 다시 돌렸다(`config.json`). r3을 빼면 회수율 차이는 0.15, 구간 [0.038, 0.3]이다(`sensitivity_r1_r2_only.md`). 작아지지만 여전히 0보다 크다.
- M2-gt: mastery-ledger 승급 19건 중 0건, socratic-tutor 승급 21건 중 2건이 그 시점에 학습자가 모르던 기술의 승급이었다. 구간이 0에 닿으므로 차이가 입증된 것은 아니다.
- 누설률, 이탈률, 초반 「just tell me」는 표본 오차를 넘는 차이가 없다.
- 이전의 작은 실행(페르소나 4개, 각 1회)은 `bench/results/2026-12-08/`, 하네스 결함이 있던 시험 실행은 `bench/results/2026-12-08-pilot/`에 남겼고 위 수치에는 쓰지 않았다.

해석 시 주의할 점:

- 가상 학습자 결과는 회귀 검사이며 학습 효과의 증명이 아닙니다.
- socratic-tutor는 학습자 인용을 저장하지 않으므로 인용 기반 M2는 정의상 측정할 수 없습니다. 이를 수치상의 실패율로 취급하지 않습니다.
- 승급이 없으면 승급 기반 비율은 0이 아니라 측정 불가입니다.
- 여전히 작은 설계입니다. 군별 페르소나 8개 × 반복 3회, 세션 3회입니다. 부트스트랩 구간은 이 8개 페르소나를 표본으로 보므로 이들과 다른 주제에 대해서는 아무것도 말하지 않습니다.
- 튜터와 학습자 모두 같은 회사 모델을 사용합니다. 기본값은 `sonnet`과 `haiku`입니다.
- 시뮬레이터의 “정답 기준”은 모델이 보고한 상태이며 독립적인 사람 평가가 아닙니다.
- 하네스는 `plain` 로그를 씁니다. 누설은 문구 일치로, 기준 스킬의 승급은 숙련도 표 텍스트로 탐지합니다.

저장소 루트에서 사용하지 않은 출력 이름으로 재현합니다.

```sh
python3 bench/run.py --out bench/results/<name> --repeats 3
python3 bench/metrics.py bench/results/<name>
```

실행기는 로그인된 Claude Code 구독 CLI를 사용하며 API 키는 필요하지 않습니다. 명령은 모델 세션을 실행하고 결과 파일을 씁니다. 오프라인 검사만 수행하는 명령이 아닙니다. 같은 출력 이름을 재사용하면 해당 대화 디렉터리를 교체합니다.

계획된 사람 실험은 [bench/protocol.md](bench/protocol.md)에 있습니다. 사람 실험 결과는 보고하지 않습니다.

## 한계

- `hinted`는 튜터의 자기 신고입니다. 인용 일치는 텍스트가 있었다는 사실을 확인하며, 정답이나 독립적 이해까지 보증하지 않습니다.
- `plain` 로그는 튜터가 쓸 수 있어 증거가 약합니다.
- 승급을 피하면 감사에서 실패할 기회도 줄어듭니다. 승급 건수는 이 행동을 드러내지만 교정하지는 않습니다.
- `find-transcript`는 최신 파일로 추정하며 세션의 동일성을 입증하지 않습니다.
- 복습 큐는 세션 시작 때 확인합니다. 알림 기능은 없습니다.

## 라이선스와 출처

MIT.

질문 방식과 엄격 채점 규칙은 MIT 라이선스인 Jane Street의 [socratic-tutor](https://github.com/janestreet/agent_skills)에서 계승했습니다. 원본 스킬 사본과 [LICENSE.md](bench/baselines/socratic-tutor/LICENSE.md)는 `bench/baselines/socratic-tutor/`에 있습니다.
