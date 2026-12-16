"""ID 검사의 공통 로직: 매핑(notes/FEATURE_MAP.md)과 테스트 주석이 규칙에 맞고 서로 같은지 본다.

형식은 CLAUDE.md 「ID 규칙」과 「이름 규칙」을 따른다. 테스트 바로 위에 주석 두 줄이 있어야 한다.

    # 기능: 기능 이름 (검증 기준 번호) · F-... · T-...
    # 경우: 입력 → 정답

매핑의 「테스트(ID → 이름)」 칸은 한 테스트마다 `T-... → 함수 이름 (경우 → 정답)`이다.
검사 함수는 읽어 온 자료(parse_map, parse_tests의 결과)를 받아 어긋난 곳의 목록을 돌려준다.
그래서 test_2_ids.py의 자체 테스트가 만든 자료로도 돌려 볼 수 있다.
"""

import re
from collections import Counter
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
FEATURE_MAP = APP / "notes" / "FEATURE_MAP.md"

DOMAIN = r"(?:CATALOG|PRICING|PICKUP|COMMON)"
NUMBER = r"(?!000)\d{3}"
FEATURE_ID = re.compile(rf"F-{DOMAIN}-{NUMBER}")
TEST_ID = re.compile(rf"T-({DOMAIN}-{NUMBER})-(?:FUNC|REG|INT|PERF)-{NUMBER}")

COLUMNS = 5
COMMON = 0  # 「## 공통」 절의 번호. 문제에 속하지 않는 테스트(test_smoke.py)가 있다
PROBLEMS = (COMMON, 1, 2, 3)
HEADING = re.compile(r"## (?:문제 (\d+)|공통)")
FEATURE_LINE = re.compile(r"# 기능: (?P<name>.+) \((?P<number>[^()]+)\) · (?P<fid>\S+) · (?P<tid>\S+)")
CASE_LINE = re.compile(r"# 경우: (?P<case>.+)")
ENTRY = re.compile(r"(?P<tid>\S+) → (?P<name>test_\w+)(?: \((?P<case>.+)\))?")


def parse_entry(raw):
    match = ENTRY.fullmatch(raw)
    return {"raw": raw, **(match.groupdict() if match else {"tid": None, "name": None, "case": None})}


def parse_map(text):
    """매핑의 「## 문제 N」, 「## 공통」 표를 [{problem, cells, feature, name, number, tests}]로 읽는다."""
    rows, problem = [], None
    for line in text.splitlines():
        if line.startswith("## "):
            heading = HEADING.match(line)
            problem = (int(heading.group(1)) if heading.group(1) else COMMON) if heading else None
        elif problem is not None and line.startswith("|") and not set(line) <= set("|-: "):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if cells[0] == "기능 ID":
                continue
            raws = cells[3].split("<br>") if len(cells) == COLUMNS and cells[3] else []
            rows.append({
                "problem": problem, "cells": cells, "feature": cells[0],
                "name": cells[1] if len(cells) > 1 else "", "number": cells[4] if len(cells) == COLUMNS else "",
                "tests": [parse_entry(raw.strip()) for raw in raws],
            })
    return rows


def describe(file, problem, name, block):
    """테스트 바로 위 주석 줄(block)을 읽는다. 형식이 틀리면 errors에 이유를 적는다."""
    test = {"file": file, "problem": problem, "name": name, "feature": None, "case": None, "errors": []}
    feature_lines = [line for line in block if line.startswith("# 기능:")]
    case_lines = [line for line in block if line.startswith("# 경우:")]
    if len(feature_lines) != 1:
        test["errors"].append("바로 위 주석에 「# 기능: 이름 (번호) · F-... · T-...」 줄이 하나 있어야 한다")
    elif FEATURE_LINE.fullmatch(feature_lines[0]):
        test["feature"] = FEATURE_LINE.fullmatch(feature_lines[0]).groupdict()
    else:
        test["errors"].append("「# 기능: 이름 (번호) · F-... · T-...」 형식이 아니다")
    if len(case_lines) != 1:
        test["errors"].append("바로 위 주석에 「# 경우: 입력 → 정답」 줄이 하나 있어야 한다")
    elif not CASE_LINE.fullmatch(case_lines[0]):
        test["errors"].append("「# 경우: 입력 → 정답」 형식이 아니다")
    else:
        test["case"] = CASE_LINE.fullmatch(case_lines[0]).group("case")
        if "→" not in test["case"]:
            test["errors"].append("「경우」는 「입력 → 정답」 꼴이어야 한다(→가 없다)")
    return test


def parse_tests(text, file, problem):
    """테스트 파일의 테스트마다 [{file, problem, name, feature, case, errors}]를 읽는다."""
    found, block = [], []
    for line in text.splitlines():
        line = line.strip()
        name = re.match(r"def (test_\w+)", line)
        if name:
            found.append(describe(file, problem, name.group(1), block))
        if line.startswith("#"):
            block.append(line)
        elif not line.startswith("@"):  # 주석과 테스트 사이의 데코레이터는 건너뛴다
            block = []
    return found


def map_rows():
    return parse_map(FEATURE_MAP.read_text(encoding="utf-8"))


def commented_tests(problem):
    if problem == COMMON:
        files = [APP / "catalog" / "tests" / "test_smoke.py"]
    else:
        files = [file for kind in ("features", "problem") for file in sorted(APP.glob(f"*/tests/test_{problem}_{kind}.py"))]
    return [test for file in files for test in parse_tests(file.read_text(encoding="utf-8"), file.name, problem)]


def format_errors(rows, tests):
    """ID와 주석, 매핑 칸의 형식이 규칙대로인가."""
    errors = []
    for row in rows:
        feature = row["feature"]
        if len(row["cells"]) != COLUMNS:
            errors.append(f"매핑 {feature}: 칸이 {len(row['cells'])}개다({COLUMNS}개여야 한다)")
        if not FEATURE_ID.fullmatch(feature):
            errors.append(f"매핑 {feature}: 기능 ID 형식이 아니다")
        for entry in row["tests"]:
            match = entry["tid"] and TEST_ID.fullmatch(entry["tid"])
            if entry["tid"] is None:
                errors.append(f"매핑 {feature}: 「{entry['raw']}」은 「테스트 ID → 이름 (경우 → 정답)」 형식이 아니다")
                continue
            if not match:
                errors.append(f"매핑 {feature}: {entry['tid']}는 테스트 ID 형식이 아니다")
            elif f"F-{match.group(1)}" != feature:
                errors.append(f"매핑 {feature}: {entry['tid']}는 다른 기능의 번호다")
            if entry["case"] is None or "→" not in entry["case"]:
                errors.append(f"매핑 {feature}: {entry['name']}에 「(경우 → 정답)」이 없다")
    for test in tests:
        where = f"{test['file']} {test['name']}"
        errors += [f"{where}: {error}" for error in test["errors"]]
        feature = test["feature"]
        if feature and not FEATURE_ID.fullmatch(feature["fid"]):
            errors.append(f"{where}: {feature['fid']}는 기능 ID 형식이 아니다")
        if feature and not TEST_ID.fullmatch(feature["tid"]):
            errors.append(f"{where}: {feature['tid']}는 테스트 ID 형식이 아니다")
    return errors


def unique_errors(rows, tests):
    """ID는 저장소 안에서 고유해야 하므로 모든 문제의 자료를 함께 본다."""
    places = {
        "매핑의 기능 ID": [row["feature"] for row in rows],
        "매핑의 테스트 ID": [entry["tid"] for row in rows for entry in row["tests"] if entry["tid"]],
        "테스트 주석의 테스트 ID": [test["feature"]["tid"] for test in tests if test["feature"]],
    }
    return [f"{place} {found}: {count}번 나온다" for place, ids in places.items()
            for found, count in Counter(ids).items() if count > 1]


def match_errors(rows, tests):
    """매핑과 테스트 주석, 함수 이름이 서로 같은가. 테스트 칸이 빈 행(아직 테스트를 만들기 전)은 건너뛴다."""
    errors, commented = [], set()
    by_feature = {row["feature"]: row for row in rows}
    for test in tests:
        feature = test["feature"]
        if feature is None:  # 형식이 틀린 주석은 format_errors가 알린다
            continue
        where = f"{test['file']} {test['name']}"
        row = by_feature.get(feature["fid"])
        if row is None:
            errors.append(f"{where}: {feature['fid']}이 매핑에 없다")
            continue
        if not row["tests"]:
            continue
        entry = next((e for e in row["tests"] if e["tid"] == feature["tid"] and e["name"] == test["name"]), None)
        if entry is None:
            errors.append(f"{where}: {feature['tid']}와 이 함수 이름이 매핑의 {feature['fid']} 행에 없다")
            continue
        commented.add((feature["tid"], test["name"]))
        if feature["name"] != row["name"]:
            errors.append(f"{where}: 기능 이름이 매핑과 다르다(주석 「{feature['name']}」, 매핑 「{row['name']}」)")
        prefix = re.match(r"test_([a-z]+\d*)_", test["name"])
        if test["problem"] != COMMON and not (prefix and feature["number"] == row["number"] == prefix.group(1).upper()):
            errors.append(f"{where}: 검증 기준 번호가 서로 다르다(주석 {feature['number']}, 매핑 {row['number']}, 이름 {prefix and prefix.group(1)})")
        if test["case"] is not None and test["case"] != entry["case"]:
            errors.append(f"{where}: 「경우」가 매핑과 다르다(주석 「{test['case']}」, 매핑 「{entry['case']}」)")
    for row in rows:
        errors += [f"매핑 {row['feature']}: 「{entry['tid']} → {entry['name']}」과 같은 테스트 주석이 없다"
                   for entry in row["tests"] if entry["tid"] and (entry["tid"], entry["name"]) not in commented]
    return errors


class IdChecks:
    problems = ()  # 이 검사가 맡는 번호(문제 번호, 공통은 COMMON)

    def scope(self):
        rows = [row for row in map_rows() if row["problem"] in self.problems]
        return rows, [test for problem in self.problems for test in commented_tests(problem)]

    def report(self, errors):
        if errors:
            self.fail("\n".join(errors))

    def test_id_format(self):
        self.report(format_errors(*self.scope()))

    def test_id_is_unique(self):
        self.report(unique_errors(map_rows(), [test for problem in PROBLEMS for test in commented_tests(problem)]))

    def test_map_matches_test_comments(self):
        self.report(match_errors(*self.scope()))
