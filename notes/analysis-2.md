# 문제 2 골드 회원가 - 원인 분석

코드는 고치지 않고 읽기만 했다. 따라간 순서: 주소 `catalog/urls.py:9-16` -> 뷰 `catalog/views.py`, `catalog/shop_views.py` -> 템플릿 -> 설정 `bakery/settings.py:69`. 담당 서브에이전트(`analyze-cause` 절차)가 분석했고, 메인 대화가 계산과 줄 번호를 코드에서 다시 확인해 적었다.

## 1. 왜 화면마다 다른가

회원가 계산이 네 곳에 따로 있다.

| 화면 | 코드 | 설정을 읽나 | 끝자리 처리 | 4,350원일 때 |
|---|---|---|---|---|
| 목록 | `catalog/templatetags/member.py:16-18` (`product_list.html:22`가 부른다) | 읽는다 | 버림 | 3,910원 |
| 상세 | `catalog/shop_views.py:17-19` | 읽는다 | 버림 | 3,910원 |
| 장바구니 | `catalog/shop_views.py:70` | 읽지 않는다(0.9 고정) | 10원 단위 반올림(`ROUND_HALF_UP`) | 단가 3,920원 / 합계 7,840원 |
| 주문 | `catalog/shop_views.py:92` | 읽지 않는다(0.9 고정) | 버림 | 단가 3,910원 / 합계 7,820원 |
| 헤더 배너 | `templates/partials/header_extra.html:11` | 읽지 않는다(글자 「10%」) | 없음 | 「골드 회원 10% 할인」 |

### 계산한 값과 잰 값 (CONTRACT-2 「재현」)

`4350 * 0.9`는 `3915.0`이라 부동소수점 오차가 끼지 않는다(실행해 확인).

| 화면 | 코드에서 읽은 식 | 계산 | 잰 값 |
|---|---|---|---|
| 목록, 상세 | 4,350 x (100 - 10) // 100 = 3,915, 3,915 - 3,915 % 10 | 3,910원 | 3,910원 |
| 장바구니 단가 | `Decimal(3915.0)`을 10 단위로 `ROUND_HALF_UP`: 3,915는 3,910과 3,920의 한가운데라 올림 | 3,920원 | 3,920원 |
| 장바구니 합계 | 3,920 x 2 | 7,840원 | 7,840원 |
| 주문 단가 | `int(3915.0) // 10 * 10` | 3,910원 | (합계 기준) |
| 주문 합계 | 3,910 x 2 | 7,820원 | 7,820원 |
| 배너 | 글자 「10%」 고정 | 10% | 「골드 회원 10% 할인」 |

여섯 값이 모두 맞는다. 그래서 원인은 「장바구니만 반올림이고 나머지는 버림」이다. 정가가 끝자리 5로 떨어지는 금액(3,915원처럼 10원 단위의 한가운데)에서만 10원이 갈린다. 4,500원이나 2,690원은 세 식이 같은 값이라 눈에 띄지 않는다.

둘째 원인은 따로 있다. 장바구니, 주문의 0.9와 배너의 「10%」는 설정을 읽지 않아서, 설정을 바꿔도 따라가지 않는다(요청서 완료 조건 2). 버린 후보는 부동소수점 오차다. 이번 입력에서는 오차가 없다.

### 할인율을 15%로 바꾸려면 몇 곳을 고치나

| 구분 | 곳 | 고쳐야 하나 |
|---|---|---|
| 설정 | `bakery/settings.py:69` | 값 하나만 바꾼다(운영팀이 바꾸는 값, 제약 3) |
| 설정을 읽는 곳 | `catalog/shop_views.py:17`, `catalog/templatetags/member.py:16` | 고치지 않는다 |
| 숫자를 직접 적은 곳 | `catalog/shop_views.py:70`, `catalog/shop_views.py:92`, `templates/partials/header_extra.html:11` | 고쳐야 한다 |

15%로 바꿀 곳은 모두 4곳이다(설정 1 + 설정을 따르지 않는 화면 3). 이 상태로 설정만 15%로 바꾸면 목록, 상세만 3,690원(4,350 x 85 // 100 = 3,697에서 10원 미만 버림)이 되고, 장바구니(3,920원)와 주문(3,910원)은 그대로이며 배너는 10%로 남는다. 측정 도구의 「15%로 바꿀 곳 4곳」과 같다.

## 2. 어떻게 고치나: 두 방법 비교

공통 전제: 목록과 상세의 지금 값(3,910원)과 화면 구성은 그대로다(제약 4). 할인율은 설정에서만 읽는다(제약 2, 3).

| 방법 | 파일 수 | 내용 |
|---|---|---|
| A(추천) | 3개: `catalog/shop_views.py`, `catalog/templatetags/member.py`, `templates/partials/header_extra.html` | 이미 규칙대로 도는 `member_price`를 상세, 장바구니, 주문이 함께 부른다. 같은 파일에 할인율을 돌려주는 필터를 더해 배너가 설정 값을 쓴다. 설정 읽기와 끝자리 규칙이 `member.py` 한 곳에 남는다. |
| B | 5개: 새 `catalog/pricing.py`, `shop_views.py`, `member.py`, `context_processors.py`, `header_extra.html` | 계산을 새 모듈로 빼고 배너 할인율은 컨텍스트 프로세서로 넘긴다. 구조는 깔끔하지만 파일이 늘고 공용 `context_processors.py`를 건드린다. |

한 파일로 되는 방법은 없다. 반올림 버그와 0.9는 `shop_views.py`에 있고 배너 문구는 템플릿에 있다. 설정 참조를 1곳으로 줄이려면(G2) `shop_views.py:17`의 읽기와 `member.py:16`의 읽기도 하나로 합쳐야 한다.

함정:

- 일반 등급에 `member_price`를 부르면 10원 미만이 버려져 정가가 바뀐다(4,355원이 4,350원). P1 위반이다. 골드일 때만 부르고, 지금 코드의 `tier == "gold"` 분기와 상세의 `tier != "basic"` 표시 조건은 유지한다.
- 장바구니, 주문의 0.9만 설정 값으로 바꾸고 말면 설정 읽기가 3곳이 되고 끝자리 규칙도 세 곳에 남는다(제약 2, G2 위반).

추천은 A다. 파일 수가 더 적고, 규칙 계산이 한 곳에 남는다.

## 3. 영향 범위

수정 파일: `catalog/shop_views.py`, `catalog/templatetags/member.py`, `templates/partials/header_extra.html`

| 바꿀 코드 | 영향을 받는 기능 | 근거 |
|---|---|---|
| `member.py:member_price` | 상품 목록의 골드 회원가 칸(P2) | `product_list.html:2,22` |
| `member.py`(할인율 필터 추가) | 헤더 배너의 할인율 문구(P4) | `header_extra.html:11`, `base.html:57` |
| `shop_views.py:product_detail` | 상세의 골드 회원가(P2), 일반 정가(P1) | `urls.py:10`, `product_detail.html:9` |
| `shop_views.py:cart_view` | 장바구니 단가, 줄 금액, 합계(P2, P3, C1), 일반 정가(P1) | `urls.py:12`, `cart.html:13,15,20` |
| `shop_views.py:order_create` | 주문 저장 금액과 주문 완료 화면(P2, P3, P1) | `urls.py:15,16`, `order_complete.html:12,14,19`, `models.py:111` |
| `header_extra.html` | 모든 화면 헤더의 배너(P4) | `base.html:57`, 그 템플릿을 확장하는 7개(홈, 목록, 상세, 장바구니, 주문 완료, 픽업 예약, 예약 완료) |

`header_extra.html`은 `base.html:57`이 포함해서 픽업 예약 화면(문제 3)도 이 파일을 실행한다. 문제 3 테스트가 이 헤더를 지나므로, 문제 2 수정 뒤에 문제 3을 검증한다.

## 4. 건드리지 않을 파일

`bakery/settings.py`(제약 3: 할인율 값은 운영팀이 바꾼다), `catalog/context_processors.py`, `catalog/views.py`, `templates/base.html`, `templates/catalog/cart.html`, `order_complete.html`, `product_detail.html`, `product_list.html`(금액 표시 형식 그대로, 제약 4), `catalog/models.py`, `catalog/urls.py`, `reservations/` 전체.

## 5. 직접 확인하지 못한 것

- 하네스의 `APP_CODE`가 새 `catalog/pricing.py`를 언급해 방법 B도 허용되는 것으로 보인다(추측).
- 정가 4,350원 말고 다른 정가에서 부동소수점 오차가 끼는지는 보지 않았다.
- 문제 3의 예약 화면이 세션을 쓰는지는 보지 않았다.
