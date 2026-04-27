import tempfile
import unittest

from src.core.memory_store import UserMemoryStore


class UserMemoryStoreTests(unittest.TestCase):
    def test_store_persists_profile_messages_and_portfolio(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = UserMemoryStore(f"{tmpdir}/assistant.db")

            profile = store.update_user_profile("alice", risk_level="aggressive", experience="intermediate")
            store.save_message("alice", "user", "How diversified am I now?")
            store.save_message("alice", "assistant", "Your portfolio is somewhat concentrated.")
            store.replace_portfolio(
                "alice",
                [
                    {"symbol": "AAPL", "shares": 10, "cost_basis": 170, "current_price": 190},
                    {"symbol": "VOO", "shares": 5, "cost_basis": 430, "current_price": 480},
                ],
            )

            self.assertEqual(profile["username"], "alice")
            self.assertEqual(store.load_user_profile("alice")["risk_level"], "aggressive")
            self.assertEqual(len(store.load_messages("alice")), 2)
            self.assertEqual(len(store.load_portfolio("alice")), 2)
            self.assertIn("Saved portfolio:", store.build_user_context("alice"))


if __name__ == "__main__":
    unittest.main()
