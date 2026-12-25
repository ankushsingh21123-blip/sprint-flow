import json
from django.test import TestCase, Client

class ApiTests(TestCase):

    def test_card_points_are_not_truncated(self):
        path = f"/api/boards/{self._board()}/cards"
        for value in [True, 1.9, False]:
            r = self.client.post(path, {"title": "Example", "points": value}, content_type="application/json")
            self.assertEqual(r.status_code, 400)

    def test_board_and_card_expect_objects(self):
        for path in ["/api/boards", f"/api/boards/{self._board()}/cards"]:
            self.assertEqual(self.client.post(path, [], content_type="application/json").status_code, 400)

    def setUp(self):
        self.c = Client()

    def _board(self, sample=False):
        r = self.c.post("/api/boards", data=json.dumps({"name": "S1", "sample": sample}), content_type="application/json")
        self.assertEqual(r.status_code, 201)
        return r.json()["id"]

    def _card(self, bid, title="Task", points=2):
        r = self.c.post(f"/api/boards/{bid}/cards", data=json.dumps({"title": title, "points": points}), content_type="application/json")
        self.assertEqual(r.status_code, 201)
        return r.json()["id"]

    def test_health(self):
        self.assertEqual(self.c.get("/api/health").json()["status"], "ok")

    def test_create_and_list_boards(self):
        bid = self._board()
        self.assertTrue(any(b["id"] == bid for b in self.c.get("/api/boards").json()["boards"]))

    def test_sample_board_has_cards(self):
        bid = self._board(sample=True)
        d = self.c.get(f"/api/boards/{bid}").json()
        self.assertEqual(sum(len(v) for v in d["columns"].values()), 5)
        self.assertEqual(len(d["columns"]["doing"]), 2)

    def test_add_card_defaults_backlog(self):
        bid = self._board()
        cid = self._card(bid)
        d = self.c.get(f"/api/boards/{bid}").json()
        self.assertEqual(d["columns"]["backlog"][0]["id"], cid)

    def test_add_card_requires_title(self):
        bid = self._board()
        r = self.c.post(f"/api/boards/{bid}/cards", data=json.dumps({"title": "  "}), content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_add_card_points_bounds(self):
        bid = self._board()
        r = self.c.post(f"/api/boards/{bid}/cards", data=json.dumps({"title": "x", "points": 99}), content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_move_card_records_history(self):
        bid = self._board()
        cid = self._card(bid)
        r = self.c.post(f"/api/cards/{cid}/move", data=json.dumps({"to": "doing"}), content_type="application/json")
        body = r.json()
        self.assertEqual(body["column"], "doing")
        self.assertEqual(body["moves"][0]["from"], "backlog")

    def test_move_rejects_bad_column(self):
        bid = self._board()
        cid = self._card(bid)
        r = self.c.post(f"/api/cards/{cid}/move", data=json.dumps({"to": "limbo"}), content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_wip_limit_enforced(self):
        bid = self._board(sample=True)  # starts with 2 doing
        cid = self._card(bid)
        cid2 = self._card(bid, "Second")
        r1 = self.c.post(f"/api/cards/{cid}/move", data=json.dumps({"to": "doing"}), content_type="application/json")
        self.assertEqual(r1.status_code, 200)  # third doing OK
        r2 = self.c.post(f"/api/cards/{cid2}/move", data=json.dumps({"to": "doing"}), content_type="application/json")
        self.assertEqual(r2.status_code, 409)  # fourth blocked

    def test_metrics(self):
        bid = self._board(sample=True)
        r = self.c.get(f"/api/boards/{bid}/metrics").json()
        self.assertEqual(r["cards_total"], 5)
        self.assertEqual(r["cards_done"], 1)
        self.assertEqual(r["throughput_points"], 5)

    def test_move_done_then_metrics_cycle(self):
        bid = self._board()
        cid = self._card(bid)
        self.c.post(f"/api/cards/{cid}/move", data=json.dumps({"to": "doing"}), content_type="application/json")
        self.c.post(f"/api/cards/{cid}/move", data=json.dumps({"to": "done"}), content_type="application/json")
        r = self.c.get(f"/api/boards/{bid}/metrics").json()
        self.assertIsNotNone(r["avg_cycle_hours"])

    def test_404s(self):
        self.assertEqual(self.c.get("/api/boards/999").status_code, 404)
        self.assertEqual(self.c.post("/api/cards/999/move", data="{}", content_type="application/json").status_code, 404)

    def test_dashboard_renders(self):
        self.assertEqual(self.c.get("/").status_code, 200)
