import http.client
import json
import os
import urllib.error
from unittest import mock

from django.test import SimpleTestCase

from common import search
from common.exceptions import ApiError


class SearchTest(SimpleTestCase):
    def setUp(self):
        patcher = mock.patch.dict(os.environ, {"ELASTICSEARCH_URL": "http://search.test:9200/"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_posts_body_to_the_given_index(self):
        with mock.patch("urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = b'{"hits": {}}'
            result = search.search("students", {"query": "한글"})
        request = urlopen.call_args.args[0]
        self.assertEqual(result, {"hits": {}})
        self.assertEqual(request.full_url, "http://search.test:9200/students/_search")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(json.loads(request.data), {"query": "한글"})
        self.assertEqual(urlopen.call_args.kwargs["timeout"], search.TIMEOUT_SECONDS)

    def test_failures_become_search_unavailable(self):
        failures = [
            urllib.error.URLError("down"),
            urllib.error.HTTPError("http://search.test", 404, "no index", {}, None),
            TimeoutError(),
            ConnectionResetError(),
            http.client.IncompleteRead(b""),
        ]
        for failure in failures:
            with self.subTest(failure=failure), mock.patch("urllib.request.urlopen", side_effect=failure):
                self.assert_unavailable()

    def test_broken_json_becomes_search_unavailable(self):
        with mock.patch("urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = b"<html>"
            self.assert_unavailable()

    def assert_unavailable(self):
        with self.assertRaises(ApiError) as caught:
            search.search("students", {})
        self.assertEqual(caught.exception.error_code, "SEARCH_UNAVAILABLE")
        self.assertEqual(caught.exception.status_code, 503)
