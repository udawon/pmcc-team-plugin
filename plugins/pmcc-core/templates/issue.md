---
id: ISS-YYYY-MM-DD-<이슈명>
title: <한 줄 제목>
status: todo
assignee: null
parent: null
discovered_in: null
goal: <상위 목표>
created: YYYY-MM-DD
updated: YYYY-MM-DD
due: null
tags: []
blocked_by: []
ask_after: []
ask_what: null
---

## 요청 (Request)
사용자 원본 요청 원문

## 인테이크 (Intake · 6필드)
1. 할 일 (what):
2. 이유 (why):
3. 산출물 (output):
4. 기한·우선순위 (when):
5. 참조 (refs):
6. 사용자 전용 결정 (decisions):

## 트리아지 (Triage)
- 분류:
- 트랙: Task / Workflow  <!-- §3 기준: 시작할 때 단계가 그려지면 Workflow -->
- 선정 assignee:
- 선정 근거:
<!-- 깨울 조건(머리말 ask_after · ask_what) — 사용자가 「A-1·A-2 보고 정할게」·「때가 되면 알려줄게」처럼 미루신 이슈에만 채운다.
     ask_after: 인라인 목록 [..] 으로만 적는다(블록 목록 `- x` 는 해석기가 못 읽는다). 값 넷 — 모두 채워져야 깨운다:
       ISS-…/MISC-…(그 이슈가 끝나면) · DEC-…(장부에서 그 결정이 풀리면) · YYYY-MM-DD(그날이 되면) · signal(사용자가 알려 줄 때)
     ask_what: 그때 사용자에게 다시 물을 것 한 줄(장부에 질문이 있으면 DEC 번호를 함께).
     관계 칸: parent = 계층(그 메인의 일부 — 메인이 끝나려면 이것도 끝나거나 떼어져야 한다) · discovered_in = 발견 출처·흡수한 앞 이슈.
     메인에서 떼어 낼 때는 parent 를 비우고 `detached_from: <옛 메인ID> — <사유>` 한 줄(닫기 관문이 본다 · 헌법 §4). -->

## 진행 로그 (Progress)
- [YYYY-MM-DD HH:MM] 사용자→: ...
- [YYYY-MM-DD HH:MM] PM: <agent>에 (bg) 위임 — 요지 1줄
<!-- 형식: 줄머리는 `- [YYYY-MM-DD HH:MM]`. 시각은 짐작하지 말고 `date` 출력으로 적는다.
     사용자 말은 `사용자→:`, PM 행동은 `PM:` 으로 시작한다. 백그라운드 위임은 「(bg) 담당에 위임 — 요지」 한 줄 —
     세션이 죽어도 이 줄만으로 다시 맡길 수 있어야 한다. -->

## 결과 (Outcome)
- 요약:
- outbox 링크: outbox/<이슈ID>/run-*.md  <!-- 전문은 outbox에 자동 영속 — 여기엔 요약+링크만 -->
- 파생 처분: <!-- CAND 승격/기각 내역 -->
- 알려진 한계: 없음 / 이 일이 만들거나 남긴 한계 1줄
