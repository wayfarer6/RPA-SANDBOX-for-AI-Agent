"""Browser-only AltoroJ demo operations, shared by Robot and RPA Sandbox replay."""

import argparse
import fcntl
import importlib.util
import json
import os
import re
import secrets
import sys
import tempfile
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import (
    InvalidSessionIdException,
    StaleElementReferenceException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait

ROOT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:8080/altoromutual/"
GRID = "http://127.0.0.1:4447"
KINDS = {"Checking", "Savings"}
STATE = Path(
    os.environ.get("ALTORO_RUN_DIR", Path.home() / ".local/state/rpa-altoro")
).resolve()


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def save(name, value):
    with tempfile.NamedTemporaryFile("w", dir=STATE, delete=False) as stream:
        json.dump(value, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(stream.name, STATE / name)


def load(name):
    path = STATE / name
    return json.loads(path.read_text()) if path.exists() else {}


def recorder():
    if "gui_recorder" in sys.modules:
        return sys.modules["gui_recorder"]
    path = ROOT.parents[1] / "sample-rpa/gui_recorder-v7.py"
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("gui_recorder", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def setting(name, default=None):
    return recorder().resolve_credential("ALTORO_" + name, default=default)


def demo_password():
    password = setting("PASSWORD")
    require(
        1 <= len(password) <= 20
        and password == password.strip()
        and password == password.lower()
        and all(character.isprintable() for character in password),
        "Use a new disposable AltoroJ demo password of 1–20 characters, "
        "without uppercase letters or surrounding whitespace. AltoroJ v3.4 "
        "lowercases passwords at login but stores their original case when "
        "creating users. Choose a lowercase test password; this script never "
        "changes a supplied password.",
    )
    return password


def ocr(element, expected, name):
    # Crop the actual browser pixels to the specific visible account cell or receipt.
    from io import BytesIO

    from PIL import Image, ImageOps

    png = Image.open(BytesIO(element.screenshot_as_png)).convert("RGB")
    png = ImageOps.expand(
        png.resize((png.width * 2, png.height * 2)), border=12, fill="white"
    )
    with tempfile.NamedTemporaryFile(suffix=".png") as image:
        png.save(image.name)
        recorder().assert_ocr_text(
            name, expected=expected, image=image.name, languages=("en",), retries=0
        )


def money(text):
    return Decimal(text.strip().replace("$", "").replace(",", ""))


class ExistingBrowser(webdriver.Remote):
    def __init__(self, session_id):
        self.saved_id = session_id
        super().__init__(GRID, options=webdriver.ChromeOptions())

    def start_session(self, capabilities):
        self.session_id = self.saved_id
        self.caps = {}


class Bank:
    def __init__(self, driver):
        self.d = driver
        self.user = setting("USER", "rpa_demo")
        require(
            re.fullmatch(r"rpa_[a-z0-9_]{1,24}", self.user),
            "Use a dedicated rpa_ demo username",
        )

    def css(self, selector):
        return self.d.find_element(By.CSS_SELECTOR, selector)

    def control(self, form, name):
        # The legacy tables place some controls outside their form's DOM subtree.
        return self.d.execute_script(
            "return document.forms[arguments[0]].elements.namedItem(arguments[1])",
            form,
            name,
        )

    def page(self, path):
        self.d.get(BASE + path)

    def login(self, admin=False):
        self.d.delete_all_cookies()
        self.page("login.jsp")
        user = "admin" if admin else self.user
        password = setting("ADMIN_PASSWORD", "admin") if admin else demo_password()
        self.css("#uid").send_keys(user)
        self.css("#passw").send_keys(password)
        self.css("#login input[type=submit]").click()
        WebDriverWait(self.d, 8).until(lambda d: d.find_elements(By.ID, "listAccounts"))
        require(
            self.css("h1").text.strip()
            == ("Hello Admin User" if admin else "Hello RPA Demo"),
            "Unexpected signed-in account",
        )

    def accounts(self):
        self.page("bank/main.jsp")
        return {
            opt.text.split(maxsplit=1)[1]: opt.get_attribute("value")
            for opt in Select(self.css("#listAccounts")).options
        }

    def wait_for_admin_result(self, action):
        WebDriverWait(
            self.d, 10, ignored_exceptions=(StaleElementReferenceException,)
        ).until(
            lambda driver: (
                "operation has completed successfully"
                in driver.find_element(By.TAG_NAME, "body").text
            ),
            message=f"{action} confirmation missing",
        )

    def provision(self):
        password = demo_password()
        self.login(admin=True)
        self.page("admin/admin.jsp")
        users = Select(self.control("addAccount", "username"))
        if self.user not in [option.text for option in users.options]:
            for name, value in (
                ("firstname", "RPA"),
                ("lastname", "Demo"),
                ("username", self.user),
                ("password1", password),
                ("password2", password),
            ):
                self.control("addUser", name).send_keys(value)
            self.control("addUser", "add").click()
            self.wait_for_admin_result("Add User")
        self.login()
        missing = KINDS - self.accounts().keys()
        if missing:
            self.login(admin=True)
            for kind in sorted(missing):
                self.page("admin/admin.jsp")
                Select(self.control("addAccount", "username")).select_by_value(
                    self.user
                )
                Select(self.control("addAccount", "accttypes")).select_by_value(kind)
                self.css("input[value='Add Account']").click()
                self.wait_for_admin_result("Add Account")
        self.login()
        ids = self.accounts()
        require(KINDS <= ids.keys(), "The new customer's accounts are missing")
        return {"user": self.user, "accounts": ids}

    def balance(self, account):
        self.page("bank/main.jsp")
        Select(self.css("#listAccounts")).select_by_value(account)
        self.css("#btnGetAccount").click()
        row = self.d.find_element(
            By.XPATH,
            "//td[normalize-space(.)='Available balance']/following-sibling::td[1]",
        )
        value = money(row.text)
        ocr(row, format(value, ".2f"), "available_balance")
        return format(value, ".2f")

    def snapshot(self):
        ids = self.accounts()
        return {
            kind: {"id": ids[kind], "balance": self.balance(ids[kind])}
            for kind in sorted(KINDS)
        }

    def history(self):
        self.page("bank/transaction.jsp")
        rows = self.d.find_elements(By.CSS_SELECTOR, "table[id$='MyTransactions'] tr")[
            1:
        ]
        records = []
        for row in rows:
            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) == 5:
                records.append([cell.text.strip() for cell in cells])
        return records

    def prepare(self):
        prior = load("review.json")
        require(
            prior.get("status") not in ("submitting", "receipt"),
            "Reconcile the previous submission first",
        )
        source, dest = setting("FROM", "Checking"), setting("TO", "Savings")
        require({source, dest} == KINDS, "Select two different deposit accounts")
        raw = setting("AMOUNT", "12.34")
        require(
            re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,2})?", raw),
            "Enter a positive decimal amount",
        )
        amount = Decimal(raw)
        balances = self.snapshot()
        require(
            0 < amount <= Decimal(balances[source]["balance"]),
            "Insufficient demo funds or zero amount",
        )
        previously_seen = [row[0] for row in self.history()]
        self.page("bank/transfer.jsp")
        for name, kind in (("fromAccount", source), ("toAccount", dest)):
            Select(self.css("#" + name)).select_by_value(balances[kind]["id"])
        self.css("#transferAmount").send_keys(format(amount, ".2f"))
        review = {
            "user": self.user,
            "source": source,
            "destination": dest,
            "amount": format(amount, ".2f"),
            "before": balances,
            "history_ids": previously_seen,
            "approval": secrets.token_hex(6),
            "status": "prepared",
            "session": self.d.session_id,
            "window": self.d.current_window_handle,
        }
        self.d.save_screenshot(str(STATE / "prepared.png"))
        save("review.json", review)
        summary = {
            k: review[k]
            for k in (
                "status",
                "user",
                "source",
                "destination",
                "amount",
                "before",
                "approval",
            )
        }
        save("review-summary.json", summary)
        return summary

    def verify_ledger(self, review):
        amount = Decimal(review["amount"])
        after = self.snapshot()
        fresh = [r for r in self.history() if r[0] not in review["history_ids"]]
        posted = []
        for kind, action, delta in (
            (review["source"], "Withdrawal", -amount),
            (review["destination"], "Deposit", amount),
        ):
            old, new = review["before"][kind], after[kind]
            require(
                new["id"] == old["id"]
                and money(new["balance"]) == money(old["balance"]) + delta,
                f"{kind} balance does not reconcile",
            )
            matches = [
                r[0]
                for r in fresh
                if r[2] == old["id"] and r[3] == action and money(r[4]) == delta
            ]
            require(len(matches) == 1, f"Expected one new {action} history row")
            posted.extend(matches)
        self.d.save_screenshot(str(STATE / "history.png"))
        return {"after": after, "transaction_ids": posted}

    def commit(self):
        r = load("review.json")
        require(
            r and secrets.compare_digest(setting("APPROVAL", ""), r["approval"]),
            "Review the form and provide its approval token",
        )
        require(
            r["user"] == self.user and r["session"] == self.d.session_id,
            "Review belongs to a different session",
        )
        if r["status"] == "verified":
            return r["result"]
        if r["status"] == "prepared":
            self.d.switch_to.window(r["window"])
            require(
                self.d.current_url == BASE + "bank/transfer.jsp",
                "Transfer form changed; prepare again",
            )
            for name, kind in (
                ("fromAccount", r["source"]),
                ("toAccount", r["destination"]),
            ):
                require(
                    self.css("#" + name).get_attribute("value")
                    == r["before"][kind]["id"],
                    "Account selection changed",
                )
            require(
                self.css("#transferAmount").get_attribute("value") == r["amount"],
                "Amount changed",
            )
            # Recheck balances in a second tab without disturbing the reviewed form.
            self.d.switch_to.new_window("tab")
            try:
                require(
                    self.snapshot() == r["before"],
                    "Balances changed; prepare a fresh review",
                )
            finally:
                self.d.close()
                self.d.switch_to.window(r["window"])
            r["status"] = "submitting"
            save("review.json", r)  # A retry from here can only read outcomes.
            self.css("#transfer").click()
        if r["status"] == "submitting":
            receipt = self.css("span[id$='postResp']")
            pattern = r"([0-9.]+) was successfully transferred from Account (\d+) into Account (\d+)"
            match = re.search(pattern, receipt.text)
            require(
                match
                and Decimal(match[1]) == Decimal(r["amount"])
                and match[2] == r["before"][r["source"]]["id"]
                and match[3] == r["before"][r["destination"]]["id"],
                "Receipt missing or different; inspect history before proceeding",
            )
            ocr(receipt, "successfully transferred", "transfer_receipt")
            self.d.save_screenshot(str(STATE / "receipt.png"))
            r["status"] = "receipt"
            save("review.json", r)
        result = self.verify_ledger(r)
        r.update(status="verified", result=result)
        save("review.json", r)
        save("review-summary.json", {"status": "verified", **result})
        return result


@contextmanager
def session(stage):
    saved = load("browser.json")
    if stage in ("provision", "login"):
        require(
            load("review.json").get("status") not in ("submitting", "receipt"),
            "Resolve previous submission first",
        )
        if saved:
            try:
                ExistingBrowser(saved["id"]).quit()
            except InvalidSessionIdException:
                pass
        options = webdriver.ChromeOptions()
        options.add_argument("--window-size=1440,1000")
        options.add_experimental_option(
            "prefs",
            {
                "credentials_enable_service": False,
                "profile.password_manager_enabled": False,
            },
        )
        driver = webdriver.Remote(GRID, options=options)
        save(
            "browser.json",
            {"id": driver.session_id, "user": setting("USER", "rpa_demo")},
        )
    else:
        require(saved, "Run the login stage first")
        require(
            saved.get("user") == setting("USER", "rpa_demo"),
            "Sign in with the chosen demo user first",
        )
        driver = ExistingBrowser(saved["id"])
    try:
        driver.implicitly_wait(8)
        yield Bank(driver)
    finally:
        driver.command_executor.close()


def coordinate_login(host=None, port=None):
    from vnc_login import sign_in

    sign_in(
        recorder(),
        BASE,
        setting("USER", "rpa_demo"),
        demo_password(),
        host or os.environ.get("RPA_VNC_HOST", "127.0.0.1"),
        port or int(os.environ.get("RPA_VNC_PORT", "5905")),
        os.environ.get("VNC_PASSWORD", "secret"),
        float(os.environ.get("ALTORO_CLICK_PAUSE", "0")),
    )


def run(stage, host=None, port=None):
    # Validate before opening a browser or creating a customer. In particular,
    # do not leave behind a newly created account that cannot authenticate.
    if stage in ("provision", "login"):
        demo_password()
    if stage == "login" and os.environ.get("ALTORO_OPEN_DESKTOP") == "1":
        coordinate_login(host, port)
        return
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with session(stage) as bank:
            actions = {
                "provision": bank.provision,
                "login": lambda: coordinate_login(host, port),
                "balance": bank.snapshot,
                "prepare": bank.prepare,
                "commit": bank.commit,
            }
            result = actions[stage]()
            print(json.dumps(result or {"status": "signed in"}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage", choices=("provision", "login", "balance", "prepare", "commit")
    )
    run(parser.parse_args().stage)
