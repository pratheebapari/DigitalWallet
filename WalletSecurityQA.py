import unittest
from DigitalWallet import DigitalWallet, FraudAlert


class WalletSecurityQA(unittest.TestCase):
    def setUp(self):
        self.wallet = DigitalWallet()
        self.acc1 = self.wallet.create_account("TestUser1", "1111", daily_limit=20000)
        self.acc2 = self.wallet.create_account("TestUser2", "2222", daily_limit=20000)
        self.wallet.deposit(self.acc1, 50000)

    def test_normal_transaction(self):
        tx = self.wallet.withdraw(self.acc1, "1111", 1000)
        self.assertEqual(tx["status"], "SUCCESS")
        self.assertEqual(self.wallet.get_balance(self.acc1), 49000)

    def test_insufficient_balance(self):
        with self.assertRaises(ValueError):
            self.wallet.withdraw(self.acc1, "1111", 1000000)

    def test_daily_limit(self):
        self.wallet.withdraw(self.acc1, "1111", 10000)
        with self.assertRaises(ValueError):
            self.wallet.withdraw(self.acc1, "1111", 15000)

    def test_multiple_failed_pins(self):
        account = self.wallet.get_account(self.acc1)
        for _ in range(3):
            with self.assertRaises(PermissionError):
                self.wallet.withdraw(self.acc1, "0000", 100)
        self.assertTrue(account.locked)

    def test_suspicious_transaction(self):
        with self.assertRaises(FraudAlert):
            self.wallet.withdraw(self.acc1, "1111", 25000)

    def test_duplicate_transaction(self):
        first = self.wallet.withdraw(self.acc1, "1111", 500)
        second = self.wallet.withdraw(self.acc1, "1111", 500)
        self.assertEqual(first["status"], "SUCCESS")
        self.assertEqual(second["status"], "SUCCESS")

    def test_negative_amount(self):
        with self.assertRaises(ValueError):
            self.wallet.withdraw(self.acc1, "1111", -500)

    def test_concurrent_transactions(self):
        for _ in range(6):
            try:
                self.wallet.withdraw(self.acc1, "1111", 500)
            except (ValueError, FraudAlert):
                pass
        account = self.wallet.get_account(self.acc1)
        self.assertGreaterEqual(account.recent_transaction_count(), 5)


if __name__ == "__main__":
    unittest.main()
