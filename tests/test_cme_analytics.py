# -*- coding: utf-8 -*-
import unittest
import sys
from pathlib import Path

# Add backend directory to sys.path
backend_path = Path(__file__).resolve().parent.parent / "backend"
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from cme_analytics import analyze_quikstrike_options, format_analytics_footnote, format_cme_guide_message
from cme_fetcher import format_channel_report_message, format_quikstrike_telegram_message


class TestCMEAnalytics(unittest.TestCase):

    def test_empty_options(self):
        analysis = analyze_quikstrike_options([], [], current_price=2750.0, symbol="GC")
        self.assertEqual(analysis["sentiment"], "neutral")
        self.assertEqual(analysis["pcr_oi"], 1.0)
        footnote = format_analytics_footnote(analysis, "Золото (GC)")
        self.assertIn("Золото (GC)", footnote)
        self.assertIn("Режим", footnote)

    def test_bearish_scenario_with_itm_puts(self):
        sample_puts = [
            {"strike": 4000, "curr_oi": 3500, "chg": 1200, "vol": 2000, "type": "PUT"},
            {"strike": 4100, "curr_oi": 2800, "chg": 950, "vol": 1500, "type": "PUT"},
        ]
        sample_calls = [
            {"strike": 4500, "curr_oi": 2000, "chg": 200, "vol": 500, "type": "CALL"},
        ]
        analysis = analyze_quikstrike_options(sample_calls, sample_puts, current_price=2750.0, symbol="GC")

        self.assertEqual(analysis["sentiment"], "bearish")
        self.assertIn("🔴", analysis["sentiment_icon"])
        self.assertTrue(len(analysis["itm_put_strikes"]) >= 2)
        self.assertIn(4000, analysis["itm_put_strikes"])
        self.assertIn(4100, analysis["itm_put_strikes"])

        footnote = format_analytics_footnote(analysis, "Золото (GC)")
        self.assertIn("преобладают опционы **ПУТ**", footnote)
        self.assertIn("4000", footnote)
        self.assertIn("4100", footnote)
        self.assertIn("Когда покупать (LONG)", footnote)
        self.assertIn("Когда продавать (SHORT)", footnote)
        self.assertIn("Ближний PUT", footnote)
        self.assertIn("Ближний CALL", footnote)

    def test_bullish_scenario(self):
        sample_puts = [
            {"strike": 2500, "curr_oi": 1000, "chg": 100, "vol": 500, "type": "PUT"},
        ]
        sample_calls = [
            {"strike": 2600, "curr_oi": 6000, "chg": 2500, "vol": 3000, "type": "CALL"},
            {"strike": 2700, "curr_oi": 5000, "chg": 1800, "vol": 2500, "type": "CALL"},
        ]
        analysis = analyze_quikstrike_options(sample_calls, sample_puts, current_price=2750.0, symbol="GC")

        self.assertEqual(analysis["sentiment"], "bullish")
        self.assertIn("🟢", analysis["sentiment_icon"])
        footnote = format_analytics_footnote(analysis, "Золото (GC)")
        self.assertIn("преобладают опционы **КОЛЛ**", footnote)
        self.assertIn("Когда покупать (LONG)", footnote)
        self.assertIn("Когда продавать (SHORT)", footnote)

    def test_channel_report_contains_footnote(self):
        report = format_channel_report_message()
        self.assertIn("ЕЖЕДНЕВНАЯ СНОСКА / АНАЛИТИКА", report)
        self.assertIn("Режим", report)
        self.assertIn("Когда покупать (LONG)", report)
        self.assertIn("Когда продавать (SHORT)", report)
        self.assertIn("Ближний PUT", report)
        self.assertIn("Ближний CALL", report)
        self.assertIn("Детальный анализ у нас в канале, ссылка в шапке профиля", report)

    def test_bot_quikstrike_message_contains_footnote(self):
        msg = format_quikstrike_telegram_message(symbol="GC")
        self.assertIn("ЕЖЕДНЕВНАЯ СНОСКА / АНАЛИТИКА", msg)
        self.assertIn("Золото", msg)
        self.assertIn("Ближний PUT", msg)
        self.assertIn("Ближний CALL", msg)
        self.assertIn("Детальный анализ у нас в канале, ссылка в шапке профиля", msg)

    def test_near_term_filtering_excludes_far_2027_contracts(self):
        from datetime import datetime
        from cme_analytics import TZ_MSK

        now_nov = datetime(2026, 11, 26, 12, 0, tzinfo=TZ_MSK)
        calls = [
            {"strike": 3500, "exp": "OG1Z6", "curr_oi": 703, "chg": 701, "vol": 2000, "type": "CALL"},
            {"strike": 3600, "exp": "OG1Z6", "curr_oi": 557, "chg": 532, "vol": 1900, "type": "CALL"},
            {"strike": 5005, "exp": "OGN7", "curr_oi": 9000, "chg": 750, "vol": 780, "type": "CALL"},
        ]
        puts = [
            {"strike": 3365, "exp": "G5MX6", "curr_oi": 1000, "chg": 1000, "vol": 1024, "type": "PUT"},
            {"strike": 3400, "exp": "OG2Z6", "curr_oi": 545, "chg": 489, "vol": 617, "type": "PUT"},
            {"strike": 2800, "exp": "OGN7", "curr_oi": 8500, "chg": 675, "vol": 756, "type": "PUT"},
        ]
        res = analyze_quikstrike_options(calls, puts, current_price=3568.0, symbol="GC", now_msk=now_nov)
        self.assertTrue(res["is_near_term"])
        self.assertEqual(res["resistance_strike"], 3500)
        self.assertEqual(res["resistance_exp"], "OG1Z6")
        self.assertEqual(res["support_strike"], 3365)
        self.assertEqual(res["support_exp"], "G5MX6")

    def test_cme_guide_message_without_sentiment(self):
        guide = format_cme_guide_message()
        self.assertIn("CME Group", guide)
        self.assertIn("STRIKE", guide)
        self.assertIn("EXP", guide)
        self.assertIn("VOL", guide)
        self.assertIn("ITM", guide)
        self.assertIn("OTM", guide)
        self.assertIn("Открытый интерес", guide)
        self.assertIn("Поддержка", guide)
        self.assertIn("Сопротивление", guide)
        self.assertIn("Смарт-мани", guide)
        self.assertNotIn("Сентимент", guide)
        self.assertNotIn("PCR", guide)


if __name__ == "__main__":
    unittest.main()
