"""문제 3의 ID 검사: 형식, 중복, 매핑과 테스트 주석의 어긋남."""

from django.test import SimpleTestCase

from catalog.tests.ids import IdChecks


class IdsTest(IdChecks, SimpleTestCase):
    problems = (3,)
