"""문제 2 회원가: 지킬 기능(회귀) 테스트. 고치기 전후 모두 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 첫 토막(p1, p2 ...)이 harness/CONTRACT-2.md 표의 번호다.
골드 4,350원 상품의 장바구니 단가는 지금 틀리게 나오는 알려진 버그라서(재현 테스트 C1이 맡는다) 여기서는 읽지 않는다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices, set_tier

BANNER = re.compile(r'id="member-banner"[^>]*>(.*?)</', re.S)


class PricingTestCase(TestCase):
    def setUp(self):
        self.bread = make_category("식빵", "bread", display_order=1)

    def check(self, actual, expected, situation):
        self.assertEqual(actual, expected, f"{situation}: 화면 '{actual}', 정답 '{expected}'")

    def banner_on(self, url):
        html = self.client.get(url).content.decode("utf-8")
        found = BANNER.search(html)
        return " ".join(found.group(1).split()) if found else ""


class BasicTierPriceTest(PricingTestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    # 경우: 정가 4,350원 상품을 일반 등급으로 / 같은 상품을 골드 등급으로 → 4,350원 / 3,910원
    def test_p1_basic_shows_list_price_and_gold_shows_member_price(self):
        for tier, expected in [("basic", "4,350원"), ("gold", "3,910원")]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(tier=tier):
                make_product("호두 깜빠뉴", self.bread, price=4350, slug=f"walnut-{tier}")  # Given
                seen = screen_prices(self.client, f"walnut-{tier}", quantity=1, tier=tier)  # When
                for screen in ["list", "detail", "order_unit"]:  # Then
                    self.check(seen[screen], expected, f"{tier} 등급 정가 4,350원의 {screen} 화면")
                if tier == "basic":
                    self.check(seen["cart_unit"], expected, "basic 등급 정가 4,350원의 장바구니 단가")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-002
    # 경우: 일반 등급, 정가 2,995원 상품 3개 → 단가 2,995원, 줄 금액 8,985원, 배너 없음
    def test_p1_basic_three_items_keep_list_price_without_banner(self):
        make_product("소금 빵", self.bread, price=2995, slug="salt-bread")  # Given
        seen = screen_prices(self.client, "salt-bread", quantity=3, tier="basic")  # When
        for screen in ["list", "detail", "cart_unit", "order_unit"]:  # Then
            self.check(seen[screen], "2,995원", f"일반 등급 정가 2,995원의 {screen} 화면")
        self.check(seen["cart_line"], "8,985원", "일반 등급 2,995원 3개의 장바구니 줄 금액")
        self.check(seen["order_total"], "8,985원", "일반 등급 2,995원 3개의 주문 금액")
        self.check(seen["banner"], "", "일반 등급의 배너")


class GoldPriceTest(PricingTestCase):
    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    # 경우: 정가 4,350원(버릴 끝자리가 있다) / 정가 5,000원(버릴 끝자리가 없다) → 3,910원 / 4,500원
    def test_p2_gold_price_cuts_rate_and_floors_to_10(self):
        for price, expected in [(4350, "3,910원"), (5000, "4,500원")]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(price=price):
                make_product("시험 빵", self.bread, price=price, slug=f"gold-{price}")  # Given
                seen = screen_prices(self.client, f"gold-{price}", quantity=1, tier="gold")  # When
                for screen in ["list", "detail", "order_unit"]:  # Then
                    self.check(seen[screen], expected, f"골드 등급 정가 {price}원의 {screen} 화면")
                if price == 5000:
                    self.check(seen["cart_unit"], expected, "골드 등급 정가 5,000원의 장바구니 단가")


class LineAndTotalTest(PricingTestCase):
    def order_total_of(self, tier, items):
        """items = [(slug, 수량), ...]을 담아 주문하고 주문 완료 화면의 주문 금액 글자를 읽는다."""
        set_tier(self.client, tier)
        self.client.post("/cart/clear/")
        for slug, quantity in items:
            self.client.post(f"/cart/add/{slug}/", {"quantity": quantity})
        html = self.client.post("/order/", follow=True).content.decode("utf-8")
        found = re.search(r'id="order-total"[^>]*>(.*?)</', html, flags=re.S)
        return " ".join(found.group(1).split()) if found else ""

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    # 경우: 골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 7,820원
    def test_p3_gold_line_total_is_unit_times_quantity(self):
        make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-line")  # Given
        seen = screen_prices(self.client, "walnut-line", quantity=2, tier="gold")  # When
        self.check(seen["order_total"], "7,820원", "골드 회원가 3,910원 2개의 주문 금액(줄이 하나라 줄 금액과 같다)")  # Then

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    # 경우: 골드 주문, 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원
    def test_p3_gold_order_total_sums_line_totals(self):
        make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-sum")  # Given
        make_product("시험 빵", self.bread, price=5000, slug="plain-sum")
        total = self.order_total_of("gold", [("walnut-sum", 2), ("plain-sum", 1)])  # When
        self.check(total, "12,320원", "골드 3,910원 2개 + 4,500원 1개의 주문 금액")  # Then

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-003
    # 경우: 골드 주문, 회원가 4,500원 상품 2개 → 장바구니 줄 금액 9,000원, 장바구니 합계 9,000원, 주문 금액 9,000원
    def test_p3_cart_line_and_total_follow_unit_times_quantity(self):
        make_product("시험 빵", self.bread, price=5000, slug="plain-cart")  # Given
        seen = screen_prices(self.client, "plain-cart", quantity=2, tier="gold")  # When
        self.check(seen["cart_line"], "9,000원", "골드 4,500원 2개의 장바구니 줄 금액")  # Then
        self.check(seen["cart_total"], "9,000원", "골드 4,500원 2개의 장바구니 합계")
        self.check(seen["order_total"], "9,000원", "골드 4,500원 2개의 주문 금액")


class BannerTest(PricingTestCase):
    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    # 경우: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」
    def test_p4_banner_shows_applied_rate(self):
        make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-banner")  # Given
        seen = screen_prices(self.client, "walnut-banner", quantity=1, tier="gold")  # When
        self.check(seen["banner"], "골드 회원 10% 할인", "골드 등급 상세 화면의 배너")  # Then
        self.check(self.banner_on("/"), "골드 회원 10% 할인", "골드 등급 홈 화면의 배너")
