# 붕어빵호: 사라진 선장 (Lasers & Feelings 기반 1인 TRPG)

## 파일
- data/lore/ : RAG에 넣을 문서 ('##' 하나 = 조각 하나)
- data/game.json : 장소, 단서 조건, 엔딩 조건
- prompts/gm.md : 시스템 프롬프트 (항상 넣음, RAG 아님)
- app/dice.py : 주사위 판정
- app/lore.py : 문서 읽기와 공개 필터

## 한 턴의 흐름
1. 플레이어 입력
2. LLM이 행동을 분류 (구조화 출력: kind, 위험 여부, 이동할 장소)
3. 코드가 주사위를 굴리고 상태(위치, 단서, 실패 횟수)를 갱신
4. 얻은 단서까지만 검색: store.similarity_search(질문, k=3, filter=unlock_filter(clues))
5. LLM이 시스템 프롬프트 + 상태 + 판정 결과 + 자료로 장면 묘사

## 규칙
- 단서는 해당 장소에서 판정에 성공(1개 이상)하면 코드가 지급한다.
- 실패가 max_failures에 닿으면 벨벳 부인이 도착한다.
- 규칙 출처: John Harper, Lasers & Feelings (규칙만 참고해 새로 씀). 공개하려면 원본 라이선스를 확인하고 출처를 표기한다.
