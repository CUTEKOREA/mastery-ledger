설계와 같은 저장소가 있는지 GitHub에서 네 이름과 학습자 원장·인용 검증 승급을 같이 찾겠습니다.

네 저장소는 찾았습니다. README·SKILL과 승급·원장·인용 검증이 실제로 있는지 파일을 읽겠습니다.

BloomTutor | https://github.com/Li-Evan/BloomTutor | 없음 | 1, 2, 3, 4, 5 | 무관
learn-codebase | https://github.com/ktaletsk/learn-codebase | 1(부분: 프로젝트당 `.claude/learning-journal.md`, 3단 숙련, 복습일, 세션 시작 시 만기 확인) | 1의 주제별 json·답 원문 인용·오개념 가설·다음 변형문제, 2, 3, 4, 5 | 부분중복
supertutor-skill | https://github.com/cskwork/supertutor-skill | 1(부분: `.supertutor/<topic>/ladder-state.json`, 개념 상태, `dueAt`, 세션 시작 시 만기 복습), 2(부분: `lesson-gate.mjs`가 `mastered`에 unprompted 전이 2개를 요구하고 튜터 자체 승인을 막음) | 1의 답 원문 인용·오개념 가설 필드·다음 변형문제, 2의 서로 다른 세션 시점·대화 로그 글자 대조·의존성 없는 Python, 3, 4, 5 | 부분중복
socratic-workshop | https://github.com/smashburger-dev/socratic-workshop | 1(부분: 저장 블록의 레벨·오개념. 답과 트랜스크립트는 저장하지 않음), 2(부분: 레벨 4에 무힌트 독립 정답 2개, 스크립트 없음), 3(부분: 튜터가 틀리면 말하고 그 레벨을 고침. 그 턴 채점 보류·「튜터 정정」기록 없음) | 1의 `.ledger` json·인용·복습일·변형문제, 2의 Python 로그 대조, 3의 보류 1회·별도 검증·「튜터 정정」기록, 4, 5 | 부분중복
Mastery-Ledger | https://github.com/Howard-Starfield/Mastery-Ledger | 1(부분: 숙련 상태·오개념·다음 복습 시각. 시험·코스 진도지, 주제별 답 인용 원장 아님) | 1의 답 원문 인용·변형문제, 2(인용 검사는 코스 출처·영상 자막. `update_mastery.py`는 점수 갱신), 3, 4, 5 | 부분중복
learnOpt-skill | https://github.com/mznmel/learnOpt-skill | 1(부분: `.learn/`의 learner model·`misconceptions.md`·`ledger.tsv`) | 1의 답 원문 인용 원장, 2(게이트는 점수 구간), 3, 4, 5 | 부분중복
socratic-tutor | https://github.com/janestreet/agent_skills/blob/master/socratic-tutor/SKILL.md | 1(부분: save state 블록의 레벨·오개념), 2(부분: 독립 확인 2회 이상·그중 1회는 무힌트 회상, 프롬프트 규칙만) | 1의 파일 원장·인용·복습일·변형문제, 2의 로그 대조 스크립트, 3, 4, 5 | 부분중복
Socratic-tutor-skill | https://github.com/GodSaveJava/Socratic-tutor-skill | 미확인(저장소 검색 `socratic-tutor in:name`까지. README·SKILL 미열람) | 미확인 | 미확인
종합: 「똑같은 게 이미 있다」 아니오. 확인한 곳의 승급은 프롬프트 규칙이거나 비평가가 적은 unprompted 플래그·점수이고, 학습자 답 원문을 대화 로그와 글자 그대로 대조하는 의존성 없는 Python 승급과 그 인용을 담는 주제별 원장·Anki CSV·M2 벤치의 조합은 없었다. 코드 검색 `novelTransfers`는 supertutor-skill만 나왔고, `anki csv mastery filename:SKILL.md` 90건의 나머지 파일은 미확인(그 쿼리 결과 목록, 개별 미열람).
