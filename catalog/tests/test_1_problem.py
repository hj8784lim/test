"""문제 1 상품 목록: 재현 테스트. 고치기 전에는 실패하는 것이 정상이고, 고친 뒤에는 통과해야 한다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

MAX_QUERIES = 8


class QueryCountTest(TestCase):
    def queries_to_open_list(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries)

    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1) · F-CATALOG-011 · T-CATALOG-011-REG-001
    # 경우: 상품 5개일 때와 20개를 더해 25개일 때 → 쿼리 수가 같고(증가 0) 8개 이하
    def test_g1_query_count_does_not_grow_with_product_count(self):
        category = make_category("대량", "bulk", display_order=99)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        few = self.queries_to_open_list()
        make_products(20, category, stores)
        many = self.queries_to_open_list()
        self.assertEqual(
            many, few, f"상품 5개 -> 쿼리 {few}개, 상품 25개 -> 쿼리 {many}개({many - few}개 증가)"
        )
        self.assertLessEqual(many, MAX_QUERIES, f"상품 25개 -> 쿼리 {many}개(기준 {MAX_QUERIES}개 이하)")
