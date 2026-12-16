# 문제 3 픽업 예약 - 원인 분석

코드는 고치지 않고 읽기만 했다. 따라간 순서: 주소 `reservations/urls.py:8` -> 뷰 `reservations/views.py` `reservation_new` -> 모델 `reservations/models.py` -> 표시 `reservations/status.py`와 `templates/reservations/`. 담당 서브에이전트(`analyze-cause` 절차)가 분석했고, 메인 대화가 줄 번호와 요일 계산을 코드에서 다시 확인해 적었다.

업무 규칙의 제약 사항: 안내는 우선순위 순서로 하나만(제약 1), 성공하면 예약 1건과 알림 1건을 저장하고 거절이면 저장 0건(제약 2), 안내 문구와 숫자는 그대로(제약 3).

## 1. 두 증상은 서로 다른 원인 둘이다

둘 다 `reservations/views.py`의 `reservation_new` 안에 있다. 고칠 줄은 다르다(51줄과 65~68줄). 고칠 파일은 하나다.

### 원인 1: 요일 번호 체계가 어긋난다 (51줄)

`int(pickup_date.strftime("%w")) == setting.closed_weekday`가 문제다. `%w`는 일요일 0, 월요일 1 ... 토요일 6이다. `closed_weekday`는 월요일 0 ... 일요일 6이다(`reservations/models.py:9,14`, seed의 본점 값은 0).

| 입력(본점, 지금 12-01 화 14:00) | 요일 | `weekday()` / `%w` | 비교 | 결과 |
|---|---|---|---|---|
| 12-07 11:00, 2개 | 월요일 | 0 / 1 | `1 == 0` 거짓 | 휴무로 안 걸리고 끝까지 통과, 「예약 완료: 확인 번호 P00001」 |
| 12-06 11:00, 2개 | 일요일 | 6 / 0 | `0 == 0` 참 | `WEEKDAYS[0]`이 「월」이라 「선택한 날(월요일)은 본점 휴무일입니다.」 |

두 결과가 재현 측정과 같다. 안내의 요일 이름은 저장값 기준(`WEEKDAYS[closed_weekday]`)이라 어긋남이 눈에 띄지 않는다. 다른 매장도 같은 이유로 어긋난다(예: 강남점은 일요일 휴무인데 `%w` 6은 토요일이라 토요일이 막힌다). 이 부분은 코드로만 읽었다(추측). `reservations/status.py:27`은 이미 `weekday()`를 올바르게 쓴다.

### 원인 2: 하루 한도를 정확히 같은 일시로만 센다 (65~68줄)

`Reservation.objects.filter(store=store, product=product, pickup_at=pickup_at)`가 문제다. `pickup_at`은 날짜와 시각이라 시각이 다르면 이미 있는 예약이 0으로 세어진다. 규칙 RP6은 그날 하루 합계다.

| 입력(한도 12개, 본점 호두 깜빠뉴) | 세는 값 | 결과 |
|---|---|---|
| 12-02 11:00에 10개가 있을 때 12:00에 3개 | already 0 | 0 + 3 <= 12라 받아짐(규칙대로면 10 + 3 > 12, 「남은 수량 2개」로 거절) |
| 이어서 12:00에 10개 | already 3 -> 0 + 10 | 받아져 그날 합계 20개 |
| 12:00에 2개 | already 0 | 받아짐(규칙과 같다, 10 + 2 = 12) |

사람이 본 「20개」가 이것이다. `reservations/status.py:44`는 날짜별로 더해 한도 초과를 보이므로 「예약 현황」 표에 초과 줄이 나온다. 한도 행이 없는 매장 상품의 기본값 20(`views.py:64`)도 시각마다 따로 센다(추측).

### 한 원인인가

서로 다르다. 첫째는 입력을 해석하는 숫자 규약(요일 번호)의 문제이고, 둘째는 합계를 묶는 칸의 문제다. 한쪽만 고쳐도 다른 쪽 증상은 그대로 남는다. 시각만 바뀐 한도 결과는 요일과 무관하고, 휴무 결과는 수량과 무관하다. 같은 파일, 같은 함수, 다른 줄이다.

## 2. 어떻게 고치나: 두 방법 비교

| 방법 | 파일 수 | 내용 |
|---|---|---|
| A(추천) | 1개: `reservations/views.py` | 51줄을 `pickup_date.weekday() == setting.closed_weekday`로, 65~68줄을 같은 매장 상품의 서울 시각 하루 범위(`pickup_at__gte` 그날 00:00, `pickup_at__lt` 다음 날 00:00, 또는 `pickup_at__date`) 합계로 바꾼다. 안내 문구, 우선순위, 숫자는 그대로. |
| B | 2개 이상 | 저장값 `closed_weekday`를 `%w` 체계로 바꾸고 합계를 `status.py`로 옮긴다. seed(수정 금지), 모델의 「0=월요일」 설명, RP1과 어긋나고, `status.py`는 「화면 표시용, 판단은 views」(`status.py` 1~6줄)라는 역할이 갈라진다. |

한 파일로 되는 방법이 있어 A를 추천한다. 함정: 합계를 UTC 날짜로 묶으면 서울 08:00 예약이 전날로 잡힌다(`status.py:20-21`). 서울 시각 하루로 묶는다(`bakery/settings.py:59,61`: `USE_TZ=True`, `Asia/Seoul`).

## 3. 영향 범위

수정 파일: `reservations/views.py`

| 바꿀 코드 | 영향을 받는 기능 | 근거 |
|---|---|---|
| `reservation_new`(51줄) | 휴무 요일에는 거절하고 아닌 요일에는 받는 부분(C1) | `urls.py:8`, `views.py:51-52`, `models.py:9,14` |
| `reservation_new`(63~70줄) | 하루 한도를 넘으면 남은 수량을 안내하고 거절하는 부분(RP6), 한도를 그날 합계로 세는 부분(C2) | `views.py:63-70`, `models.py:21-29`, `settings.py:76` |
| `reservation_new`(나머지 판단) | 수량(RP5), 7일 이내(RP4), 영업시간(RP2), 2시간(RP3), 안내 우선순위(PRIO), 저장과 알림(OK) | `views.py:47-62,77-84` |
| `reservation_new`(예약 후 렌더링) | 예약 후 화면과 「예약 현황」 표(새 기능) | `views.py:27,39,75,84`, `new.html:23`, `done.html:11`, `_status.html`, `status.py:daily_status` |

`reservation_new`를 부르는 곳은 `reservations/urls.py:8` 하나다.

## 4. 건드리지 않을 파일

`reservations/models.py`, `reservations/status.py`, `reservations/seeding.py`, `reservations/urls.py`, `templates/reservations/new.html`, `done.html`, `_status.html`, `bakery/settings.py`, `catalog/` 전체, 테스트와 `harness/`의 `.py`.

## 5. 직접 확인하지 못한 것

- 한도 합계의 날짜 기준은 서울 시각 하루로 읽었다. 규칙에 「요일은 서울 시각 기준」은 있으나 한도 합계의 날짜 기준은 명시가 없다(추측).
- 다른 매장의 휴무 요일 어긋남과 한도 행이 없는 매장의 기본값 20은 실행하지 않고 코드로만 읽었다(추측).
