"""문제 2 회원가: 재현 테스트. 고치기 전에는 실패하는 것이 정상이고, 고친 뒤에는 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        bread = make_category("식빵", "bread", display_order=1)
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    # 경우: 골드, 호두 깜빠뉴(정가 4,350원) 2개 → 장바구니 단가 3,910원은 상세 회원가와 같고, 장바구니 합계 7,820원은 주문 금액과 같다
    def test_c1_cart_unit_matches_detail_price(self):
        # Given: setUp의 호두 깜빠뉴 4,350원
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")  # When
        self.assertEqual(seen["detail"], "3,910원", f"상세 회원가: 화면 '{seen['detail']}', 정답 '3,910원'")  # Then
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 '{seen['cart_unit']}', 상세 회원가 '{seen['detail']}'")
        self.assertEqual(seen["order_total"], "7,820원", f"주문 금액: 화면 '{seen['order_total']}', 정답 '7,820원'")
        self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 '{seen['cart_total']}', 주문 금액 '{seen['order_total']}'")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    # 경우: 할인율을 15%로 덮어쓴 골드, 호두 깜빠뉴 2개 → 목록, 상세, 장바구니, 주문, 헤더 배너 5곳 모두 따른다(3,690원, 배너 「골드 회원 15% 할인」)
    def test_g1_all_screens_follow_rate_setting(self):
        # Given: 할인율을 15%로 덮어쓴다(이 테스트 안에서만)
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")  # When
        report = follow_report(seen)
        for screen, (follows, shown) in report.items():  # Then
            with self.subTest(screen=screen):
                self.assertTrue(follows, f"{screen} 화면이 15%를 따르지 않는다: 화면 '{shown}'")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    # 경우: 화면 코드(catalog의 .py, templates의 .html)를 읽으면 → 설정 참조 1곳, 하드코딩 0곳
    def test_g2_rate_is_read_in_one_place_and_not_hardcoded(self):
        found = source_report()  # When
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {len(found['setting_reads'])}곳: {found['setting_reads']}")  # Then
        self.assertEqual(found["literals"], [], f"하드코딩 {len(found['literals'])}곳: {found['literals']}")
