# 문제 1 상품 목록 - 원인 분석

코드는 고치지 않고 읽기만 했다. 따라간 순서: 주소 `catalog/urls.py:9` -> 뷰 `catalog/views.py:27` `product_list` -> 템플릿 `templates/catalog/product_list.html` -> 모델 `catalog/models.py` `Product`.

## 1. 왜 느린가

뷰는 상품 쿼리 하나만 만든다(`catalog/views.py:29`). 상품마다 필요한 값은 가져오지 않는다. 템플릿이 행마다 상품의 속성을 읽을 때 그때그때 쿼리가 나간다(N+1).

| 행마다 읽는 곳 | 코드 | 행마다 나가는 쿼리 |
|---|---|---|
| 종류 이름 | `product_list.html:20` `product.category.name` (뷰에 `select_related` 없음, `views.py:29`) | 1 |
| 주요 재료 | `product_list.html:23` -> `models.py:54` `self.ingredients.order_by("name")` | 1 |
| 재고 | `product_list.html:24` -> `models.py:62` `self.stocks.filter(...).aggregate(...)` | 1 |
| 별점 | `product_list.html:27`에서 `product.rating_summary`를 두 번 읽는다(`muted` 판단 + 출력). 읽을 때마다 `models.py:68` `self.reviews.filter(...).aggregate(...)` | 2 |

행마다 1 + 1 + 1 + 2 = 5개다. `order_by` · `filter` · `aggregate`는 호출할 때마다 새로 쿼리하는 메서드라서 같은 상품의 같은 값도 캐시되지 않는다.

행과 무관하게 한 번씩 나가는 쿼리:

- 상품 목록: 1 (`{{ products|length }}`가 처리하면서 결과를 캐시하므로 아래 `{% for %}`는 같은 결과를 재사용한다)
- 종류 필터 버튼의 상품 수 `category_nav()`: 1 (`views.py:9`, 한 번에 세는 쿼리라서 N+1이 아니다)
- `?category=`를 고른 경우에만: 종류 조회 1 (`views.py:33`)
- 세션은 signed cookies(`bakery/settings.py:31`)라서 쿼리가 없다

### 계산한 값과 잰 값 (CONTRACT-1 「재현」)

| 화면 | 계산 | 계산한 쿼리 | 잰 쿼리 |
|---|---|---|---|
| 케이크 (20개) | 20 x 5 + (상품 1 + 종류 1 + 필터 버튼 1) | 103 | 103 |
| 식빵·하드빵 (120개) | 120 x 5 + 3 | 603 | 603 |
| 전체 (600개) | 600 x 5 + (상품 1 + 필터 버튼 1) | 3,002 | 3,002 |

세 값이 모두 맞는다. 그래서 원인은 「행마다 나가는 5개 쿼리」다. 시간이 상품 수에 비례해 늘어나는 것(1.0초 / 4.3초 / 20.1초)도 같은 설명이다.

## 2. 어떻게 고치나: 두 방법 비교

공통 전제: 화면에 보이는 값(R1~R7)은 그대로이고, 페이지를 나누지 않고(제약 1), 결과를 저장해 두지 않는다(제약 2). 목록 쿼리는 상품 수와 무관하게 몇 개로 고정해서 가져온다.

공통 주의: 재고 합과 별점 합을 한 쿼리에서 `annotate(Sum(...))` 두 개로 함께 구하면 안 된다. 재고(여러 행)와 리뷰(여러 행)를 한 번에 조인하면 행이 곱해져서(재고 3 x 리뷰 4 = 12행) 합계가 틀린다. 값을 따로 가져오는 방식(`Prefetch`) 또는 서브쿼리를 써야 한다.

### 방법 A: 뷰에서 미리 가져오고, 모델 속성이 그 값을 읽는다

- `catalog/views.py`: `select_related("category")`, `Prefetch`로 재료(이름순) · 영업 매장 재고 · 숨기지 않은 리뷰를 한 번씩 가져온다.
- `catalog/models.py`: `ingredient_names` · `stock_total` · `rating_summary`가 미리 가져온 값이 있으면 그것으로 계산하고, 없으면 지금처럼 쿼리한다.
- 수정 파일 2개. 템플릿은 그대로다.
- 규칙 계산(R3 가나다 3개와 「외 N개」, R4 영업 매장만 합, R5 학교식 반올림)이 모델 한 곳에만 남는다.
- 쿼리 수: 상품(종류 포함) 1 + 재료 1 + 재고 1 + 리뷰 1 + 필터 버튼 1 = 5개(종류를 고르면 6개). `CONTRACT-1`의 G1 통과 조건(8개 이하)을 만족한다.
- 부작용: `rating_summary`는 상품 상세(`product_detail.html:21`)도 쓴다. 미리 가져온 값이 없으면 지금처럼 쿼리하도록 해 두면 상세 화면은 그대로다.

### 방법 B: 뷰가 값을 계산해 상품에 붙이고, 템플릿이 새 값을 읽는다

- `catalog/views.py`: 같은 `Prefetch`로 가져온 뒤 상품마다 문자열(재료, 재고, 별점)을 계산해 붙인다.
- `templates/catalog/product_list.html`: `product.ingredient_names` 등을 새 값으로 바꾼다.
- 수정 파일 2개. 모델은 그대로라서 상품 상세는 건드리지 않는다.
- 단점: R3 · R4 · R5의 계산이 뷰와 모델 두 곳에 생긴다. 특히 R5 반올림을 뷰에서 다시 쓰다가 `round()`(4.25 -> 4.2)를 쓰는 실수가 쉽다. 상세 화면과 목록 화면의 별점이 어긋날 수 있는 구조가 된다.

### 추천: 방법 A

수정 파일 수는 둘 다 2개로 같다. 그래서 다음으로 고른다: 규칙 계산이 한 곳에 남아 목록과 상세가 어긋날 수 없고, 템플릿은 그대로다. 화면 값이 그대로인지는 R1~R7 회귀 테스트와, 상세 별점을 읽는 테스트로 지킨다.

한 파일만 바꾸는 방법은 없다. `product_list.html:23,24,27`이 읽는 속성은 모두 모델 속성이고(`order_by` · `filter`를 그 안에서 새로 부르므로) 모델을 바꾸지 않고는 미리 가져온 값을 쓸 수 없다. 뷰를 바꾸지 않고는 미리 가져올 방법이 없다.

## 3. 영향 범위

바꿀 코드: `catalog/views.py:product_list`, `catalog/models.py:Product.ingredient_names` · `stock_total` · `rating_summary`.

쓰는 곳 검색 결과(`ingredient_names` · `stock_total` · `rating_summary` · `product_list` 전체 검색):

- `ingredient_names`: `product_list.html:23` 한 곳
- `stock_total`: `product_list.html:24` 한 곳
- `rating_summary`: `product_list.html:27` + `product_detail.html:21`
- `views.product_list`: `urls.py:9`, 상품 목록 화면 한 곳

| 바꿀 코드 | 영향을 받는 기능 | 지킬 기능 체크리스트 |
|---|---|---|
| `views.py:product_list` | 상품 목록: 판매 중인 상품만, 종류 순서 + 가나다순 (R1, R2) | 체크리스트에 있음 |
| `views.py:product_list` | 상품 목록 종류 칸 | 체크리스트에 없음(새 기능) |
| `views.py:product_list` | 종류를 골라 목록을 좁히는 기능(`?category=`) | 체크리스트에 없음(새 기능) |
| `models.py:ingredient_names` | 상품 목록의 주요 재료 칸 (R3) | 있음 |
| `models.py:stock_total` | 상품 목록의 재고 칸, 품절 표시 (R4) | 있음 |
| `models.py:rating_summary` | 상품 목록의 별점 칸 (R5) | 있음 |
| `models.py:rating_summary` | 상품 상세에서 리뷰 제목 옆 별점 | 체크리스트에 없음(새 기능) |
| 미리 가져오기 전체 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보이는 것 (R7) | 있음 |

체크리스트에 없는 기능 셋(상품 목록 종류 칸, 종류 필터, 상품 상세 별점)은 테스트로 지켜야 한다.

함께 영향받는 화면은 상품 상세 한 곳이다(`rating_summary`를 같이 쓴다). 홈(`home`) · 장바구니 · 주문 · 픽업 예약은 이 속성들을 쓰지 않는다. `reservations/views.py:21`의 예약 화면도 `Product`를 읽지만 목록 속성은 쓰지 않는다(`category.name`만 읽고, 이미 `select_related`가 있다).

## 4. 건드리지 않을 파일

- `templates/catalog/product_list.html`, `templates/catalog/product_detail.html`
- `catalog/shop_views.py`(상세 화면은 재료 · 재고 · 리뷰를 자기 쿼리로 따로 가져온다, 26 줄)
- `reservations/` 전체, `catalog/seeding.py`, `bakery/diagnostics.py`, `harness/*.py`, 제공 테스트 도구
- 다른 요청의 영역: 회원가 칸(요청 2), 픽업 예약(요청 3)

## 5. 직접 확인하지 못한 것

- 고친 뒤의 쿼리 수 5개(종류 선택 시 6개)는 코드로 센 값이다. 실제 값은 수정 후 `check.py 1 --label after`로 확인한다. 추측.
- 데이터에서 재고나 리뷰가 아주 많은 상품이 있을 때 `Prefetch`의 메모리 사용량은 재지 않았다.
