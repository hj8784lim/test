"""문제 1 상품 목록: 지킬 기능(회귀) 테스트. 고치기 전후 모두 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 첫 토막(r4, c1 ...)이 harness/CONTRACT-1.md 표의 번호다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ListPageTestCase(TestCase):
    def list_rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 코드 {response.status_code}")
        return read_rows(response.content)

    def detail_rating(self, slug):
        html = self.client.get(f"/products/{slug}/").content.decode("utf-8")
        found = DETAIL_RATING.search(html)
        return " ".join(found.group(1).split()) if found else None

    def check(self, actual, expected, situation):
        self.assertEqual(actual, expected, f"{situation}: 화면 '{actual}', 정답 '{expected}'")


class ActiveOnlyTest(ListPageTestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_inactive_product_is_hidden(self):
        cake = make_category("케이크", "cake", 1)
        for name in ["판매 가", "판매 나", "판매 다", "판매 라", "판매 마"]:
            make_product(name, cake)
        make_product("중지 상품", cake, is_active=False)
        rows = self.list_rows()
        self.check(len(rows), 5, "판매 중 5개 + 판매 중지 1개일 때 줄 수(개)")
        self.assertNotIn("중지 상품", names(rows), "판매 중지 상품이 목록에 보인다")

    # 판매 중인 상품만 목록에 보인다
    def test_r1_no_active_product_shows_empty_message(self):
        make_product("중지 상품", make_category("케이크", "cake", 1), is_active=False)
        response = self.client.get("/products/")
        self.check(len(read_rows(response.content)), 0, "판매 중 0개 + 판매 중지 1개일 때 줄 수(개)")
        self.assertContains(response, "판매 중인 상품이 없습니다.")


class OrderTest(ListPageTestCase):
    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name_order(self):
        bread = make_category("식빵", "bread", display_order=2)  # 종류 순서와 등록 순서를 일부러 다르게 둔다
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.check(names(self.list_rows()), ["녹차 롤", "호두 롤", "우유 식빵"], "등록 순서 식빵, 호두 롤, 녹차 롤")


class IngredientsTest(ListPageTestCase):
    def ingredients_of(self, ingredients):
        make_product("시험 상품", make_category("케이크", "cake", 1), ingredients=ingredients)
        return by_name(self.list_rows())["시험 상품"]["ingredients"]

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_are_all_shown(self):
        self.check(self.ingredients_of(["호두", "밀가루", "버터"]), "밀가루, 버터, 호두", "재료 3개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_show_three_and_rest_count(self):
        self.check(self.ingredients_of(["호두", "버터", "밀가루", "설탕"]), "밀가루, 버터, 설탕 외 1개", "재료 4개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_are_sorted_not_in_insertion_order(self):
        self.check(
            self.ingredients_of(["호두", "버터", "밀가루", "설탕", "달걀"]), "달걀, 밀가루, 버터 외 2개",
            "이름순과 다르게 넣은 재료 5개",
        )


class StockTest(ListPageTestCase):
    def stock_of(self, stocks, reviews=()):
        product = make_product(
            "시험 상품", make_category("케이크", "cake", 1), ingredients=["밀가루", "버터", "설탕", "호두"],
            stocks=stocks, reviews=reviews,
        )
        return by_name(self.list_rows())[product.name]["stock"]

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sum_counts_only_open_stores(self):
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        # 리뷰와 재료도 함께 두어, 여러 표를 한 번에 JOIN해 합계가 부풀려지는 실수를 잡는다
        stock = self.stock_of([(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, (1, True)])
        self.check(stock, "7개", "영업 매장 3개 + 4개, 휴업 매장 10개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_only_closed_store_stock_is_soldout(self):
        stock = self.stock_of([(make_store("본점"), 0), (make_store("수원점", is_open=False), 5)])
        self.check(stock, "품절", "영업 매장 0개, 휴업 매장 5개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_is_soldout_and_one_is_shown(self):
        open_store = make_store("본점")
        category = make_category("케이크", "cake", 1)
        make_product("재고 없음", category, stocks=[(open_store, 0)])
        make_product("재고 한 개", category, stocks=[(open_store, 1)])
        make_product("재고 행 없음", category)
        rows = by_name(self.list_rows())
        self.check(rows["재고 없음"]["stock"], "품절", "영업 매장 재고 0개")
        self.check(rows["재고 한 개"]["stock"], "1개", "영업 매장 재고 1개")
        self.check(rows["재고 행 없음"]["stock"], "품절", "재고 기록이 아예 없을 때")


class RatingTest(ListPageTestCase):
    def rating_of(self, reviews):
        product = make_product("시험 상품", make_category("케이크", "cake", 1), reviews=reviews)
        return by_name(self.list_rows())[product.name]["rating"]

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_excludes_hidden_and_rounds_half_up(self):
        self.check(self.rating_of([4, 4, 5, 4, (1, True)]), "4.3 (4)", "보이는 리뷰 4, 4, 5, 4점 + 숨김 1점(평균 4.25)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_visible_review_shows_no_review(self):
        category = make_category("케이크", "cake", 1)
        make_product("리뷰 없는 상품", category)
        make_product("숨김만 있는 상품", category, reviews=[(2, True)])
        rows = by_name(self.list_rows())
        self.check(rows["리뷰 없는 상품"]["rating"], "리뷰 없음", "리뷰 0개")
        self.check(rows["숨김만 있는 상품"]["rating"], "리뷰 없음", "숨김 리뷰만 1개")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review_shows_one_decimal(self):
        self.check(self.rating_of([5]), "5.0 (1)", "리뷰 1개(5점)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_just_below_half_is_not_rounded_up(self):
        self.check(self.rating_of([4, 4, 4, 4, 5]), "4.2 (5)", "리뷰 4, 4, 4, 4, 5점(평균 4.2)")


class DetailLinkTest(ListPageTestCase):
    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_product_name_links_to_detail(self):
        make_product("딸기 케이크", make_category("케이크", "cake", 1), slug="cake-001")
        row = by_name(self.list_rows())["딸기 케이크"]
        self.check(row["href"], "/products/cake-001/", "slug cake-001인 상품의 링크 주소")
        detail = self.client.get(row["href"])
        self.assertContains(detail, "딸기 케이크")


class FreshnessTest(ListPageTestCase):
    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_is_visible_on_next_request(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("시험 상품", make_category("케이크", "cake", 1), stocks=[(main, 3), (gangnam, 4)])
        self.check(by_name(self.list_rows())["시험 상품"]["stock"], "7개", "바꾸기 전 본점 3개 + 강남점 4개")
        Stock.objects.filter(store=main, product=product).update(quantity=8)
        self.check(by_name(self.list_rows())["시험 상품"]["stock"], "12개", "본점 3개 -> 8개로 바꾼 뒤 새로 고침")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_is_visible_on_next_request(self):
        product = make_product("시험 상품", make_category("케이크", "cake", 1), reviews=[5])
        self.check(by_name(self.list_rows())["시험 상품"]["rating"], "5.0 (1)", "바꾸기 전 리뷰 5점 1개")
        Review.objects.create(product=product, rating=3)
        self.check(by_name(self.list_rows())["시험 상품"]["rating"], "4.0 (2)", "3점 리뷰를 더한 뒤 새로 고침")
        Review.objects.filter(product=product, rating=3).update(is_hidden=True)
        self.check(by_name(self.list_rows())["시험 상품"]["rating"], "5.0 (1)", "3점 리뷰를 숨긴 뒤 새로 고침")


class DetailRatingTest(ListPageTestCase):
    # 상품 상세의 별점도 목록과 같게 보인다
    def test_c1_detail_rating_matches_list(self):
        category = make_category("케이크", "cake", 1)
        rated = make_product("별점 있는 상품", category, reviews=[4, 4, 5, 4, (1, True)])
        unrated = make_product("별점 없는 상품", category, reviews=[(2, True)])
        rows = by_name(self.list_rows())
        self.check(self.detail_rating(rated.slug), "4.3 (4)", "상세 화면, 보이는 리뷰 4, 4, 5, 4점 + 숨김 1점")
        self.check(self.detail_rating(rated.slug), rows["별점 있는 상품"]["rating"], "목록과 상세의 별점")
        self.check(self.detail_rating(unrated.slug), "리뷰 없음", "상세 화면, 숨김 리뷰만 있을 때")
        self.check(rows["별점 없는 상품"]["rating"], "리뷰 없음", "목록 화면, 숨김 리뷰만 있을 때")


class CategoryColumnTest(ListPageTestCase):
    # 목록의 종류 칸에 상품의 종류 이름이 보인다
    def test_c2_category_column_shows_category_name(self):
        make_product("호두 롤", make_category("케이크", "cake", 1))
        make_product("우유 식빵", make_category("식빵", "bread", 2))
        rows = by_name(self.list_rows())
        self.check(rows["호두 롤"]["category"], "케이크", "케이크 상품의 종류 칸")
        self.check(rows["우유 식빵"]["category"], "식빵", "식빵 상품의 종류 칸")


class CategoryFilterTest(ListPageTestCase):
    # 종류를 고르면 그 종류의 판매 중인 상품만 목록에 보인다
    def test_c3_filter_shows_only_selected_active_category(self):
        cake, bread = make_category("케이크", "cake", 1), make_category("식빵", "bread", 2)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        make_product("중지 롤", cake, is_active=False)
        make_product("우유 식빵", bread)
        self.check(names(self.list_rows("/products/?category=cake")), ["녹차 롤", "호두 롤"], "케이크를 고른 목록")
        self.check(names(self.list_rows("/products/?category=bread")), ["우유 식빵"], "식빵을 고른 목록")

    # 종류를 고르면 그 종류의 판매 중인 상품만 목록에 보인다
    def test_c3_filter_buttons_show_active_counts(self):
        cake, bread = make_category("케이크", "cake", 1), make_category("식빵", "bread", 2)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        make_product("중지 롤", cake, is_active=False)
        make_product("우유 식빵", bread)
        response = self.client.get("/products/")
        self.assertContains(response, "케이크 (2)")
        self.assertContains(response, "식빵 (1)")
