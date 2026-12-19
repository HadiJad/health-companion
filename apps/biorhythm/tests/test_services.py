"""آزمون‌های سرویس محاسبه و تحلیل بیوریتم (کاملاً محلی و قطعی)."""
from __future__ import annotations

import math
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import translation

from apps.tracking.models import Profile

from ..services import (
    ALL_KEYS,
    ALLOWED_FUTURE_DAYS,
    AVERAGE_KEY,
    CYCLE_BY_KEY,
    CYCLE_DEFINITIONS,
    DEFAULT_FUTURE_DAYS,
    PAST_DAYS,
    PRIMARY_KEYS,
    SECONDARY_KEYS,
    chart_series_for_keys,
    compare_biorhythms,
    cycle_day_info,
    cycle_options,
    dashboard_biorhythm_data,
    days_since_birth,
    education_content,
    format_percent,
    format_score,
    parse_future_days,
    phase_alignment,
    present_cycle_info,
    range_bounds,
    range_dates,
    range_label,
    range_options,
    raw_cycle_value,
    user_biorhythm_report,
)

User = get_user_model()
TARGET = date(2026, 12, 19)
BIRTH = date(1990, 5, 10)
OTHER_BIRTH = date(1992, 8, 20)


class CycleDefinitionTests(TestCase):
    def test_cycle_lengths_and_order(self):
        self.assertEqual(
            {d.key: d.days for d in CYCLE_DEFINITIONS},
            {
                "physical": 23,
                "emotional": 28,
                "intellectual": 33,
                "spiritual": 53,
                "awareness": 48,
                "aesthetic": 43,
                "intuitive": 38,
                "average": None,
            },
        )
        self.assertEqual(PRIMARY_KEYS, ("physical", "emotional", "intellectual"))
        self.assertEqual(
            SECONDARY_KEYS, ("spiritual", "awareness", "aesthetic", "intuitive")
        )
        self.assertEqual(AVERAGE_KEY, "average")
        self.assertEqual(ALL_KEYS, PRIMARY_KEYS + SECONDARY_KEYS + (AVERAGE_KEY,))
        self.assertEqual(len(CYCLE_BY_KEY), 8)

    def test_cycle_groups(self):
        self.assertTrue(all(CYCLE_BY_KEY[k].group == "primary" for k in PRIMARY_KEYS))
        self.assertTrue(
            all(CYCLE_BY_KEY[k].group == "secondary" for k in SECONDARY_KEYS)
        )
        self.assertEqual(CYCLE_BY_KEY[AVERAGE_KEY].group, "average")

    def test_cycle_options_localized(self):
        with translation.override("fa"):
            options = cycle_options()
            self.assertEqual([o["value"] for o in options], list(ALL_KEYS))
            self.assertIn("فیزیکی", options[0]["label"])
        with translation.override("en"):
            options = cycle_options()
            labels = {o["value"]: o["label"] for o in options}
            self.assertIn("Physical", labels["physical"])
            self.assertIn("Emotional", labels["emotional"])
            self.assertIn("Intellectual", labels["intellectual"])
            self.assertIn("Spiritual", labels["spiritual"])
            self.assertIn("Awareness", labels["awareness"])
            self.assertIn("Aesthetic", labels["aesthetic"])
            self.assertIn("Intuitive", labels["intuitive"])
            self.assertIn("Average", labels["average"])
            self.assertFalse(any("فیزیکی" in label for label in labels.values()))


class FormulaTests(TestCase):
    def test_days_since_birth(self):
        self.assertEqual(days_since_birth(BIRTH, BIRTH), 0)
        self.assertEqual(days_since_birth(BIRTH, BIRTH + timedelta(days=23)), 23)

    def test_raw_cycle_formula(self):
        for key in ALL_KEYS:
            definition = CYCLE_BY_KEY[key]
            if key == AVERAGE_KEY:
                expected = sum(
                    raw_cycle_value(primary, BIRTH, TARGET)
                    for primary in PRIMARY_KEYS
                ) / len(PRIMARY_KEYS)
                self.assertAlmostEqual(raw_cycle_value(key, BIRTH, TARGET), expected, places=9)
                continue
            days = days_since_birth(BIRTH, TARGET)
            expected = math.sin(math.tau * days / definition.days) * 100.0
            self.assertAlmostEqual(raw_cycle_value(key, BIRTH, TARGET), expected, places=9)

    def test_birth_day_is_zero_and_quarter_points(self):
        for key in PRIMARY_KEYS + SECONDARY_KEYS:
            days = CYCLE_BY_KEY[key].days
            self.assertAlmostEqual(raw_cycle_value(key, BIRTH, BIRTH), 0.0, places=9)
            # یک‌چهارم دوره (در صورت صحیح بودن روز) نزدیک قله است
            self.assertLessEqual(abs(raw_cycle_value(key, BIRTH, BIRTH + timedelta(days=days))), 1e-9)
        # چرخهٔ ۲۸ روزه در روز ۷ دقیقاً قله و در روز ۲۱ دقیقاً دره است
        self.assertAlmostEqual(
            raw_cycle_value("emotional", BIRTH, BIRTH + timedelta(days=7)), 100.0, places=9
        )
        self.assertAlmostEqual(
            raw_cycle_value("emotional", BIRTH, BIRTH + timedelta(days=21)), -100.0, places=9
        )
        self.assertAlmostEqual(
            raw_cycle_value("emotional", BIRTH, BIRTH + timedelta(days=14)), 0.0, places=12
        )

    def test_rounding_helpers(self):
        with translation.override("fa"):
            self.assertIn("+", format_percent(42.46))
            self.assertIn("٪", format_percent(42.46))
            self.assertIn("−", format_percent(-18.2))
            self.assertNotIn("-", format_percent(-18.2))
            self.assertEqual(format_percent(0.02), "۰٪")
            self.assertEqual(format_percent(None), "—")
            self.assertEqual(format_score(87.6, 0), "۸۸٪")
        with translation.override("en"):
            self.assertEqual(format_percent(42.46), "+42.5%")
            self.assertEqual(format_percent(-18.2), "−18.2%")
            self.assertEqual(format_percent(0), "0%")
            self.assertEqual(format_score(87.6, 0), "88%")


class CycleStateTests(TestCase):
    def test_critical_birth_day_and_direction(self):
        with translation.override("en"):
            birth = cycle_day_info("physical", BIRTH, BIRTH)
            self.assertTrue(birth["critical"])
            self.assertEqual(birth["state"], "critical")
            self.assertEqual(birth["direction"], "ascending")
            item = present_cycle_info(birth)
            self.assertEqual(item["state_label"], "Critical")
            self.assertEqual(item["direction_label"], "Crossing upward through zero")
            self.assertEqual(item["cycle_day"], 1)
            self.assertEqual(item["cycle_day_text"], "Day 1 of 23")

            # روز ۱۱ فیزیکی نزدیک عبور نزولی از صفر است
            crossing = cycle_day_info("physical", BIRTH, BIRTH + timedelta(days=11))
            self.assertTrue(crossing["critical"])
            self.assertEqual(crossing["direction"], "descending")
            self.assertEqual(
                present_cycle_info(crossing)["direction_label"],
                "Crossing downward through zero",
            )

            # روز ۱ مثبت و رو به افزایش است (بدون بحرانی)
            rising = cycle_day_info("physical", BIRTH, BIRTH + timedelta(days=1))
            self.assertFalse(rising["critical"])
            self.assertEqual(rising["state"], "positive")
            self.assertEqual(rising["direction"], "ascending")
            self.assertEqual(present_cycle_info(rising)["direction_label"], "Rising")

            # روز ۶ فیزیکی نزدیک قله و رو به کاهش است
            falling = cycle_day_info("physical", BIRTH, BIRTH + timedelta(days=6))
            self.assertFalse(falling["critical"])
            self.assertEqual(falling["state"], "positive")
            self.assertEqual(falling["direction"], "descending")
            self.assertEqual(present_cycle_info(falling)["direction_label"], "Falling")

    def test_negative_state_and_cycle_day(self):
        target = BIRTH + timedelta(days=13)
        info = cycle_day_info("physical", BIRTH, target)
        self.assertLess(info["value"], 0)
        self.assertEqual(info["state"], "negative")
        self.assertEqual(info["cycle_day"], ((target - BIRTH).days % 23) + 1)
        with translation.override("fa"):
            presented = present_cycle_info(info)
            self.assertEqual(presented["state_label"], "منفی")
            self.assertIn("٪", presented["value_text"])
            self.assertIn("روز", presented["days_text"])
            self.assertEqual(presented["days_text"], "۲۳ روز")

    def test_average_cycle_day_info(self):
        info = cycle_day_info(AVERAGE_KEY, BIRTH, TARGET)
        primaries = [
            raw_cycle_value(key, BIRTH, TARGET) for key in PRIMARY_KEYS
        ]
        self.assertAlmostEqual(info["raw"], sum(primaries) / 3, places=9)
        self.assertIsNone(info["cycle_day"])
        with translation.override("en"):
            presented = present_cycle_info(info)
            self.assertEqual(
                presented["days_text"], "Average of the three primary cycles"
            )

    def test_all_cycle_states_have_labels(self):
        states = set()
        for offset in range(120):
            day = TARGET + timedelta(days=offset)
            for key in ALL_KEYS:
                info = cycle_day_info(key, BIRTH, day)
                states.add(info["state"])
                with translation.override("en"):
                    presented = present_cycle_info(info)
                    self.assertIn(presented["state_label"], {"Positive", "Negative", "Critical"})
                    self.assertNotIn("فیزیکی", presented["state_label"])
        self.assertEqual(states, {"positive", "negative", "critical"})


class RangeTests(TestCase):
    def test_parse_future_days_only_allows_supported_values(self):
        self.assertEqual(ALLOWED_FUTURE_DAYS, (30, 60, 90))
        self.assertEqual(DEFAULT_FUTURE_DAYS, 30)
        for value in ("30", "60", "90", 30, 90, " 60 "):
            self.assertEqual(parse_future_days(value), int(str(value).strip()))
        for value in (None, "", "abc", "10", "45", "120", "-30", "30.5"):
            self.assertEqual(parse_future_days(value), DEFAULT_FUTURE_DAYS)

    def test_range_bounds_and_dates(self):
        start, end = range_bounds(30, TARGET)
        self.assertEqual(start, TARGET - timedelta(days=PAST_DAYS))
        self.assertEqual(end, TARGET + timedelta(days=30))
        days = range_dates(start, end)
        self.assertEqual(len(days), 61)
        self.assertEqual(days[0], start)
        self.assertEqual(days[-1], end)
        self.assertEqual(days[30], TARGET)
        for future in (60, 90):
            s, e = range_bounds(future, TARGET)
            self.assertEqual(s, TARGET - timedelta(days=30))
            self.assertEqual(e, TARGET + timedelta(days=future))
            self.assertEqual(len(range_dates(s, e)), future + 31)

    def test_range_options_and_labels(self):
        self.assertEqual([o["value"] for o in range_options()], ["30", "60", "90"])
        with translation.override("en"):
            labels = [o["label"] for o in range_options()]
            self.assertIn("One month back to one month ahead (default)", labels[0])
            self.assertIn("two months ahead", labels[1])
            self.assertIn("three months ahead", labels[2])
            self.assertEqual(range_label(60), "One month back to two months ahead")
            self.assertFalse(any("ماه" in label for label in labels))

    def test_chart_series_values_and_lengths(self):
        start, end = range_bounds(60, TARGET)
        days = range_dates(start, end)
        chart = chart_series_for_keys(BIRTH, ALL_KEYS, start, end)
        self.assertEqual(len(chart["labels"]), len(days))
        self.assertEqual(len(chart["full_dates"]), len(days))
        self.assertEqual(len(chart["datasets"]), len(ALL_KEYS))
        self.assertEqual([ds["key"] for ds in chart["datasets"]], list(ALL_KEYS))
        for ds in chart["datasets"]:
            self.assertEqual(len(ds["data"]), len(days))
            self.assertTrue(all(-100.0 <= value <= 100.0 for value in ds["data"]))
            definition = CYCLE_BY_KEY[ds["key"]]
            self.assertEqual(ds["color"], definition.color)
            self.assertEqual(ds["icon"], definition.icon)
            expected = round(raw_cycle_value(ds["key"], BIRTH, TARGET), 1)
            self.assertAlmostEqual(ds["data"][days.index(TARGET)], expected, places=1)
        # برچسب محور در فارسی شمسی است
        with translation.override("fa"):
            fa_chart = chart_series_for_keys(BIRTH, ["physical"], start, end)
            self.assertTrue(any("\u0600" <= ch <= "\u06ff" for ch in fa_chart["labels"][0]))
        with translation.override("en"):
            en_chart = chart_series_for_keys(BIRTH, ["physical"], start, end)
            self.assertFalse(any("\u0600" <= ch <= "\u06ff" for ch in en_chart["labels"][0]))


class UserReportTests(TestCase):
    def test_report_structure_and_cards(self):
        with translation.override("en"):
            report = user_biorhythm_report(BIRTH, target_date=TARGET, future_days=60)
        self.assertTrue(report["available"])
        self.assertEqual(report["target_date"], TARGET)
        self.assertEqual(report["range_start"], TARGET - timedelta(days=30))
        self.assertEqual(report["range_end"], TARGET + timedelta(days=60))
        self.assertEqual(report["range_days"], 91)
        self.assertEqual(report["future_days"], 60)
        self.assertEqual(len(report["cards"]), 8)
        self.assertEqual([c["key"] for c in report["primary_cards"]], list(PRIMARY_KEYS))
        self.assertEqual([c["key"] for c in report["secondary_cards"]], list(SECONDARY_KEYS))
        self.assertEqual(report["average_card"]["key"], AVERAGE_KEY)
        self.assertEqual(len(report["chart"]["datasets"]), 8)
        self.assertEqual(len(report["chart"]["labels"]), 91)

        for card in report["cards"]:
            self.assertTrue(card["description"])
            self.assertTrue(card["advice"])
            self.assertIn(card["today"]["state"], {"positive", "negative", "critical"})
            self.assertLessEqual(card["min"]["value"], card["max"]["value"])
            self.assertLessEqual(card["min"]["value"], card["today"]["value"])
            self.assertGreaterEqual(card["max"]["value"], card["today"]["value"])
            self.assertGreaterEqual(card["min"]["date"], report["range_start"])
            self.assertLessEqual(card["max"]["date"], report["range_end"])
            self.assertEqual(card["critical_count"], len(card["critical_days"]))
            for critical_day in card["critical_days"]:
                self.assertTrue(
                    report["range_start"] <= critical_day["date"] <= report["range_end"]
                )

        overall = report["overall"]
        self.assertEqual(
            overall["positive_count"] + overall["negative_count"] + overall["critical_count"], 3
        )
        self.assertIn(overall["average_state"], {"positive", "negative", "critical"})
        self.assertTrue(overall["summary"])
        self.assertTrue(overall["guidance"])
        self.assertTrue(overall["strongest_text"])
        self.assertTrue(overall["weakest_text"])

    def test_min_max_are_over_selected_range(self):
        short = user_biorhythm_report(BIRTH, target_date=TARGET, future_days=30)
        long = user_biorhythm_report(BIRTH, target_date=TARGET, future_days=90)
        for key in ALL_KEYS:
            short_card = next(c for c in short["cards"] if c["key"] == key)
            long_card = next(c for c in long["cards"] if c["key"] == key)
            self.assertLessEqual(long_card["min"]["value"], short_card["min"]["value"])
            self.assertGreaterEqual(long_card["max"]["value"], short_card["max"]["value"])
            self.assertLessEqual(
                long_card["min"]["value"], long_card["max"]["value"]
            )
            self.assertGreaterEqual(
                long_card["min"]["date"], long["range_start"]
            )
            self.assertLessEqual(
                long_card["max"]["date"], long["range_end"]
            )

    def test_min_max_series_matches_raw_values(self):
        report = user_biorhythm_report(BIRTH, target_date=TARGET, future_days=30)
        days = range_dates(report["range_start"], report["range_end"])
        for card in report["cards"]:
            raws = [raw_cycle_value(card["key"], BIRTH, day) for day in days]
            min_day = days[raws.index(min(raws))]
            max_day = days[raws.index(max(raws))]
            self.assertEqual(card["min"]["date"], min_day)
            self.assertEqual(card["max"]["date"], max_day)
            self.assertAlmostEqual(card["min"]["value"], round(min(raws), 1), places=1)
            self.assertAlmostEqual(card["max"]["value"], round(max(raws), 1), places=1)

    def test_next_critical_is_upcoming_or_none(self):
        report = user_biorhythm_report(BIRTH, target_date=TARGET, future_days=90)
        for card in report["cards"]:
            upcoming = [d for d in card["critical_days"] if d["date"] >= TARGET]
            if upcoming:
                self.assertIsNotNone(card["next_critical"])
                self.assertEqual(card["next_critical"]["date"], upcoming[0]["date"])
                self.assertGreaterEqual(card["next_critical"]["date"], TARGET)
            else:
                self.assertIsNone(card["next_critical"])

    def test_range_changes_range_days(self):
        for future, expected_days in ((30, 61), (60, 91), (90, 121)):
            report = user_biorhythm_report(BIRTH, target_date=TARGET, future_days=future)
            self.assertEqual(report["future_days"], future)
            self.assertEqual(report["range_days"], expected_days)
            self.assertEqual(len(report["chart"]["labels"]), expected_days)


class ComparisonTests(TestCase):
    def test_same_birth_date_is_identical(self):
        for key in ALL_KEYS:
            self.assertEqual(phase_alignment(BIRTH, BIRTH, key), 100.0)
        report = compare_biorhythms(BIRTH, BIRTH, target_date=TARGET, future_days=30)
        self.assertTrue(report["available"])
        self.assertEqual(len(report["cards"]), 8)
        for card in report["cards"]:
            self.assertEqual(card["diff"], 0.0)
            self.assertEqual(card["relation_key"], "very_close")
            self.assertEqual(card["similarity"], 100.0)
            self.assertEqual(card["alignment"], 100.0)
            self.assertFalse(card["opposite"])
            self.assertEqual(card["opposite_label"], "")
        self.assertEqual(report["overall_similarity"], 100.0)
        self.assertEqual(report["overall_alignment"], 100.0)
        self.assertEqual(report["biggest"]["key"], ALL_KEYS[0])

    def test_different_birth_dates(self):
        with translation.override("en"):
            report = compare_biorhythms(
                BIRTH,
                OTHER_BIRTH,
                target_date=TARGET,
                future_days=60,
                selected_cycle="emotional",
                other_name="Alex",
            )
            self.assertEqual(report["other_name"], "Alex")
            self.assertEqual(report["other_birth_display"], "Aug. 20, 1992")
            self.assertEqual(report["selected_cycle"], "emotional")
            self.assertEqual(report["selected"]["key"], "emotional")
            self.assertEqual(report["chart"]["cycle"], "emotional")
            self.assertEqual(report["chart"]["cycle_label"], "Emotional")
            self.assertEqual(len(report["chart"]["labels"]), 91)
            self.assertEqual(len(report["chart"]["user"]["data"]), 91)
            self.assertEqual(len(report["chart"]["other"]["data"]), 91)
            self.assertEqual(len(report["chart"]["difference"]["data"]), 91)
            for user_val, other_val, diff_val in zip(
                report["chart"]["user"]["data"],
                report["chart"]["other"]["data"],
                report["chart"]["difference"]["data"],
            ):
                self.assertAlmostEqual(diff_val, round(user_val - other_val, 1), places=1)
            self.assertEqual(len(report["chart"]["difference"]["colors"]), 91)
            for card in report["cards"]:
                self.assertAlmostEqual(
                    card["diff"], round(card["user"]["value"] - card["other"]["value"], 1), places=1
                )
                self.assertTrue(card["relation_label"])
                self.assertFalse(
                    any("\u0600" <= ch <= "\u06ff" for ch in card["relation_label"])
                )
                self.assertIn(
                    card["relation_key"],
                    {"very_close", "close", "noticeable", "large", "opposite"},
                )
                self.assertGreaterEqual(card["similarity"], 0.0)
                self.assertLessEqual(card["similarity"], 100.0)
                self.assertGreaterEqual(card["alignment"], 0.0)
                self.assertLessEqual(card["alignment"], 100.0)
                if (card["user"]["value"] * card["other"]["value"]) < 0:
                    self.assertTrue(card["opposite"])
                    self.assertEqual(card["opposite_label"], "Opposite phase")
                else:
                    self.assertFalse(card["opposite"])
                    self.assertEqual(card["opposite_label"], "")
            self.assertTrue(report["analysis"]["title"])
            self.assertTrue(report["analysis"]["summary"])
            self.assertTrue(report["analysis"]["range"])
            self.assertTrue(report["analysis"]["guidance"])
            non_average = [c for c in report["cards"] if c["key"] != AVERAGE_KEY]
            self.assertAlmostEqual(
                report["overall_similarity"],
                round(sum(c["similarity"] for c in non_average) / len(non_average), 1),
                places=1,
            )
            self.assertAlmostEqual(
                report["overall_alignment"],
                round(sum(c["alignment"] for c in non_average) / len(non_average), 1),
                places=1,
            )
            self.assertIn(report["biggest"]["key"], ALL_KEYS)

    def test_phase_alignment_symmetry_and_opposition(self):
        for key in PRIMARY_KEYS + SECONDARY_KEYS:
            self.assertAlmostEqual(
                phase_alignment(BIRTH, OTHER_BIRTH, key),
                phase_alignment(OTHER_BIRTH, BIRTH, key),
                places=6,
            )
        # نیم دورهٔ چرخهٔ ۲۸ روزه = ۱۴ روز → فاز مخالف
        self.assertAlmostEqual(
            phase_alignment(BIRTH, BIRTH + timedelta(days=14), "emotional"), 0.0, places=1
        )
        # میانگین هم‌فازی سه چرخهٔ اصلی
        average = phase_alignment(BIRTH, OTHER_BIRTH, AVERAGE_KEY)
        expected = sum(phase_alignment(BIRTH, OTHER_BIRTH, key) for key in PRIMARY_KEYS) / 3
        self.assertAlmostEqual(average, round(expected, 1), places=1)

    def test_other_name_fallback_and_invalid_cycle(self):
        with translation.override("en"):
            report = compare_biorhythms(
                BIRTH, OTHER_BIRTH, target_date=TARGET, other_name="   "
            )
            self.assertEqual(report["other_name"], "Other person")
            fallback = compare_biorhythms(
                BIRTH, OTHER_BIRTH, target_date=TARGET, selected_cycle="not-a-cycle"
            )
            self.assertEqual(fallback["selected_cycle"], "physical")
            self.assertEqual(fallback["chart"]["cycle"], "physical")
        with translation.override("fa"):
            fa_report = compare_biorhythms(
                BIRTH, OTHER_BIRTH, target_date=TARGET, other_name="   "
            )
            self.assertEqual(fa_report["other_name"], "شخص مقابل")

    def test_comparison_chart_rejects_bad_cycle(self):
        with translation.override("en"):
            report = compare_biorhythms(
                BIRTH, OTHER_BIRTH, target_date=TARGET, selected_cycle="average", other_name="Alex"
            )
            self.assertEqual(report["selected_cycle"], "average")
            self.assertEqual(report["chart"]["cycle_label"], "Average")


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class DashboardServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("biouser", password="a-strong-pass-123")
        cls.other = User.objects.create_user("bioother", password="a-strong-pass-123")
        Profile.objects.filter(user=cls.user).update(birth_date=BIRTH)

    def test_without_birth_date(self):
        data = dashboard_biorhythm_data(self.other, target_date=TARGET)
        self.assertFalse(data["available"])
        self.assertIn("تاریخ تولد", data["message"])
        with translation.override("en"):
            data_en = dashboard_biorhythm_data(self.other, target_date=TARGET)
        self.assertIn("date of birth", data_en["message"].lower())
        self.assertNotIn("تاریخ", data_en["message"])

    def test_payload_with_birth_date(self):
        user = User.objects.get(pk=self.user.pk)
        with translation.override("en"):
            data = dashboard_biorhythm_data(user, target_date=TARGET)
            self.assertEqual(data["birth_date_display"], "May 10, 1990")
        with translation.override("fa"):
            fa_data = dashboard_biorhythm_data(user, target_date=TARGET)
            self.assertIn("اردیبهشت", fa_data["birth_date_display"])
        self.assertTrue(data["available"])
        self.assertEqual(len(data["labels"]), 61)
        self.assertEqual(len(data["full_dates"]), 61)
        self.assertEqual(len(data["datasets"]), 3)
        self.assertEqual([d["key"] for d in data["datasets"]], list(PRIMARY_KEYS))
        self.assertEqual(len(data["today"]), 3)
        for item in data["today"]:
            self.assertIn(item["key"], PRIMARY_KEYS)
            self.assertIn(item["state"], {"positive", "negative", "critical"})
            self.assertTrue(item["value_text"])
            self.assertTrue(item["state_label"])
            self.assertTrue(item["direction_label"])
            self.assertTrue(item["label"])


class EducationContentTests(TestCase):
    def test_bilingual_education_sections(self):
        with translation.override("fa"):
            fa = education_content()
        with translation.override("en"):
            en = education_content()
        self.assertEqual(len(fa), len(en))
        self.assertGreaterEqual(len(fa), 5)
        for section in fa + en:
            self.assertTrue(section["title"])
            self.assertTrue(section["paragraphs"])
            self.assertTrue(all(section["paragraphs"]))
        self.assertNotEqual(
            [s["title"] for s in fa], [s["title"] for s in en]
        )
        for section in en:
            title = section["title"]
            self.assertFalse(any("\u0600" <= ch <= "\u06ff" for ch in title))
            for paragraph in section["paragraphs"]:
                self.assertFalse(any("\u0600" <= ch <= "\u06ff" for ch in paragraph))
