"""문제 3 픽업 예약: 회귀 테스트. 고치기 전후 모두 통과해야 한다.

지금 시각은 모든 테스트에서 2026-12-01(화) 14:00(서울 시각)으로 고정한다. 날짜와 요일은 이 시각으로 계산했다.
12-01 화, 12-02 수, 12-03 목, 12-05 토, 12-06 일, 12-07 월, 12-08 화(7일째), 12-09 수(8일째).
공통 조건: 본점 08:00~20:00, 월요일 휴무, 상품 호두 깜빠뉴, 하루 한도는 따로 정하지 않으면 기본 20개.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
TIME_MSG = "픽업 시각은 08:00~19:30 사이여야 합니다."
LEAD_MSG = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
DAYS_MSG = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
QUANTITY_MSG = "한 번에 1~10개까지 예약할 수 있습니다."
LIMIT_MSG = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupFeatureTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)

    def set_limit(self, limit):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=limit)

    def assert_accepted(self, result, before):
        self.assertTrue(result["ok"], f"예약 완료여야 하는데 「{result['message']}」")
        after = saved_counts()
        self.assertEqual(after["reservations"], before["reservations"] + 1)
        self.assertEqual(after["notifications"], before["notifications"] + 1)

    def assert_rejected(self, result, before, message):
        self.assertEqual(result["message"], message)
        self.assertEqual(saved_counts(), before)  # 거절하면 아무것도 저장하지 않는다

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    # 경우: 수요일 12-02 11:00, 2개 → 「예약 완료」, 예약 1건, 알림 1건
    def test_ok_valid_reservation_saves_one_reservation_and_one_notification(self):
        with frozen_now(NOW):
            # Given: 아무 예약도 없다
            self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})
            # When: 수요일 11:00에 2개를 예약한다
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
        # Then: 예약 완료 문구와 예약 1건, 알림 1건
        self.assertTrue(result["message"].startswith("예약 완료: 확인 번호 P"), result["message"])
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    # 경우: 19:30 → 예약 완료 / 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」 / 08:00 → 예약 완료 / 07:59 → 같은 안내로 거절
    def test_rp2_pickup_time_within_opening_hours_until_30_minutes_before_close(self):
        rows = [("19:30", None), ("19:31", TIME_MSG), ("08:00", None), ("07:59", TIME_MSG)]  # 정답 데이터셋 한 줄 = 한 행
        for pickup_time, message in rows:
            with self.subTest(pickup_time=pickup_time):
                with frozen_now(NOW):
                    before = saved_counts()  # Given: 지금까지 저장된 수
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", pickup_time)  # When
                # Then
                if message is None:
                    self.assert_accepted(result, before)
                else:
                    self.assert_rejected(result, before, message)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    # 경우: 지금이 14:00일 때 16:00 → 예약 완료 / 지금이 14:00일 때 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」
    def test_rp3_pickup_from_two_hours_after_now(self):
        rows = [("16:00", None), ("15:59", LEAD_MSG)]
        for pickup_time, message in rows:
            with self.subTest(pickup_time=pickup_time):
                with frozen_now(NOW):
                    before = saved_counts()  # Given: 지금은 12-01 14:00
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", pickup_time)  # When: 오늘 픽업
                # Then
                if message is None:
                    self.assert_accepted(result, before)
                else:
                    self.assert_rejected(result, before, message)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    # 경우: 지금이 12-01일 때 12-08(7일째) 11:00 → 예약 완료 / 12-09(8일째) 11:00 → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」
    def test_rp4_pickup_date_within_seven_days(self):
        rows = [("2026-12-08", None), ("2026-12-09", DAYS_MSG)]
        for pickup_date, message in rows:
            with self.subTest(pickup_date=pickup_date):
                with frozen_now(NOW):
                    before = saved_counts()  # Given
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")  # When
                # Then
                if message is None:
                    self.assert_accepted(result, before)
                else:
                    self.assert_rejected(result, before, message)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    # 경우: 수량 1 → 예약 완료 / 수량 0 → 「한 번에 1~10개까지 예약할 수 있습니다.」 / 수량 10 → 예약 완료 / 수량 11 → 같은 안내로 거절
    def test_rp5_quantity_from_one_to_ten(self):
        rows = [(1, None), (0, QUANTITY_MSG), (10, None), (11, QUANTITY_MSG)]
        for quantity, message in rows:
            with self.subTest(quantity=quantity):
                with frozen_now(NOW):
                    before = saved_counts()  # Given
                    result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")  # When
                # Then
                if message is None:
                    self.assert_accepted(result, before)
                else:
                    self.assert_rejected(result, before, message)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    # 경우: 하루 한도 12개, 같은 시각 11:00에 10개가 있을 때 11:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 / 11:00에 2개 → 예약 완료
    def test_rp6_same_time_over_daily_limit_is_rejected_with_remaining(self):
        rows = [("2026-12-02", 3, LIMIT_MSG), ("2026-12-03", 2, None)]  # 행마다 날짜를 달리해 서로 섞이지 않게 한다
        self.set_limit(12)  # Given: 본점 호두 깜빠뉴의 하루 한도 12개
        for pickup_date, quantity, message in rows:
            with self.subTest(quantity=quantity):
                with frozen_now(NOW):
                    # Given: 그날 11:00에 이미 10개
                    first = reserve(self.client, self.store, SLUG, 10, pickup_date, "11:00")
                    self.assertTrue(first["ok"], first["message"])
                    before = saved_counts()
                    # When: 같은 시각 11:00에 이번 수량을 예약
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, "11:00")
                # Then
                if message is None:
                    self.assert_accepted(result, before)
                else:
                    self.assert_rejected(result, before, message)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    # 경우: 수량 11과 12-09 → 수량 안내 / 12-09 07:00 → 날짜 안내 / 오늘 12-01 07:00 → 영업시간 안내 / 오늘 12-01 15:00 수량 5 한도 3 → 2시간 안내
    def test_prio_highest_priority_message_only(self):
        # (수량, 날짜, 시각, 한도, 정답 안내): 수량 > 날짜 > 영업시간 > 2시간 > 한도
        rows = [
            (11, "2026-12-09", "11:00", None, QUANTITY_MSG),  # 수량과 날짜를 함께 어김
            (2, "2026-12-09", "07:00", None, DAYS_MSG),  # 날짜와 영업시간을 함께 어김
            (2, "2026-12-01", "07:00", None, TIME_MSG),  # 영업시간과 2시간을 함께 어김
            (5, "2026-12-01", "15:00", 3, LEAD_MSG),  # 2시간과 한도를 함께 어김
        ]
        for quantity, pickup_date, pickup_time, limit, message in rows:
            with self.subTest(quantity=quantity, pickup_date=pickup_date, pickup_time=pickup_time):
                DailyCapacity.objects.all().delete()
                if limit:
                    self.set_limit(limit)  # Given
                with frozen_now(NOW):
                    before = saved_counts()
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)  # When
                # Then: 안내 하나만, 저장은 없다
                self.assert_rejected(result, before, message)
