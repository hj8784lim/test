# 기능, 코드, 테스트 매핑

파일을 고쳤을 때 그 영향을 받는 기능의 테스트만 골라 돌리려고 보는 표다. ID 형식은 `CLAUDE.md` 「ID 규칙」, 고르는 방법과 유지 규칙은 「공통 규칙」에 있다.

- 바뀐 파일을 「코드」 칸에서 찾는다 -> 그 행의 「테스트」를 먼저 돌린다.
- (공용) = 모든 화면이 실행하는 파일이다. 바뀌면 고르지 않고 전부 돌린다. 여기 없는 파일이 바뀌어도 전부 돌린다.
- 한 칸에 여럿이면 `<br>`로 나눈다. 테스트 칸이 비어 있으면 아직 테스트를 만들기 전인 기능이다.

## 「테스트」 칸을 적는 기준

한 테스트마다 `테스트 ID → 함수 이름 (경우 → 정답)` 한 줄이다. 모든 문제와 공통 절이 같은 기준을 따른다.

- 괄호 안은 그 테스트 바로 위 `# 경우:` 줄과 글자까지 같다. `|`와 `<br>`는 쓰지 않는다.
- 경우와 정답은 체크리스트(`notes/keep-N.md`)의 정답 데이터셋과 테스트 본문에서 옮긴다. 지어내지 않는다.
- 기능 이름과 검증 기준 번호도 테스트 바로 위 `# 기능:` 줄과 같다.
- 어긋나는 곳은 `catalog/tests/ids.py`(`test_2_ids.py`, `test_3_ids.py`)가 잡는다.

## 공용 코드

| 파일 | 모든 화면이 실행하는 까닭 |
|---|---|
| `bakery/settings.py` | 앱 전체 설정 |
| `bakery/urls.py` | 모든 주소의 시작점 |
| `catalog/urls.py` | 모든 화면의 헤더가 홈, 목록, 장바구니, 등급 선택 주소를 여기서 찾는다 |
| `reservations/urls.py` | 모든 화면의 헤더가 픽업 예약 주소를 여기서 찾는다 |
| `catalog/context_processors.py` | 모든 화면에 회원 등급과 장바구니 수를 넘긴다 |
| `catalog/models.py` | 상품, 매장, 주문 모델을 두 앱의 화면이 함께 쓴다 |
| `templates/base.html` | 모든 화면의 바탕 템플릿 |
| `templates/partials/header_extra.html` | 헤더의 등급 선택과 배너 |
| `templates/partials/nav_extra.html` | 헤더의 장바구니, 픽업 예약 메뉴 |

## 문제 1

테스트 파일: `catalog/tests/test_1_features.py`(FUNC), `catalog/tests/test_1_problem.py`(REG). 주석은 베이스라인 뒤에 참여자가 한 번만 허락해 달았다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-001-FUNC-001 → test_r1_inactive_product_is_hidden (판매 중 5개 + 판매 중지 1개 → 5줄, 중지 상품은 보이지 않는다)<br>T-CATALOG-001-FUNC-002 → test_r1_no_active_product_shows_empty_message (판매 중지 1개만 → 0줄과 「판매 중인 상품이 없습니다.」) | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name_order (식빵(종류 순서 2) 「우유 식빵」, 케이크(종류 순서 1) 「호두 롤」 「녹차 롤」을 이 순서로 등록 → 녹차 롤, 호두 롤, 우유 식빵) | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/views.py:product_list<br>catalog/models.py:Product.ingredient_names (공용)<br>templates/catalog/product_list.html | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_are_all_shown (재료 3개(호두, 밀가루, 버터) → 「밀가루, 버터, 호두」)<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_show_three_and_rest_count (재료 4개(호두, 버터, 밀가루, 설탕) → 「밀가루, 버터, 설탕 외 1개」)<br>T-CATALOG-003-FUNC-003 → test_r3_ingredients_are_sorted_not_in_insertion_order (재료 5개(호두, 버터, 밀가루, 설탕, 달걀) → 「달걀, 밀가루, 버터 외 2개」) | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/views.py:product_list<br>catalog/models.py:Product.stock_total (공용)<br>templates/catalog/product_list.html | T-CATALOG-004-FUNC-001 → test_r4_sum_counts_only_open_stores (영업 본점 3 + 강남점 4 + 휴업 수원점 10(리뷰 3개, 재료 4개 포함) → 「7개」)<br>T-CATALOG-004-FUNC-002 → test_r4_only_closed_store_stock_is_soldout (영업 본점 0 + 휴업 수원점 5 → 「품절」)<br>T-CATALOG-004-FUNC-003 → test_r4_zero_is_soldout_and_one_is_shown (영업 매장 재고 0 / 영업 매장 재고 1 / 재고 기록 없음 → 「품절」 / 「1개」 / 「품절」) | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/views.py:product_list<br>catalog/models.py:Product.rating_summary (공용)<br>templates/catalog/product_list.html | T-CATALOG-005-FUNC-001 → test_r5_average_excludes_hidden_and_rounds_half_up (보이는 리뷰 4, 4, 5, 4점 + 숨김 1점 → 「4.3 (4)」)<br>T-CATALOG-005-FUNC-002 → test_r5_no_visible_review_shows_no_review (리뷰 0개 / 숨김 리뷰만 1개 → 「리뷰 없음」 / 「리뷰 없음」)<br>T-CATALOG-005-FUNC-003 → test_r5_single_review_shows_one_decimal (리뷰 1개(5점) → 「5.0 (1)」)<br>T-CATALOG-005-FUNC-004 → test_r5_average_just_below_half_is_not_rounded_up (리뷰 4, 4, 4, 4, 5점 → 「4.2 (5)」) | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | catalog/views.py:product_list<br>catalog/shop_views.py:product_detail<br>catalog/urls.py (공용)<br>templates/catalog/product_list.html<br>templates/catalog/product_detail.html | T-CATALOG-006-FUNC-001 → test_r6_product_name_links_to_detail (slug가 cake-001인 「딸기 케이크」 → 링크 /products/cake-001/, 열면 200과 상품명) | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list<br>catalog/models.py:Product.stock_total, Product.rating_summary (공용)<br>templates/catalog/product_list.html | T-CATALOG-007-FUNC-001 → test_r7_stock_change_is_visible_on_next_request (본점 3 + 강남점 4에서 본점을 8로 바꾼 뒤 새로 고침 → 「7개」 → 「12개」)<br>T-CATALOG-007-FUNC-002 → test_r7_review_change_is_visible_on_next_request (리뷰 5점 1개에 3점을 더하고, 이어서 3점을 숨김 → 「5.0 (1)」 → 「4.0 (2)」 → 「5.0 (1)」) | R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | catalog/views.py:product_list<br>catalog/shop_views.py:product_detail<br>catalog/models.py:Product.rating_summary (공용)<br>templates/catalog/product_list.html<br>templates/catalog/product_detail.html | T-CATALOG-008-FUNC-001 → test_c1_detail_rating_matches_list (보이는 리뷰 4, 4, 5, 4점 + 숨김 1점 / 숨김 리뷰만 → 상세와 목록 모두 「4.3 (4)」 / 모두 「리뷰 없음」) | C1 |
| F-CATALOG-009 | 목록의 종류 칸에 상품의 종류 이름이 보인다 | catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-009-FUNC-001 → test_c2_category_column_shows_category_name (케이크 「호두 롤」, 식빵 「우유 식빵」 → 종류 칸 「케이크」, 「식빵」) | C2 |
| F-CATALOG-010 | 종류를 고르면 그 종류의 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list, category_nav<br>templates/catalog/product_list.html | T-CATALOG-010-FUNC-001 → test_c3_filter_shows_only_selected_active_category (케이크 판매 중 2개 + 중지 1개, 식빵 1개 → ?category=cake는 「녹차 롤」, 「호두 롤」 / ?category=bread는 「우유 식빵」)<br>T-CATALOG-010-FUNC-002 → test_c3_filter_buttons_show_active_counts (케이크 판매 중 2개 + 중지 1개, 식빵 1개 → 필터 버튼 「케이크 (2)」, 「식빵 (1)」) | C3 |
| F-CATALOG-011 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list, category_nav<br>catalog/models.py:Product.ingredient_names, Product.stock_total, Product.rating_summary (공용)<br>templates/catalog/product_list.html | T-CATALOG-011-REG-001 → test_g1_query_count_does_not_grow_with_product_count (상품 5개일 때와 20개를 더해 25개일 때 → 쿼리 수가 같고(증가 0) 8개 이하) | G1 |

## 문제 2

2단계(원인 분석) 뒤 상태다. 테스트 칸은 3단계(기능 중심 테스트)에서 채운다. 만들 테스트 파일: `catalog/tests/test_2_features.py`(FUNC), `catalog/tests/test_2_problem.py`(REG). 분석: `notes/analysis-2.md`. 수정 파일 후보: `catalog/shop_views.py`, `catalog/templatetags/member.py`, `templates/partials/header_extra.html`

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/views.py:product_list<br>catalog/shop_views.py:product_detail, cart_view, order_create<br>catalog/context_processors.py:member (공용)<br>templates/catalog/product_list.html<br>templates/catalog/product_detail.html<br>templates/catalog/cart.html<br>templates/catalog/order_complete.html | T-PRICING-001-FUNC-001 → test_p1_basic_shows_list_price_and_gold_shows_member_price (정가 4,350원 상품을 일반 등급으로 / 같은 상품을 골드 등급으로 → 4,350원 / 3,910원)<br>T-PRICING-001-FUNC-002 → test_p1_basic_three_items_keep_list_price_without_banner (일반 등급, 정가 2,995원 상품 3개 → 단가 2,995원, 줄 금액 8,985원, 배너 없음) | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/templatetags/member.py:member_price<br>catalog/shop_views.py:product_detail, cart_view, order_create<br>templates/catalog/product_list.html<br>templates/catalog/product_detail.html<br>templates/catalog/cart.html<br>templates/catalog/order_complete.html | T-PRICING-002-FUNC-001 → test_p2_gold_price_cuts_rate_and_floors_to_10 (정가 4,350원(버릴 끝자리가 있다) / 정가 5,000원(버릴 끝자리가 없다) → 3,910원 / 4,500원) | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view, order_create<br>catalog/models.py:OrderLine, Order (공용)<br>templates/catalog/cart.html<br>templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_gold_line_total_is_unit_times_quantity (골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 7,820원)<br>T-PRICING-003-FUNC-002 → test_p3_gold_order_total_sums_line_totals (골드 주문, 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원)<br>T-PRICING-003-FUNC-003 → test_p3_cart_line_and_total_follow_unit_times_quantity (골드 주문, 회원가 4,500원 상품 2개 → 장바구니 줄 금액 9,000원, 장바구니 합계 9,000원, 주문 금액 9,000원) | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | templates/partials/header_extra.html (공용)<br>catalog/templatetags/member.py (할인율 필터를 더할 자리)<br>catalog/context_processors.py:member (공용) | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate (할인율 10%인 골드 등급 → 「골드 회원 10% 할인」) | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:product_detail, cart_view, order_create<br>templates/catalog/product_detail.html<br>templates/catalog/cart.html | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price (골드, 호두 깜빠뉴(정가 4,350원) 2개 → 장바구니 단가 3,910원은 상세 회원가와 같고, 장바구니 합계 7,820원은 주문 금액과 같다) | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | catalog/shop_views.py:product_detail, cart_view, order_create<br>catalog/templatetags/member.py:member_price<br>templates/partials/header_extra.html (공용)<br>bakery/settings.py (공용) | T-PRICING-006-REG-001 → test_g1_all_screens_follow_rate_setting (할인율을 15%로 덮어쓴 골드, 호두 깜빠뉴 2개 → 목록, 상세, 장바구니, 주문, 헤더 배너 5곳 모두 따른다(3,690원, 배너 「골드 회원 15% 할인」)) | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/shop_views.py:product_detail, cart_view, order_create<br>catalog/templatetags/member.py:member_price<br>templates/partials/header_extra.html (공용)<br>bakery/settings.py (공용) | T-PRICING-007-REG-001 → test_g2_rate_is_read_in_one_place_and_not_hardcoded (화면 코드(catalog의 .py, templates의 .html)를 읽으면 → 설정 참조 1곳, 하드코딩 0곳) | G2 |

- 「새 기능」(지킬 기능 표에 없는 기능)은 없다.
- 상품 목록의 회원가 칸은 `member.py`를 쓰는데, 문제 1 행의 코드 칸에는 `member.py`가 없다. `member.py`가 바뀌면 문제 1 행에 걸리지 않으므로, 선별 규칙대로 「매핑에 없음」으로 보고 전부 돌린다.

## 문제 3

2단계(원인 분석) 뒤 상태다. 테스트 칸은 3단계에서 채운다. 만들 테스트 파일: `reservations/tests/test_3_features.py`(FUNC), `reservations/tests/test_3_problem.py`(REG). 분석: `notes/analysis-3.md`. 수정 파일 후보: `reservations/views.py`

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new<br>reservations/models.py:Reservation, Notification<br>templates/reservations/done.html | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saves_one_reservation_and_one_notification (수요일 12-02 11:00, 2개 → 「예약 완료」, 예약 1건, 알림 1건) | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new<br>reservations/models.py:PickupSetting | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_opening_hours_until_30_minutes_before_close (19:30 → 예약 완료 / 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」 / 08:00 → 예약 완료 / 07:59 → 같은 안내로 거절) | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_after_now (지금이 14:00일 때 16:00 → 예약 완료 / 지금이 14:00일 때 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」) | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days (지금이 12-01일 때 12-08(7일째) 11:00 → 예약 완료 / 12-09(8일째) 11:00 → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」) | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_from_one_to_ten (수량 1 → 예약 완료 / 수량 0 → 「한 번에 1~10개까지 예약할 수 있습니다.」 / 수량 10 → 예약 완료 / 수량 11 → 같은 안내로 거절) | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new<br>reservations/models.py:DailyCapacity, Reservation | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit_is_rejected_with_remaining (하루 한도 12개, 같은 시각 11:00에 10개가 있을 때 11:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 / 11:00에 2개 → 예약 완료) | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only (수량 11과 12-09 → 수량 안내 / 12-09 07:00 → 날짜 안내 / 오늘 12-01 07:00 → 영업시간 안내 / 오늘 12-01 15:00 수량 5 한도 3 → 2시간 안내) | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new<br>reservations/models.py:PickupSetting | T-PICKUP-008-FUNC-001 → test_c1_non_closed_weekdays_are_accepted (월요일 휴무 본점에서 수요일 12-02 11:00 2개 / 토요일 12-05 11:00 2개 → 둘 다 예약 완료)<br>T-PICKUP-008-REG-001 → test_c1_closed_weekday_is_rejected_and_other_weekday_is_accepted (월요일 12-07 11:00 2개 → 「선택한 날(월요일)은 본점 휴무일입니다.」와 저장 0건 / 일요일 12-06 11:00 2개 → 예약 완료) | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new<br>reservations/models.py:DailyCapacity, Reservation | T-PICKUP-009-FUNC-001 → test_c2_exact_fill_on_a_different_time_is_accepted (한도 12개, 12-02 11:00에 10개가 있을 때 12:00에 2개 → 예약 완료(10 + 2 = 12))<br>T-PICKUP-009-FUNC-002 → test_c2_reservations_of_another_day_are_not_counted (한도 12개, 12-03 11:00에 10개가 있을 때 12-02 12:00에 10개 → 예약 완료(다른 날 예약은 세지 않는다))<br>T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_the_whole_day_across_times (한도 12개, 11:00에 10개가 있을 때 12:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」와 저장은 처음 10개뿐 / 12:00에 2개 → 예약 완료) | C2 |

- 「새 기능」(아직 번호 없음, 3단계에서 검증 기준에 더할 때 번호를 매긴다): 예약 후 화면과 두 화면 아래 「예약 현황」 표(한도 초과 표시). 코드는 `reservations/views.py:reservation_new`, `reservations/status.py:daily_status`, `templates/reservations/new.html`, `done.html`, `_status.html`이다.
- `reservations/urls.py`와 `templates/base.html`, `templates/partials/header_extra.html`은 「공용 코드」 목록에 있어 행에 따로 적지 않았다. 픽업 예약 화면도 헤더를 그리므로 `header_extra.html`이 바뀌면 이 화면의 테스트도 돌린다.

## 공통

문제에 속하지 않는 공통 테스트다(`catalog/tests/test_smoke.py`, `check.py all`의 「공통 테스트」). 검증 기준 번호가 없어 번호 칸은 `-`이다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-COMMON-001 | 주요 화면이 열린다 | catalog/urls.py (공용)<br>catalog/views.py:home, product_list<br>catalog/shop_views.py:product_detail<br>templates/base.html (공용) | T-COMMON-001-FUNC-001 → test_pages_open (홈, 상품 목록, 종류 필터(?category=cake), 상품 상세 주소를 열면 → 모두 응답 코드 200) | - |
