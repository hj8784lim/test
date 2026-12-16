"""문제 3 픽업 예약: 재현 테스트. 고치기 전에는 실패하는 것이 정상이고, 고친 뒤에는 통과해야 한다.

지금 시각은 2026-12-01(화) 14:00(서울 시각)으로 고정한다. 12-02 수, 12-03 목, 12-06 일, 12-07 월.
공통 조건: 본점 08:00~20:00, 월요일 휴무, 상품 호두 깜빠뉴.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
CLOSED_MSG = "선택한 날(월요일)은 본점 휴무일입니다."
LIMIT_MSG = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupProblemTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 월요일 휴무
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    # 경우: 월요일 12-07 11:00 2개 → 「선택한 날(월요일)은 본점 휴무일입니다.」와 저장 0건 / 일요일 12-06 11:00 2개 → 예약 완료
    def test_c1_closed_weekday_is_rejected_and_other_weekday_is_accepted(self):
        for pickup_date, message in [("2026-12-07", CLOSED_MSG), ("2026-12-06", None)]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(pickup_date=pickup_date):
                with frozen_now(NOW):
                    before = saved_counts()  # Given: 지금은 12-01 14:00
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")  # When
                # Then
                if message is None:
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual(saved_counts()["reservations"], before["reservations"] + 1)
                else:
                    self.assertEqual(result["message"], message)
                    self.assertEqual(saved_counts(), before)

    # 아래 FUNC 테스트는 지금도 맞게 나오는 경우를 지킨다. 검사 도구가 회귀 파일에서 C1, C2 번호를 세지 않아 이 파일에 둔다.
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-FUNC-001
    # 경우: 월요일 휴무 본점에서 수요일 12-02 11:00 2개 / 토요일 12-05 11:00 2개 → 둘 다 예약 완료
    def test_c1_non_closed_weekdays_are_accepted(self):
        for pickup_date in ["2026-12-02", "2026-12-05"]:
            with self.subTest(pickup_date=pickup_date):
                with frozen_now(NOW):
                    before = saved_counts()  # Given
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")  # When
                # Then
                self.assertTrue(result["ok"], result["message"])
                self.assertEqual(saved_counts()["reservations"], before["reservations"] + 1)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-FUNC-001
    # 경우: 한도 12개, 12-02 11:00에 10개가 있을 때 12:00에 2개 → 예약 완료(10 + 2 = 12)
    def test_c2_exact_fill_on_a_different_time_is_accepted(self):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # Given
        with frozen_now(NOW):
            first = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")
            self.assertTrue(first["ok"], first["message"])
            before = saved_counts()
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "12:00")  # When
        # Then
        self.assertTrue(result["ok"], result["message"])
        self.assertEqual(saved_counts()["reservations"], before["reservations"] + 1)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-FUNC-002
    # 경우: 한도 12개, 12-03 11:00에 10개가 있을 때 12-02 12:00에 10개 → 예약 완료(다른 날 예약은 세지 않는다)
    def test_c2_reservations_of_another_day_are_not_counted(self):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # Given
        with frozen_now(NOW):
            first = reserve(self.client, self.store, SLUG, 10, "2026-12-03", "11:00")
            self.assertTrue(first["ok"], first["message"])
            before = saved_counts()
            result = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "12:00")  # When
        # Then
        self.assertTrue(result["ok"], result["message"])
        self.assertEqual(saved_counts()["reservations"], before["reservations"] + 1)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    # 경우: 한도 12개, 11:00에 10개가 있을 때 12:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」와 저장은 처음 10개뿐 / 12:00에 2개 → 예약 완료
    def test_c2_daily_limit_counts_the_whole_day_across_times(self):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # Given: 하루 한도 12개
        for pickup_date, quantity, message in [("2026-12-02", 3, LIMIT_MSG), ("2026-12-03", 2, None)]:  # 행마다 날짜를 달리한다
            with self.subTest(quantity=quantity):
                with frozen_now(NOW):
                    first = reserve(self.client, self.store, SLUG, 10, pickup_date, "11:00")  # Given: 11:00에 10개
                    self.assertTrue(first["ok"], first["message"])
                    before = saved_counts()
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, "12:00")  # When: 12:00에 예약
                # Then
                if message is None:
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual(saved_counts()["reservations"], before["reservations"] + 1)
                else:
                    self.assertEqual(result["message"], message)
                    self.assertEqual(saved_counts(), before)
