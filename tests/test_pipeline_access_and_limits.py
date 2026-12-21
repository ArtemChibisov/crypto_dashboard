import os
from unittest.mock import patch

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
import pandas as pd
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, SimpleTestCase, TestCase

django.setup()

from dashboard.forms import BinancePipelineForm, CsvUploadForm  # noqa: E402
from mlcore.evaluation.walk_forward import WalkForwardEvaluationService  # noqa: E402
from mlcore.preprocessing.data_cleaner import DataCleaner  # noqa: E402
from mlcore.services.csv_pipeline_upload_use_case import CsvPipelineUploadUseCase  # noqa: E402
from mlcore.training.baseline_trainer import BaselineTrainer  # noqa: E402


class AnonymousPipelineAccessTests(TestCase):
    def setUp(self):
        self.client = Client(HTTP_HOST="localhost")

    def test_anonymous_requests_to_pipeline_pages_redirect_to_admin_login(self):
        for url in ("/upload/", "/binance/"):
            for method in (self.client.get, self.client.post):
                with self.subTest(url=url, method=method.__name__):
                    with (
                        patch("dashboard.views._build_csv_pipeline_upload_use_case") as csv_case,
                        patch("dashboard.views._build_binance_pipeline_use_case") as binance_case,
                    ):
                        response = method(url)

                    self.assertEqual(response.status_code, 302)
                    self.assertTrue(response.url.startswith("/admin/login/"))
                    csv_case.assert_not_called()
                    binance_case.assert_not_called()

    def test_dashboard_stays_public(self):
        self.assertEqual(self.client.get("/").status_code, 200)


class PipelineFormLimitTests(SimpleTestCase):
    def test_csv_form_rejects_file_over_size_limit(self):
        with patch("dashboard.forms.MAX_CSV_UPLOAD_BYTES", 10):
            form = CsvUploadForm(
                data=self._csv_data(),
                files={"csv_file": SimpleUploadedFile("raw.csv", b"x" * 11)},
            )

            self.assertFalse(form.is_valid())
            self.assertIn("csv_file", form.errors)

    def test_target_horizon_above_limit_is_rejected(self):
        form = BinancePipelineForm(data=self._binance_data(target_horizon="101"))

        self.assertFalse(form.is_valid())
        self.assertIn("target_horizon", form.errors)

    def test_binance_form_rejects_unknown_interval(self):
        form = BinancePipelineForm(data=self._binance_data(interval="7m"))

        self.assertFalse(form.is_valid())
        self.assertIn("interval", form.errors)

    def test_binance_form_rejects_equal_start_and_end_date(self):
        form = BinancePipelineForm(
            data=self._binance_data(start_date="2024-01-01", end_date="2024-01-01")
        )

        self.assertFalse(form.is_valid())
        self.assertIn("end_date", form.errors)

    def test_binance_form_rejects_range_over_candle_limit(self):
        form = BinancePipelineForm(
            data=self._binance_data(interval="1m", start_date="2024-01-01", end_date="2024-12-31")
        )

        self.assertFalse(form.is_valid())
        self.assertIn("end_date", form.errors)

    def test_binance_form_accepts_one_year_of_hourly_candles(self):
        form = BinancePipelineForm(
            data=self._binance_data(interval="1h", start_date="2024-01-01", end_date="2024-12-31")
        )

        self.assertTrue(form.is_valid(), form.errors)

    @staticmethod
    def _csv_data():
        return {
            "symbol": "BTCUSDT",
            "interval": "1h",
            "target_horizon": "3",
            "train_baseline": "on",
        }

    @staticmethod
    def _binance_data(**overrides):
        data = {
            "symbol": "BTCUSDT",
            "interval": "1h",
            "start_date": "2024-01-01",
            "end_date": "2024-01-02",
            "target_horizon": "3",
            "train_baseline": "on",
            "replay_steps": "5",
        }
        data.update(overrides)
        return data


class FeatureSelectionTests(SimpleTestCase):
    def test_csv_upload_keeps_only_ohlcv_columns(self):
        raw_df = pd.DataFrame(
            {
                "timestamp": ["2024-01-01 00:00:00"],
                "open": [1.0],
                "high": [1.5],
                "low": [0.5],
                "close": [1.2],
                "volume": [10.0],
                "symbol": ["BTCUSDT"],
                "future_close": [2.2],
            }
        )

        filtered = CsvPipelineUploadUseCase._ohlcv_columns_only(raw_df)

        self.assertEqual(list(filtered.columns), list(DataCleaner.REQUIRED_COLUMNS))

    def test_csv_upload_leaves_missing_columns_for_the_cleaner_to_report(self):
        raw_df = pd.DataFrame({"timestamp": ["2024-01-01"], "close": [1.0], "extra": [2]})

        filtered = CsvPipelineUploadUseCase._ohlcv_columns_only(raw_df)

        self.assertEqual(list(filtered.columns), ["timestamp", "close"])

    def test_walk_forward_excludes_custom_target_column_from_trainer_features(self):
        row_count = 30
        df = pd.DataFrame(
            {
                "timestamp": pd.date_range("2024-01-01", periods=row_count, freq="h"),
                "symbol": ["BTCUSDT"] * row_count,
                "feature_1": range(row_count),
                "label": [index % 2 for index in range(row_count)],
            }
        )
        trainer = BaselineTrainer()

        with patch.object(trainer, "train", wraps=trainer.train) as train:
            WalkForwardEvaluationService().evaluate(
                trainer,
                df,
                train_window=10,
                test_window=5,
                target_col="label",
            )

        for call in train.call_args_list:
            self.assertEqual(list(call.args[0].columns), ["feature_1"])
