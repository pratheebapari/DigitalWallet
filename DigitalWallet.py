import datetime

class FraudAlert(Exception):
    pass

class Account:
    def __init__(self, account_id, owner_name, pin, daily_limit=50000):
        self.account_id = account_id
        self.owner_name = owner_name
        self.pin = pin
        self.balance = 0.0
        self.daily_limit = daily_limit
        self.transactions = []
        self.failed_pin_attempts = 0
        self.locked = False
        self.daily_spent = 0.0
        self.last_reset_date = datetime.date.today()

    def reset_daily_if_needed(self):
        today = datetime.date.today()
        if today != self.last_reset_date:
            self.daily_spent = 0.0
            self.last_reset_date = today

    def verify_pin(self, pin):
        if self.locked:
            return False
        if pin == self.pin:
            self.failed_pin_attempts = 0
            return True
        self.failed_pin_attempts += 1
        if self.failed_pin_attempts >= 3:
            self.locked = True
        return False

    def record_transaction(self, tx_type, amount, status, note=""):
        tx = {
            "type": tx_type,
            "amount": amount,
            "status": status,
            "note": note,
            "timestamp": datetime.datetime.now()
        }
        self.transactions.append(tx)
        return tx

    def recent_transaction_count(self, minutes=10):
        cutoff = datetime.datetime.now() - datetime.timedelta(minutes=minutes)
        return len([t for t in self.transactions if t["timestamp"] >= cutoff and t["status"] == "SUCCESS"])


class DigitalWallet:
    LARGE_TRANSACTION_THRESHOLD = 20000
    UNUSUAL_MULTIPLIER = 5

    def __init__(self):
        self.accounts = {}
        self.next_id = 1000

    def create_account(self, owner_name, pin, daily_limit=50000):
        if not owner_name or not pin or len(pin) != 4 or not pin.isdigit():
            raise ValueError("Invalid account details")
        account_id = self.next_id
        self.next_id += 1
        self.accounts[account_id] = Account(account_id, owner_name, pin, daily_limit)
        return account_id

    def get_account(self, account_id):
        if account_id not in self.accounts:
            raise ValueError("Account not found")
        return self.accounts[account_id]

    def deposit(self, account_id, amount):
        account = self.get_account(account_id)
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        account.balance += amount
        return account.record_transaction("DEPOSIT", amount, "SUCCESS")

    def average_transaction(self, account):
        withdrawals = [t["amount"] for t in account.transactions if t["type"] in ("WITHDRAWAL", "TRANSFER_OUT") and t["status"] == "SUCCESS"]
        if not withdrawals:
            return 0
        return sum(withdrawals) / len(withdrawals)

    def check_fraud(self, account, amount):
        flags = []
        if account.recent_transaction_count() > 5:
            flags.append("MORE_THAN_5_TRANSACTIONS_IN_10_MIN")
        if amount > self.LARGE_TRANSACTION_THRESHOLD:
            flags.append("LARGE_TRANSACTION")
        if account.failed_pin_attempts >= 2:
            flags.append("MULTIPLE_FAILED_PIN_ATTEMPTS")
        avg = self.average_transaction(account)
        if avg > 0 and amount > avg * self.UNUSUAL_MULTIPLIER:
            flags.append("UNUSUAL_TRANSACTION_AMOUNT")
        return flags

    def withdraw(self, account_id, pin, amount):
        account = self.get_account(account_id)
        account.reset_daily_if_needed()
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        if not account.verify_pin(pin):
            account.record_transaction("WITHDRAWAL", amount, "FAILED", "Invalid PIN")
            raise PermissionError("Invalid PIN")
        if amount > account.balance:
            account.record_transaction("WITHDRAWAL", amount, "FAILED", "Insufficient balance")
            raise ValueError("Insufficient balance")
        if account.daily_spent + amount > account.daily_limit:
            account.record_transaction("WITHDRAWAL", amount, "FAILED", "Daily limit exceeded")
            raise ValueError("Daily transaction limit exceeded")
        flags = self.check_fraud(account, amount)
        if flags:
            account.record_transaction("WITHDRAWAL", amount, "FLAGGED", ",".join(flags))
            raise FraudAlert("Transaction flagged: " + ",".join(flags))
        account.balance -= amount
        account.daily_spent += amount
        return account.record_transaction("WITHDRAWAL", amount, "SUCCESS")

    def transfer(self, from_id, pin, to_id, amount):
        from_account = self.get_account(from_id)
        to_account = self.get_account(to_id)
        from_account.reset_daily_if_needed()
        if amount <= 0:
            raise ValueError("Transfer amount must be positive")
        if not from_account.verify_pin(pin):
            from_account.record_transaction("TRANSFER_OUT", amount, "FAILED", "Invalid PIN")
            raise PermissionError("Invalid PIN")
        if amount > from_account.balance:
            from_account.record_transaction("TRANSFER_OUT", amount, "FAILED", "Insufficient balance")
            raise ValueError("Insufficient balance")
        if from_account.daily_spent + amount > from_account.daily_limit:
            from_account.record_transaction("TRANSFER_OUT", amount, "FAILED", "Daily limit exceeded")
            raise ValueError("Daily transaction limit exceeded")
        flags = self.check_fraud(from_account, amount)
        if flags:
            from_account.record_transaction("TRANSFER_OUT", amount, "FLAGGED", ",".join(flags))
            raise FraudAlert("Transaction flagged: " + ",".join(flags))
        from_account.balance -= amount
        from_account.daily_spent += amount
        to_account.balance += amount
        from_account.record_transaction("TRANSFER_OUT", amount, "SUCCESS")
        return to_account.record_transaction("TRANSFER_IN", amount, "SUCCESS")

    def get_balance(self, account_id):
        return self.get_account(account_id).balance

    def get_transaction_history(self, account_id):
        return self.get_account(account_id).transactions


def main():
    wallet = DigitalWallet()
    acc1 = wallet.create_account("Pratheeba", "1234", daily_limit=50000)
    acc2 = wallet.create_account("Arun", "5678", daily_limit=50000)
    wallet.deposit(acc1, 100000)
    print("Balance after deposit:", wallet.get_balance(acc1))
    tx = wallet.withdraw(acc1, "1234", 5000)
    print("Withdrawal successful:", tx)
    transfer_tx = wallet.transfer(acc1, "1234", acc2, 2000)
    print("Transfer successful:", transfer_tx)
    print("Account 1 balance:", wallet.get_balance(acc1))
    print("Account 2 balance:", wallet.get_balance(acc2))


if __name__ == "__main__":
    main()
