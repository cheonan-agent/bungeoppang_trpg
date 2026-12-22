# 붕어빵호 TRPG 구조

혼자 하는 TRPG입니다. LLM이 게임 마스터(GM)를 맡고, 규칙은 코드가 지킵니다.

**핵심 원칙: LLM은 이해하고 묘사하고, 코드는 판정하고 기억합니다.**

| LLM이 하는 일 | 코드가 하는 일 |
|---|---|
| 플레이어의 입력이 어떤 행동인지 분류 | 주사위 굴리기 |
| 결과를 받아 장면 묘사 | 위치, 단서, 실패 횟수 관리 |
| | 지금 공개해도 되는 자료만 골라 전달 |

## 1. 파일 구조

화살표는 "가져다 쓴다"는 뜻입니다. 점선은 아직 만들지 않은 부분입니다.

```mermaid
flowchart TD
    play["play.py<br/>터미널 화면 (예정)"]
    game["app/game.py<br/>한 턴 진행"]
    storage["app/storage.py<br/>새 게임, 저장, 불러오기"]
    llm["app/llm.py<br/>LLM 호출"]
    schemas["app/schemas.py<br/>행동 분류 형식"]
    dice["app/dice.py<br/>주사위 판정"]
    store["app/rag/store.py<br/>벡터 DB"]
    lore["app/lore.py<br/>자료 읽기, 공개 필터"]

    play -.-> game
    play -.-> storage
    game --> llm
    game --> dice
    game --> store
    game --> lore
    llm --> schemas
    store --> lore
```

`app/config.py`(설정)와 `app/prompts.py`(프롬프트 읽기)는 여러 파일이 함께 써서 그림에서 뺐습니다.

### 코드가 읽고 쓰는 데이터

```mermaid
flowchart LR
    env[".env<br/>API 키, 모델 설정"] --> config["app/config.py"]
    gamejson["data/game.json<br/>장소, 단서 조건, 실패 한도"] --> config
    gm["prompts/gm.md<br/>GM 지침"] --> prompts["app/prompts.py"]
    action["prompts/action.md<br/>행동 분류 기준"] --> prompts
    loremd["data/lore/*.md<br/>세계관, 장소, 비밀"] --> lore["app/lore.py"]
    lore --> store["app/rag/store.py"]
    store <--> vectordb[("data/vectordb<br/>벡터 DB")]
    storage["app/storage.py"] <--> saves[("data/conversations<br/>저장된 게임")]
```

`.env`, `data/vectordb`, `data/conversations`는 git에 올리지 않습니다.

## 2. 한 턴의 흐름

`app/game.py`의 `play_turn()`이 진행합니다. LLM은 분류와 묘사에 한 번씩, 모두 두 번 부릅니다.

```mermaid
sequenceDiagram
    actor P as 플레이어
    participant G as game.py
    participant L as LLM
    participant D as dice.py
    participant V as 벡터 DB

    P->>G: 행동 입력
    G->>L: 행동 분류 요청 (action.md)
    L-->>G: kind, risky, move_to
    G->>G: 장소 이동
    opt 위험한 행동이면
        G->>D: 주사위 굴리기
        D-->>G: 성공 개수
        G->>G: 단서 또는 실패 횟수 갱신
    end
    G->>V: 공개된 자료만 검색
    V-->>G: 관련 자료
    G->>L: 상태, 판정, 자료 전달 (gm.md)
    L-->>G: 장면 묘사
    G-->>P: 장면 출력
```

도중에 LLM 오류가 나면 원래 상태가 그대로 남아, 같은 턴을 다시 할 수 있습니다.

## 3. 판정 규칙

`apply_action()`이 처리합니다.

```mermaid
flowchart TD
    start(["분류된 행동"]) --> move["이동할 장소가 있으면 이동"]
    move --> risky{"위험한 행동인가?"}
    risky -- 아니요 --> done(["장면 묘사로"])
    risky -- 예 --> roll["주사위 굴리기"]
    roll --> success{"성공이 1개 이상인가?"}
    success -- 예 --> match{"장소와 kind가 맞는<br/>새 단서가 있는가?"}
    match -- 예 --> clue["단서 지급"]
    match -- 아니요 --> done
    clue --> all{"단서 3개를 다 모았는가?"}
    all -- 예 --> ending["엔딩 자료 공개"]
    all -- 아니요 --> done
    ending --> done
    success -- 아니요 --> fail["실패 횟수 +1"]
    fail --> max{"4번째 실패인가?"}
    max -- 예 --> velvet["벨벳 부인 도착"]
    max -- 아니요 --> done
    velvet --> done
```

플레이어는 2~5 중 숫자 하나를 고르고 시작합니다.

| kind | 행동 | 성공하는 주사위 |
|---|---|---|
| `lasers` | 논리, 기술, 조사 | 내 숫자와 같거나 낮음 |
| `feelings` | 공감, 설득, 교감 | 내 숫자와 같거나 높음 |

## 4. 비밀을 지키는 방법

`data/lore`의 조각마다 공개 조건이 붙어 있습니다. 검색할 때 `unlock_filter()`가 조건을 확인하므로, 아직 얻지 못한 비밀은 GM에게도 전달되지 않습니다. GM이 모르는 내용이라 실수로 흘릴 수도 없습니다.

```mermaid
flowchart LR
    all["자료 22개"] --> filter{"공개 조건을<br/>만족하는가?"}
    filter -- 예 --> search["검색 대상"]
    filter -- 아니요 --> hidden["GM에게 전달하지 않음"]
    search --> gm["GM에게 전달"]
    new["이번 턴에 얻은 단서"] --> gm
```

| 공개 조건 | 조각 수 | 공개되는 때 |
|---|---|---|
| `start` | 18 | 처음부터 |
| `clue_log`, `clue_pod`, `clue_mara` | 각 1 | 해당 단서를 얻었을 때 |
| `ending` | 1 | 단서 3개를 모두 모았을 때 |

이번 턴에 얻은 단서의 내용은 검색에서 빠질 수 있어 코드가 직접 넣습니다.

## 5. 저장되는 게임 상태

| 항목 | 뜻 |
|---|---|
| `number` | 플레이어가 고른 숫자 (2~5) |
| `place` | 현재 위치 |
| `clues` | 얻은 단서 |
| `failures` | 실패 횟수 |
| `messages` | 플레이어 입력과 GM의 장면 |

## 6. 아직 없는 것

- `play.py`: 터미널에서 플레이하는 화면
- `tests/`: 자동 테스트
- 주사위 추가 규칙("준비", "전문 분야"): 지금은 항상 1개만 굴려서 "성공"과 "대성공"이 나오지 않습니다.
- 벨벳 부인이 도착한 뒤의 규칙: 지금은 부인이 있는 상태로 게임이 계속됩니다.

## 고칠 때 주의할 점

- `data/lore`를 고치면 `data/vectordb` 폴더를 지워야 새 내용이 검색됩니다.
- 장소를 바꾸면 `data/game.json`과 `app/schemas.py`를 함께 고칩니다.
