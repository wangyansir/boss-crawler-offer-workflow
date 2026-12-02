import contextlib
import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
from boss_crawler import data_loader


class BossDataLoaderTests(unittest.TestCase):
    def test_expected_api_shapes_are_required(self):
        self.assertTrue(data_loader._valid_json_asset(
            'post_data.json', {'zpData': {'position': [{'name': '职位'}]}}))
        self.assertTrue(data_loader._valid_json_asset(
            'weizhi.json', {'zpData': {'siteGroup': [{'cityList': []}], 'hotCitySites': []}}))
        self.assertFalse(data_loader._valid_json_asset(
            'weizhi.json', {'zpData': {'siteGroup': [], 'hotCitySites': []}}))
        self.assertFalse(data_loader._valid_json_asset(
            'post_data.json', {'message': 'temporarily unavailable'}))

    def test_bad_api_payload_does_not_overwrite_valid_local_cache(self):
        valid = {
            'post_data.json': {'zpData': {'position': [{'name': '职位'}]}},
            'weizhi.json': {'zpData': {'siteGroup': [{'cityList': []}], 'hotCitySites': []}},
        }

        class FakePage:
            def __init__(self, chromium_options=None):
                self.html = '{"message":"temporarily unavailable"}'

            def get(self, url):
                return None

            def quit(self):
                return None

        with tempfile.TemporaryDirectory() as temp_dir:
            for name, payload in valid.items():
                (pathlib.Path(temp_dir) / name).write_text(
                    json.dumps(payload), encoding='utf-8')
            with patch.object(data_loader, 'ASSETS_DIR', temp_dir), \
                    patch.object(data_loader, 'WebPage', FakePage), \
                    patch.object(data_loader.time, 'sleep'), \
                    contextlib.redirect_stdout(io.StringIO()):
                data_loader.update_json_data()
            for name, payload in valid.items():
                actual = json.loads((pathlib.Path(temp_dir) / name).read_text(encoding='utf-8'))
                self.assertEqual(actual, payload)


if __name__ == '__main__':
    unittest.main()
