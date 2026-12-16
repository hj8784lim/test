"""공통 테스트와 문제 1, 2의 ID 검사(IdsTest), 그리고 그 검사 로직 자체의 시험(IdLogicTest)."""

from django.test import SimpleTestCase

from catalog.tests import ids
from catalog.tests.ids import IdChecks


class IdsTest(IdChecks, SimpleTestCase):
    problems = (ids.COMMON, 1, 2)


MAP = "\n".join([
    "## 문제 9",
    "",
    "| 기능 ID | 기능 | 코드 | 테스트(ID → 이름) | 번호 |",
    "|---|---|---|---|---|",
    "| F-CATALOG-001 | 목록 | a.py:f | T-CATALOG-001-FUNC-001 → test_r1_a (입력 → 정답)"
    "<br>T-CATALOG-001-FUNC-002 → test_r1_b (다른 입력 → 다른 정답) | R1 |",
    "| F-CATALOG-002 | 아직 테스트가 없는 기능 | a.py:g | | R2 |",
])
SOURCE = "\n".join([
    "class T:",
    "    # 기능: 목록 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001",
    "    # 경우: 입력 → 정답",
    "    def test_r1_a(self):",
    "        pass",
    "",
    "    # 기능: 목록 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-002",
    "    # 경우: 다른 입력 → 다른 정답",
    "    @decorator",
    "    def test_r1_b(self):",
    "        pass",
])


class IdLogicTest(SimpleTestCase):
    """검사가 틀린 자료는 잡고(실패 메시지에 까닭이 나온다) 맞는 자료는 통과시키는지 본다."""

    def run_check(self, check, map_text=MAP, source=SOURCE):
        return "\n".join(check(ids.parse_map(map_text), ids.parse_tests(source, "t.py", 9)))

    def assertCaught(self, check, expected, map_text=MAP, source=SOURCE):
        errors = self.run_check(check, map_text, source)
        self.assertIn(expected, errors, f"기대한 안내 「{expected}」가 없다: {errors or '아무것도 잡지 못했다'}")

    # 통과하는 경우

    def test_good_data_passes_every_check(self):
        for check in (ids.format_errors, ids.unique_errors, ids.match_errors):
            self.assertEqual(self.run_check(check), "", check.__name__)

    def test_row_with_empty_test_cell_is_skipped(self):
        source = SOURCE + "\n    # 기능: 이름 (R2) · F-CATALOG-002 · T-CATALOG-002-FUNC-001\n    # 경우: 입력 → 정답\n    def test_r2_x(self):\n        pass"
        self.assertEqual(self.run_check(ids.match_errors, source=source), "")

    def test_decorator_between_comment_and_def_is_allowed(self):
        tests = ids.parse_tests(SOURCE, "t.py", 9)
        self.assertEqual(tests[1]["feature"]["tid"], "T-CATALOG-001-FUNC-002")

    # 형식 검사가 잡는 경우

    def test_catches_bad_feature_id(self):
        self.assertCaught(ids.format_errors, "기능 ID 형식이 아니다", map_text=MAP.replace("F-CATALOG-002", "F-CATALOGUE-2"))

    def test_catches_test_id_of_another_feature(self):
        self.assertCaught(ids.format_errors, "다른 기능의 번호다", map_text=MAP.replace("T-CATALOG-001-FUNC-002", "T-PRICING-001-FUNC-002"))

    def test_catches_map_entry_without_case(self):
        self.assertCaught(ids.format_errors, "「(경우 → 정답)」이 없다", map_text=MAP.replace(" (다른 입력 → 다른 정답)", ""))

    def test_catches_comment_without_case_line(self):
        self.assertCaught(ids.format_errors, "「# 경우: 입력 → 정답」 줄이 하나 있어야 한다", source=SOURCE.replace("    # 경우: 입력 → 정답\n", ""))

    def test_catches_case_without_arrow(self):
        self.assertCaught(ids.format_errors, "→가 없다", source=SOURCE.replace("# 경우: 입력 → 정답", "# 경우: 입력과 정답"))

    def test_catches_malformed_feature_line(self):
        self.assertCaught(ids.format_errors, "형식이 아니다", source=SOURCE.replace("(R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001", "R1 F-CATALOG-001"))

    # 중복 검사가 잡는 경우

    def test_catches_duplicate_test_id_in_map(self):
        self.assertCaught(ids.unique_errors, "매핑의 테스트 ID T-CATALOG-001-FUNC-001: 2번", map_text=MAP.replace("FUNC-002", "FUNC-001"))

    def test_catches_duplicate_test_id_in_comments(self):
        self.assertCaught(ids.unique_errors, "테스트 주석의 테스트 ID T-CATALOG-001-FUNC-001: 2번", source=SOURCE.replace("FUNC-002", "FUNC-001"))

    def test_catches_duplicate_feature_row(self):
        self.assertCaught(ids.unique_errors, "매핑의 기능 ID F-CATALOG-002: 2번", map_text=MAP.replace("F-CATALOG-001", "F-CATALOG-002"))

    # 어긋남 검사가 잡는 경우

    def test_catches_comment_id_missing_from_map(self):
        self.assertCaught(ids.match_errors, "F-CATALOG-009이 매핑에 없다", source=SOURCE.replace("F-CATALOG-001 · T-CATALOG-001-FUNC-001", "F-CATALOG-009 · T-CATALOG-009-FUNC-001"))

    def test_catches_comment_id_different_from_map(self):
        self.assertCaught(ids.match_errors, "매핑의 F-CATALOG-001 행에 없다", source=SOURCE.replace("T-CATALOG-001-FUNC-001", "T-CATALOG-001-FUNC-009"))

    def test_catches_renamed_function(self):
        self.assertCaught(ids.match_errors, "test_r1_a」과 같은 테스트 주석이 없다", source=SOURCE.replace("def test_r1_a", "def test_r1_renamed"))

    def test_catches_test_missing_from_map(self):
        without_b = MAP.replace("<br>T-CATALOG-001-FUNC-002 → test_r1_b (다른 입력 → 다른 정답)", "")
        self.assertCaught(ids.match_errors, "t.py test_r1_b: T-CATALOG-001-FUNC-002와 이 함수 이름이", map_text=without_b)

    def test_catches_different_feature_name(self):
        self.assertCaught(ids.match_errors, "기능 이름이 매핑과 다르다", source=SOURCE.replace("# 기능: 목록 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001", "# 기능: 다른 이름 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001"))

    def test_catches_different_number(self):
        self.assertCaught(ids.match_errors, "검증 기준 번호가 서로 다르다", source=SOURCE.replace("(R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001", "(R9) · F-CATALOG-001 · T-CATALOG-001-FUNC-001"))

    def test_catches_different_case(self):
        self.assertCaught(ids.match_errors, "「경우」가 매핑과 다르다", source=SOURCE.replace("# 경우: 입력 → 정답", "# 경우: 입력 → 다른 정답"))
