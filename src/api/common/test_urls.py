from django.test import SimpleTestCase


class AdminPathTest(SimpleTestCase):
    def test_admin_paths_are_not_served(self):
        for path in ("/admin/", "/admin/login/"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)
