import json
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog

FILE = Path("fms_data.json")
BG, FG, PANEL, BTN, ACCENT = "#121212", "#f2f2f2", "#1e1e1e", "#2b2b2b", "#2d89ef"


def nid(items):
    return max([i["id"] for i in items], default=0) + 1


def find(items, id_):
    return next((i for i in items if i["id"] == id_), None)


def load():
    if FILE.exists():
        with open(FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {}

    for key in ("users", "accounts", "categories", "transactions", "budgets"):
        data.setdefault(key, [])

    if not any(u.get("role") == "admin" for u in data["users"]):
        data["users"].append({
            "id": nid(data["users"]),
            "login": "admin",
            "password": "admin",
            "role": "admin"
        })

    if not data["categories"]:
        data["categories"].extend([
            {"id": 1, "name": "Продажи", "type": "Доход"},
            {"id": 2, "name": "Зарплата", "type": "Расход"},
            {"id": 3, "name": "Аренда", "type": "Расход"},
            {"id": 4, "name": "Прочие расходы", "type": "Расход"}
        ])
    return data


def save(data):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def money(value):
    return f"{float(value):,.2f}".replace(",", " ")


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("FMS - система финансового менеджмента")
        self.root.geometry("900x560")
        self.data = load()
        self.user = None
        self.transaction_ids = []
        save(self.data)
        self.login()

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.root.configure(bg=BG)

    def title(self, text):
        tk.Label(
            self.root, text=text, bg=BG, fg=FG,
            font=("Arial", 20, "bold")
        ).pack(pady=18)

    def btn(self, text, command, color=BTN):
        tk.Button(
            self.root, text=text, command=command, width=36, height=2,
            bg=color, fg=FG, relief="flat", activebackground=ACCENT
        ).pack(pady=5)

    def inp(self, text, show=None):
        tk.Label(self.root, text=text, bg=BG, fg=FG).pack()
        entry = tk.Entry(
            self.root, width=34, bg=PANEL, fg=FG,
            insertbackground=FG, show=show, relief="flat"
        )
        entry.pack(pady=6, ipady=6)
        return entry

    def admin(self):
        return self.user and self.user["role"] == "admin"

    def login(self):
        self.clear()
        self.user = None
        self.title("FMS - система финансового менеджмента")
        login = self.inp("Логин")
        password = self.inp("Пароль", "*")

        def enter():
            for user in self.data["users"]:
                if user["login"] == login.get() and user["password"] == password.get():
                    self.user = user
                    self.menu()
                    return
            messagebox.showerror("Ошибка", "Неверный логин или пароль")

        self.btn("Войти", enter, ACCENT)
        self.btn("Регистрация", self.register)

    def register(self):
        self.clear()
        self.title("Регистрация")
        login = self.inp("Логин")
        password = self.inp("Пароль", "*")

        def add_user():
            user_login = login.get().strip()
            user_password = password.get().strip()
            if not user_login or not user_password:
                messagebox.showwarning("Ошибка", "Заполните все поля")
                return
            if any(u["login"] == user_login for u in self.data["users"]):
                messagebox.showwarning("Ошибка", "Такой пользователь уже есть")
                return
            self.data["users"].append({
                "id": nid(self.data["users"]),
                "login": user_login,
                "password": user_password,
                "role": "user"
            })
            save(self.data)
            messagebox.showinfo("Готово", "Регистрация успешна")
            self.login()

        self.btn("Зарегистрироваться", add_user, ACCENT)
        self.btn("Назад", self.login)

    def menu(self):
        self.clear()
        self.title("Панель администратора" if self.admin() else "Панель пользователя")
        tk.Label(
            self.root,
            text=f"Пользователь: {self.user['login']} | Роль: {self.user['role']}",
            bg=BG, fg=FG
        ).pack(pady=5)
        self.btn("Счета", self.accounts)
        self.btn("Категории", self.categories)
        self.btn("Добавить операцию", self.add_transaction, ACCENT)
        self.btn("Мои операции" if not self.admin() else "Все операции", self.transactions)
        self.btn("Бюджеты", self.budgets)
        self.btn("Финансовый отчет", self.report)
        if self.admin():
            self.btn("Пользователи", self.users)
        self.btn("Выйти", self.login)

    def screen(self, title, rows, actions=()):
        self.clear()
        self.title(title)
        box = tk.Listbox(
            self.root, width=125, height=16, bg=PANEL, fg=FG,
            selectbackground=ACCENT, relief="flat"
        )
        box.pack(pady=10)
        for row in rows or ["Нет данных"]:
            box.insert(tk.END, row)
        for text, command in actions:
            self.btn(text, lambda c=command: c(box), ACCENT)
        self.btn("Назад", self.menu)

    def accounts(self):
        rows = [
            f'ID {a["id"]} | {a["name"]} | валюта: {a["currency"]} | начальный остаток: {money(a["balance"])}'
            for a in self.data["accounts"]
        ]
        actions = [("Добавить счет", lambda box: self.add_account())] if self.admin() else []
        self.screen("Счета", rows, actions)

    def add_account(self):
        name = simpledialog.askstring("Счет", "Название счета:")
        if not name:
            return
        currency = simpledialog.askstring("Счет", "Валюта, например RUB:") or "RUB"
        try:
            balance = float(simpledialog.askstring("Счет", "Начальный остаток:") or 0)
        except ValueError:
            messagebox.showwarning("Ошибка", "Сумма должна быть числом")
            return
        self.data["accounts"].append({
            "id": nid(self.data["accounts"]),
            "name": name,
            "currency": currency,
            "balance": balance
        })
        save(self.data)
        self.accounts()

    def categories(self):
        rows = [f'ID {c["id"]} | {c["name"]} | тип: {c["type"]}' for c in self.data["categories"]]
        actions = [("Добавить категорию", lambda box: self.add_category())] if self.admin() else []
        self.screen("Категории доходов и расходов", rows, actions)

    def add_category(self):
        name = simpledialog.askstring("Категория", "Название категории:")
        if not name:
            return
        type_ = simpledialog.askstring("Категория", "Тип: Доход или Расход:") or "Расход"
        if type_ not in ("Доход", "Расход"):
            messagebox.showwarning("Ошибка", "Тип должен быть: Доход или Расход")
            return
        self.data["categories"].append({
            "id": nid(self.data["categories"]),
            "name": name,
            "type": type_
        })
        save(self.data)
        self.categories()

    def add_transaction(self):
        if not self.data["accounts"]:
            messagebox.showwarning("Ошибка", "Сначала администратор должен добавить счет")
            return
        accounts = "\n".join(f'{a["id"]} - {a["name"]}' for a in self.data["accounts"])
        account_id = simpledialog.askinteger("Операция", "Введите ID счета:\n\n" + accounts)
        account = find(self.data["accounts"], account_id)
        if not account:
            messagebox.showwarning("Ошибка", "Счет не найден")
            return

        categories = "\n".join(f'{c["id"]} - {c["name"]} ({c["type"]})' for c in self.data["categories"])
        category_id = simpledialog.askinteger("Операция", "Введите ID категории:\n\n" + categories)
        category = find(self.data["categories"], category_id)
        if not category:
            messagebox.showwarning("Ошибка", "Категория не найдена")
            return

        try:
            amount = float(simpledialog.askstring("Операция", "Сумма операции:") or 0)
        except ValueError:
            messagebox.showwarning("Ошибка", "Сумма должна быть числом")
            return
        if amount <= 0:
            messagebox.showwarning("Ошибка", "Сумма должна быть больше нуля")
            return

        date = simpledialog.askstring("Операция", "Дата операции, например 18.06.2026:")
        comment = simpledialog.askstring("Операция", "Комментарий:") or ""
        if not date:
            messagebox.showwarning("Ошибка", "Введите дату операции")
            return

        self.data["transactions"].append({
            "id": nid(self.data["transactions"]),
            "account": account_id,
            "category": category_id,
            "type": category["type"],
            "amount": amount,
            "date": date,
            "comment": comment,
            "user": self.user["login"],
            "status": "Ожидает подтверждения",
            "created": datetime.now().strftime("%d.%m.%Y %H:%M")
        })
        save(self.data)
        messagebox.showinfo("Готово", "Финансовая операция создана")

    def transactions(self):
        rows = []
        self.transaction_ids = []
        for operation in self.data["transactions"]:
            if not self.admin() and operation["user"] != self.user["login"]:
                continue
            account = find(self.data["accounts"], operation["account"])
            category = find(self.data["categories"], operation["category"])
            account_name = account["name"] if account else "Счет не найден"
            category_name = category["name"] if category else "Категория не найдена"
            rows.append(
                f'ID {operation["id"]} | {operation["date"]} | {operation["type"]} | '
                f'{money(operation["amount"])} | {account_name} | {category_name} | '
                f'автор: {operation["user"]} | {operation["status"]}'
            )
            self.transaction_ids.append(operation["id"])
        actions = [("Подтвердить операцию", self.confirm_transaction)] if self.admin() else []
        self.screen("Финансовые операции", rows, actions)

    def confirm_transaction(self, box):
        if not box.curselection() or box.curselection()[0] >= len(self.transaction_ids):
            messagebox.showwarning("Ошибка", "Выберите операцию")
            return
        operation = find(self.data["transactions"], self.transaction_ids[box.curselection()[0]])
        operation["status"] = "Подтверждена"
        save(self.data)
        messagebox.showinfo("Готово", "Операция подтверждена")
        self.transactions()

    def budgets(self):
        rows = []
        for budget in self.data["budgets"]:
            if not self.admin() and budget["user"] != self.user["login"]:
                continue
            category = find(self.data["categories"], budget["category"])
            category_name = category["name"] if category else "Категория не найдена"
            rows.append(
                f'ID {budget["id"]} | месяц: {budget["month"]} | {category_name} | '
                f'лимит: {money(budget["limit"])} | пользователь: {budget["user"]}'
            )
        self.screen("Бюджеты", rows, [("Добавить бюджет", lambda box: self.add_budget())])

    def add_budget(self):
        expense_categories = [c for c in self.data["categories"] if c["type"] == "Расход"]
        if not expense_categories:
            messagebox.showwarning("Ошибка", "Нет расходных категорий")
            return
        categories = "\n".join(f'{c["id"]} - {c["name"]}' for c in expense_categories)
        category_id = simpledialog.askinteger("Бюджет", "Введите ID категории расходов:\n\n" + categories)
        if not find(expense_categories, category_id):
            messagebox.showwarning("Ошибка", "Категория не найдена")
            return
        month = simpledialog.askstring("Бюджет", "Месяц, например 06.2026:")
        try:
            limit = float(simpledialog.askstring("Бюджет", "Лимит расходов:") or 0)
        except ValueError:
            messagebox.showwarning("Ошибка", "Лимит должен быть числом")
            return
        if not month or limit <= 0:
            messagebox.showwarning("Ошибка", "Заполните данные бюджета")
            return
        self.data["budgets"].append({
            "id": nid(self.data["budgets"]),
            "category": category_id,
            "month": month,
            "limit": limit,
            "user": self.user["login"]
        })
        save(self.data)
        self.budgets()

    def report(self):
        income = 0.0
        expense = 0.0
        for operation in self.data["transactions"]:
            if operation["status"] != "Подтверждена":
                continue
            if not self.admin() and operation["user"] != self.user["login"]:
                continue
            if operation["type"] == "Доход":
                income += operation["amount"]
            else:
                expense += operation["amount"]

        balance = income - expense
        rows = [
            f"Подтвержденные доходы: {money(income)}",
            f"Подтвержденные расходы: {money(expense)}",
            f"Итоговый финансовый результат: {money(balance)}"
        ]
        self.screen("Финансовый отчет", rows)

    def users(self):
        rows = [f'ID {u["id"]} | логин: {u["login"]} | роль: {u["role"]}' for u in self.data["users"]]
        self.screen("Пользователи", rows)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()

