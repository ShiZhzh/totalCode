import unittest

try:
    from server import app

    _HAS_APP = True
    _APP_IMPORT_ERROR = ""
except ModuleNotFoundError as exc:
    app = None
    _HAS_APP = False
    _APP_IMPORT_ERROR = str(exc)


@unittest.skipUnless(_HAS_APP, f"skip old route contract tests: {_APP_IMPORT_ERROR}")
class OldRoutesContractTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_intake_get_today_intake_missing_params(self):
        resp = self.client.get("/api/getTodayIntake")
        self.assertEqual(resp.status_code, 400)
        body = resp.get_json()
        self.assertIn("error", body)
        self.assertEqual(body["error"], "缺少参数")

    def test_weight_get_latest_missing_user_id(self):
        resp = self.client.get("/api/weight/getLatest")
        self.assertEqual(resp.status_code, 400)
        body = resp.get_json()
        self.assertEqual(body.get("success"), False)
        self.assertEqual(body.get("error"), "缺少用户ID")

    def test_goal_set_missing_required_params(self):
        resp = self.client.post("/api/goal/set", data={})
        self.assertEqual(resp.status_code, 400)
        body = resp.get_json()
        self.assertEqual(body.get("success"), False)
        self.assertEqual(body.get("error"), "缺少必填参数")

    def test_schedule_get_by_date_missing_required_params(self):
        resp = self.client.get("/api/schedule/getByDate")
        self.assertEqual(resp.status_code, 400)
        body = resp.get_json()
        self.assertEqual(body.get("success"), False)
        self.assertEqual(body.get("error"), "缺少参数")

    def test_ai_chat_missing_message(self):
        resp = self.client.post("/api/ai/chatWithNutritionist", data={})
        self.assertEqual(resp.status_code, 400)
        body = resp.get_json()
        self.assertEqual(body.get("success"), False)
        self.assertEqual(body.get("error"), "请输入问题")


if __name__ == "__main__":
    unittest.main()
