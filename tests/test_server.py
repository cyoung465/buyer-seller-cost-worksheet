from __future__ import annotations

import json
import threading
import unittest
from typing import cast
from urllib.error import HTTPError
from urllib.request import OpenerDirector, ProxyHandler, Request, build_opener

from buyer_seller_cost_worksheet.server import LocalThreadingHTTPServer, create_server


class LocalServerTests(unittest.TestCase):
    server: LocalThreadingHTTPServer
    thread: threading.Thread
    base_url: str
    opener: OpenerDirector

    def __init__(self, methodName: str = "runTest") -> None:
        super().__init__(methodName)
        self.server = create_server(0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        host, port = cast(tuple[str, int], self.server.server_address)
        self.base_url = f"http://{host}:{port}"
        self.opener = build_opener(ProxyHandler({}))

    def setUp(self) -> None:
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def test_serves_app_and_calculates_without_saving(self) -> None:
        with self.opener.open(self.base_url + "/") as response:
            page = response.read().decode("utf-8")
            self.assertEqual(response.status, 200)
            self.assertIn("Buyer &amp; Seller Cost Estimate", page)
            self.assertIn("Content-Security-Policy", response.headers)

        payload = {
            "scenario": "cash",
            "closing_date": "2025-10-15",
            "purchase_price": "250000",
            "annual_taxes": "2400",
        }
        request = Request(
            self.base_url + "/api/estimate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.opener.open(request) as response:
            result = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(result["scenario"], "cash")
            self.assertEqual(result["primary"]["label"], "Estimated cash needed to close")

    def test_invalid_request_returns_a_user_facing_message(self) -> None:
        request = Request(
            self.base_url + "/api/estimate",
            data=b'{"scenario":"buyer","closing_date":""}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as error:
            self.opener.open(request)
        self.assertEqual(error.exception.code, 400)
        self.assertIn("estimated closing date", error.exception.read().decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
