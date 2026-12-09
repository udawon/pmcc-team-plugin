#!/usr/bin/env python3
"""결정 대기 원장 CLI — PM 이 사용자 에게 여쭐 때 등록하고, 답을 받으면 해제한다.

왜 손으로 등록하나: 자동 감지는 "PM 이 질문했다"를 기계가 판정해야 하는데 오판이 곧
가짜 대기(사용자 차례 숫자 오염)다. 등록은 한 줄이고, 등록되지 않으면 화면은 **대기 0** 을
말한다 — 지어내지 않는 쪽을 택했다.

사용:
  python3 command-center/tools/decision_pending.py add --issue ISS-2026-08-06-x \\
      --question "적대 리뷰 2라운드 잔여 결함 4건 처분"

  # 선택지 + 각 안 전문(브리핑) — 복수 안 결정은 이 형태가 기본이다
  python3 command-center/tools/decision_pending.py add --issue ISS-2026-08-06-x \\
      --question "응대 카피 3안 중 선택" \\
      --options "추천: 가안" --options "나안" --options "다안" \\
      --briefing-file /tmp/briefing.md          # 또는 --briefing-stdin

  python3 command-center/tools/decision_pending.py add --issue ISS-… \\
      --question "확인 요청 — 초안 보아 주세요" --kind confirm

  python3 command-center/tools/decision_pending.py list [--json]
  python3 command-center/tools/decision_pending.py resolve DEC-20260812-01 [--note "사용자 승인"]

  # 사용자 신호 기다림 (DEC-20261127-219) — 「때가 되면 알려줄게」·「A-1 보고 정할게」 답은 **풀지 않는다**
  … wait DEC-… --note "사용자 답 원문" [--after ISS-…] [--after DEC-…] [--after 2026-12-10] [--after signal]
  … wake DEC-…                  # 조건이 채워졌거나 사용자가 신호를 주셨다 → 다시 사용자 차례로
  ★기다림은 「사용자 차례」 숫자에 안 들어간다(브레이크를 안 켠다) — 창구가 「사용자 신호 기다림 N건」으로 따로 센다.
    --after 를 안 주면 signal(사용자가 알려 주실 때). 값 문법은 lib/ask_after.py.
    기다리다 사용자가 바로 답하시면 wake 없이 resolve 해도 된다(기다림에서도 찾는다).

  # 채점 (설계 §3-A) — 등록 때 추천안·가역성·영역, 해제 때 사용자 선택
  … add --issue ISS-… --question "…" --recommendation "가안" \\
        --reversibility 가역 --domain "파생 후보 처분"
  … resolve DEC-20260825-26 --chosen "가안" [--match yes|no]
  … board [--json]            # 영역별 표본·일치율·개방 게이트 (숫자 창구)

  # 추천 봉인 (사용자 인터뷰 Q2 · 트리플AI 시안·문안) — 사용자가 먼저 고르시고 추천은 그 뒤에 공개
  … add --issue ISS-… --question "…" --options "가" --options "나" --options "다" \
        --briefing-file … --recommendation "나" --seal
  … resolve DEC-… --chosen "가" [--practice-match yes|no]
  ★봉인하면 선택지에 「추천: 」 표시를 못 붙인다(결정 카드에 그대로 뜬다). 해제 때
    --recommendation 으로 추천을 바꿀 수 없다. second-me 연습 추천은 tools/secondme_practice.py.
  ★명령 글자 자체는 사용자 대화창에 보인다 — 「봉인」은 화면·창구·목록 기준이다.

★ `--recommendation` 은 안 줘도 된다 — 선택지 첫 항목의 「추천: 」 라벨에서 가져온다.
★ 문장이 달라 기계가 일치를 못 가리면 **묻는다**: 그때만 `--match yes|no` 를 붙인다.
  추측으로 채워 넣지 않는 것이 이 채점기의 제1 계약이다(일치율이 곧 대행 개방의 근거다).

★긴 본문은 명령줄에 붙여넣지 않는다 — `--briefing-file` 또는 `--briefing-stdin` 을 쓴다.
  명령줄 인자에 수천 자를 넣으면 승인 화면·텔레그램 요약이 그 본문으로 뒤덮이고,
  줄바꿈이 셸에서 뭉개진다. `--briefing` 은 짧은 것 전용이다.

★선택지는 `--options` 를 **여러 번** 쓴다(한 번에 하나). 구 시스템은 한 줄에 몰아 적고
  콤마로 쪼갰다가 항목 안 콤마에서 버튼이 조용히 사라졌다 — 여기서는 그 쪼개기가 없다.

종료 코드: 0 정상 · 2 잘못된 입력/없는 항목.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:  # pmcc-core: 하위 폴더 세션이어도 위의 PM 폴더를 뿌리로(.git 경계에서 멈춤 · 검증 2026-11-27)
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from lib import pm_config as _pmc_root
    _pmc_root.adopt_root()
except Exception:  # noqa: BLE001 — 설정 모듈이 없으면 종전대로 지금 폴더
    pass
from lib import decisions  # noqa: E402


def _read_briefing(args) -> str:
    """브리핑 본문을 한 곳에서만 받는다 — 인라인 / 파일 / 표준입력."""
    given = [n for n, v in (("--briefing", args.briefing),
                            ("--briefing-file", args.briefing_file),
                            ("--briefing-stdin", args.briefing_stdin)) if v]
    if len(given) > 1:
        raise ValueError("브리핑은 한 곳에서만 받습니다 — " + " / ".join(given) + " 중 하나만")
    if args.briefing_file:
        p = os.path.expanduser(args.briefing_file)
        try:
            with open(p, encoding="utf-8") as fh:
                return fh.read()
        except OSError as e:
            raise ValueError("브리핑 파일을 읽을 수 없습니다: %s (%s)"
                             % (p, e.strerror or "읽기 실패"))
    if args.briefing_stdin:
        return sys.stdin.read()
    return args.briefing or ""


def _cmd_add(args) -> int:
    item = decisions.add(args.issue, args.question,
                         options=args.options,
                         briefing=_read_briefing(args),
                         kind=args.kind,
                         recommendation=args.recommendation,
                         reversibility=args.reversibility,
                         domain=args.domain, sealed=args.seal)
    print("등록: {id} · {issue} — {question} ({asked_at})".format(**item))
    tail = []
    if decisions.item_rec_sealed(item):
        # 봉인한 추천을 되찍지 않는다 — 이 출력도 사용자 대화창에 뜬다
        tail.append("추천안: 봉인(사용자가 고르신 뒤 공개)")
    if decisions.item_recommendation(item):
        tail.append("추천안: " + decisions.item_recommendation(item))
    if decisions.item_domain(item):
        tail.append("영역: " + decisions.item_domain(item))
    if item.get("reversibility"):
        tail.append("가역성: " + decisions.item_reversibility(item))
    if tail:
        print("  채점 칸 — " + " · ".join(tail))
    elif decisions.item_kind(item) != decisions.KIND_CONFIRM:
        # 조용히 비워 두면 그 칸은 영영 안 채워진다(손기록 16줄이 그 실측이다).
        print("  ※ 채점 칸이 비었습니다 — --recommendation/--domain 을 적으면 해제할 때 "
              "자동으로 채점됩니다.")
    if decisions.item_kind(item) == decisions.KIND_CONFIRM:
        print("  갈래: 확인 요청 — 이 일감은 계속 진행합니다(멈춤 아님)")
    if item.get("question_truncated"):
        print("  ※ 질문 한 줄이 %d자에서 잘렸습니다 — 잘린 전문은 브리핑 앞머리에 그대로 담았습니다."
              % decisions.QUESTION_MAX)
    opts = decisions.item_options(item)
    if opts:
        print("  선택지 %d개: %s" % (len(opts), " / ".join(opts)))
    brief = decisions.item_briefing(item)
    if brief:
        print("  브리핑 %d자" % len(brief))
    for w in item.get("warnings") or []:
        print("⚠ 확인하세요: " + w["why"], file=sys.stderr)
    print("파일: " + decisions.path())
    return 0


def _cmd_list(args) -> int:
    st = decisions.load()
    if args.json:
        print(json.dumps({"items": st["items"], "resolved": st["resolved"],
                          "waiting": st.get("waiting") or [],
                          "broken": st["broken"]}, ensure_ascii=False))
        return 0
    if st["broken"]:
        print("원장 파일을 읽을 수 없습니다 (손상) — " + decisions.path())
        return 2
    _print_waiting(st)
    if not st["items"]:
        print("대기 0건 — " + decisions.path())
        return 0
    print("사용자 차례 %d건 — %s" % (len(st["items"]), decisions.path()))
    # 연습 추천은 **있다/없다만** 찍는다 — 사용자 결정 전 내용은 어디에도 안 싣는다(인터뷰 Q1-2)
    pmap = decisions.practice_map(state=st)
    for it in st["items"]:
        print("  {id}  [{issue}]  {question}  (등록 {asked_at})".format(**it))
        tail = []
        if decisions.item_kind(it) == decisions.KIND_CONFIRM:
            tail.append("확인 요청")
        if decisions.item_rec_sealed(it):
            tail.append("추천 봉인")
        if pmap.get(it.get("id")):
            tail.append("연습 추천 봉인됨")
        opts = decisions.item_options(it)
        if opts:
            tail.append("선택지 %d: %s" % (len(opts), " / ".join(opts)))
        brief = decisions.item_briefing(it)
        if brief:
            tail.append("브리핑 %d자" % len(brief))
        if tail:
            print("      " + " · ".join(tail))
    return 0


def _print_waiting(st) -> None:
    """「사용자 신호 기다림」 — 사용자 차례 목록과 따로 찍는다(숫자를 섞지 않는다)."""
    waiting = st.get("waiting") or []
    if not waiting:
        return
    from lib import number_desk
    view = {w["id"]: w for w in number_desk.user_turn(issues=[], ledger=st)["waiting_items"]}
    print("사용자 신호 기다림 %d건 (사용자 차례 숫자에는 안 넣음) — %s" % (len(waiting), decisions.path()))
    for it in waiting:
        v = view.get(it.get("id"), {})
        print("  {id}  [{issue}]  {question}".format(
            id=it.get("id"), issue=it.get("issue"), question=it.get("question")))
        print("      사용자 답: %s · 기다림 시작 %s" % (it.get("wait_note") or "", it.get("waiting_since") or ""))
        print("      깨울 조건: %s → %s" % (" · ".join(it.get("ask_after") or []) or "signal",
                                         {"ready": "다시 여쭐 때", "signal": "사용자 신호 기다림",
                                          "waiting": "아직", "broken": "고장(가리키는 것이 없음)",
                                          "none": "조건 없음"}.get(v.get("wake"), "?")))


#: 「풀지 말고 기다림으로」 신호 — 사용자 답이 이런 꼴이면 resolve 대신 wait 를 권한다(막지는 않는다)
_WAIT_SHAPED = ("때가 되면", "알려줄게", "알려 줄게", "알려주겠", "나중에 정", "보고 정할", "보고 결정",
                "보고 정하", "그때 정", "그 때 정")


def _cmd_wait(args) -> int:
    got = decisions.wait(args.id, note=args.note, ask_after=args.after)
    print("사용자 신호 기다림으로 옮김: {id} · {issue} — {question}".format(**got))
    print("  깨울 조건: %s · 사용자 차례 숫자에서는 빠지고 창구 「사용자 신호 기다림」에 남습니다"
          % " · ".join(got["ask_after"]))
    print("파일: " + decisions.path())
    return 0


def _cmd_wake(args) -> int:
    got = decisions.wake(args.id, note=args.note)
    print("다시 사용자 차례로: {id} · {issue} — {question}".format(**got))
    return 0


_MATCH_WORDS = {"yes": True, "y": True, "일치": True, "true": True,
                "no": False, "n": False, "불일치": False, "false": False}


def _cmd_resolve(args) -> int:
    match = None if args.match is None else _MATCH_WORDS[args.match.strip().lower()]
    pmatch = (None if args.practice_match is None
              else _MATCH_WORDS[args.practice_match.strip().lower()])
    note = args.note or ""
    if not (args.chosen or "").strip() and any(w in note.replace("  ", " ") for w in _WAIT_SHAPED):
        print("※ 사용자 답이 「때가 되면」류로 보입니다 — 푸는 대신 `wait %s --note \"…\" [--after …]` 로 "
              "「사용자 신호 기다림」에 남기는 길이 있습니다(DEC-20261127-219). 이번 해제는 그대로 진행합니다."
              % args.id, file=sys.stderr)
    done = decisions.resolve(args.id, note=args.note, chosen=args.chosen, match=match,
                             domain=args.domain, reversibility=args.reversibility,
                             recommendation=args.recommendation, practice_match=pmatch)
    print("해제: {id} · {issue} — {question}".format(**done))
    if decisions.item_rec_sealed(done):
        # 고르신 뒤에 공개한다(인터뷰 Q2) — 이 자리가 공개 자리다
        print("  봉인 추천 공개: " + (decisions.item_recommendation(done) or "(못 찾음)"))
    if done.get("seal_error"):
        print("⚠ 봉인 장부: " + done["seal_error"], file=sys.stderr)
    if decisions.item_scored(done):
        verdict = decisions.item_match(done)
        label = {True: "일치", False: "불일치"}.get(verdict, "못 가림")
        print("  채점: %s — %s" % (label, done.get("match_basis") or ""))
        if verdict is None:
            # 조용히 넘기면 그 표본은 영영 미판정으로 남는다 — 무엇을 하면 되는지 말한다.
            print("  → 일치 여부를 아시면 다시 적어 주세요: "
                  "resolve %s --chosen \"…\" --match yes|no" % done.get("id"))
        pr = decisions.item_practice(done)
        if pr:
            plabel = {True: "일치", False: "불일치"}.get(pr["match"], "못 가림")
            print("  연습 추천(second-me · 확신도 %s): %s — %s · 고른 것: %s"
                  % (pr["confidence"] or "?", plabel, pr["basis"], pr["pick"]))
            if pr["match"] is None:
                # 해제는 한 번뿐이라 다시 적는 길이 없다 — 표본에서 빠진다는 사실만 말한다
                print("  → 연습 추천은 기계가 못 가려 비교 표본에서 빠집니다"
                      "(가릴 수 있으면 해제할 때 --practice-match yes|no 를 함께 적습니다)")
        if done.get("log_path"):
            print("  장부: " + done["log_path"])
    if done.get("log_error"):
        print("⚠ 채점 장부에 줄을 잇지 못했습니다(채점 자체는 원장에 남았습니다): "
              + done["log_error"], file=sys.stderr)
    return 0


def _cmd_board(args) -> int:
    """영역별 채점판 — 세는 자리는 숫자 창구 하나뿐이다(헌법 §1-2 ②)."""
    # pmcc-core: 숫자 창구 작은 판에는 영역별 채점판이 없다(second-me 연습 추천 집계에 기대서 뺐다)
    print("pmcc-core 에는 채점판(board)이 없습니다 — 추천 기록은 .pmcc/state/recommendation_log.jsonl 에 그대로 쌓입니다", file=sys.stderr)
    return 2


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="결정 대기 원장 (사용자 차례)")
    sub = ap.add_subparsers(dest="cmd")

    p_add = sub.add_parser("add", help="대기 등록")
    p_add.add_argument("--issue", required=True, help="이슈 ID (ISS-… / MISC-…)")
    p_add.add_argument("--question", required=True,
                       help="여쭌 내용 1줄 (%d자 초과분은 브리핑으로 옮겨 담습니다)"
                            % decisions.QUESTION_MAX)
    p_add.add_argument("--options", "--option", dest="options", action="append",
                       metavar="라벨",
                       help="선택지 1개 — 여러 번 쓰면 여러 개. 첫 항목에 「추천: 」 접두")
    p_add.add_argument("--briefing", default=None,
                       help="각 안의 전문 (짧을 때만 — 긴 본문은 --briefing-file/--briefing-stdin)")
    p_add.add_argument("--briefing-file", default=None, metavar="경로",
                       help="각 안의 전문을 담은 파일 (권장)")
    p_add.add_argument("--briefing-stdin", action="store_true",
                       help="각 안의 전문을 표준입력에서 읽는다 (권장)")
    p_add.add_argument("--kind", choices=list(decisions.KINDS),
                       default=decisions.KIND_DECISION,
                       help="decision=결정(멈춤형) · confirm=확인 요청(비멈춤형). 기본 decision")
    p_add.add_argument("--recommendation", "--rec", dest="recommendation", default=None,
                       metavar="추천안",
                       help="PM 추천안 (안 주면 선택지의 「추천: 」 라벨에서 가져옵니다)")
    p_add.add_argument("--reversibility", default=None,
                       metavar="가역|비가역", help="되돌릴 수 있는 결정인가 (기본: 모름)")
    p_add.add_argument("--domain", default=None, metavar="영역",
                       help="어느 영역의 결정인가 — 개방 게이트가 이 단위로 판정합니다")
    p_add.add_argument("--seal", action="store_true",
                       help="추천을 봉인한다 — 사용자가 고르신 뒤 공개(트리플AI 시안·문안). "
                            "--recommendation 필수 · 선택지에 「추천: 」 금지")
    p_add.set_defaults(fn=_cmd_add)

    p_list = sub.add_parser("list", help="대기 목록")
    p_list.add_argument("--json", action="store_true")
    p_list.set_defaults(fn=_cmd_list)

    p_res = sub.add_parser("resolve", help="대기 해제 (기록은 resolved 로 보존)")
    p_res.add_argument("id", help="DEC-…")
    p_res.add_argument("--note", default=None, help="사용자 의 답 요지 1줄 (선택)")
    p_res.add_argument("--chosen", default=None, metavar="선택",
                       help="사용자가 고르신 것 — 이 값이 추천안과 대조돼 자동 채점됩니다")
    p_res.add_argument("--match", default=None, choices=sorted(_MATCH_WORDS),
                       help="기계가 문장으로 못 가릴 때만 — 추천대로였는지 밝힙니다")
    p_res.add_argument("--recommendation", "--rec", dest="recommendation", default=None,
                       metavar="추천안", help="등록 때 못 적었으면 여기서 보충")
    p_res.add_argument("--reversibility", default=None, metavar="가역|비가역",
                       help="등록 때 못 적었으면 여기서 보충")
    p_res.add_argument("--domain", default=None, metavar="영역",
                       help="등록 때 못 적었으면 여기서 보충")
    p_res.add_argument("--practice-match", default=None, choices=sorted(_MATCH_WORDS),
                       help="second-me 연습 추천을 기계가 문장으로 못 가릴 때만 — 맞았는지 밝힙니다")
    p_res.set_defaults(fn=_cmd_resolve)

    p_wait = sub.add_parser("wait", help="사용자 신호 기다림으로 옮김 (풀지 않음 · 사용자 차례 숫자에서 빠짐)")
    p_wait.add_argument("id", help="DEC-…")
    p_wait.add_argument("--note", required=True, help="사용자 답 원문 (「때가 되면 알려줄게」 그대로)")
    p_wait.add_argument("--after", action="append", default=None, metavar="조건",
                        help="깨울 조건 1개 — 이슈ID · DEC-… · YYYY-MM-DD · signal. 여러 번 쓰면 모두 채워져야 깨움")
    p_wait.set_defaults(fn=_cmd_wait)

    p_wake = sub.add_parser("wake", help="사용자 신호 기다림 → 다시 사용자 차례로")
    p_wake.add_argument("id", help="DEC-…")
    p_wake.add_argument("--note", default=None, help="무엇이 채워졌나 / 사용자가 무엇이라 하셨나 (선택)")
    p_wake.set_defaults(fn=_cmd_wake)

    p_board = sub.add_parser("board", help="추천 채점판 (영역별 표본·일치율·개방 게이트)")
    p_board.add_argument("--json", action="store_true")
    p_board.set_defaults(fn=_cmd_board)

    args = ap.parse_args(argv)
    if not getattr(args, "fn", None):
        ap.print_help()
        return 2
    try:
        return args.fn(args)
    except (ValueError, KeyError, RuntimeError) as e:
        print("실패: " + str(e).strip("'\""), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
