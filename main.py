#!/usr/bin/env python3
"""
Калькулятор на Tkinter.

Окно с четырьмя вкладками: вычисления, формулы, деньги и единицы.
Вся математика лежит в пакете calc, здесь — только интерфейс и состояние окна.

Запуск:  python3 main.py
"""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from calc import expressions, finance, geometry, units

APP_TITLE = "Калькулятор"
APP_VERSION = "2.0"
HISTORY_LIMIT = 50

# Палитра. Подобрана так, чтобы читаться и на светлой, и на тёмной системе.
COLORS = {
    "bg": "#f4f1ea",
    "panel": "#fbfaf6",
    "display": "#ece7dd",
    "ink": "#2b2822",
    "ink_soft": "#6c6659",
    "ink_faint": "#9b9483",
    "accent": "#b2502c",
    "accent_soft": "#f2e2d7",
    "key": "#ffffff",
    "key_fn": "#f6f1e8",
    "key_op": "#f1e6d5",
    "danger": "#a33a2d",
    "ok": "#3f6b4a",
    "line": "#ded7c8",
}


def parse_user_number(text):
    """Поле ввода → float. Пустое, пробелы и запятая не считаются ошибкой."""
    text = str(text).strip().replace(" ", "").replace("\u00a0", "")
    if not text:
        return 0.0
    return float(text.replace(",", "."))


class CalculatorApp:
    def __init__(self, root):
        self.root = root
        self.degrees = True
        self.inverse = False
        self.memory = 0.0
        self.memory_on = False
        self.last_answer = 0.0
        self.history = []
        self.after_result = False
        self.preview_job = None

        self._build_style()
        self._build_menu()
        self._build_layout()
        self._bind_keys()
        self.expression.focus_set()
        self._update_preview()

    # ------------------------------------------------------------- оформление

    def _build_style(self):
        self.root.title("%s %s" % (APP_TITLE, APP_VERSION))
        self.root.configure(bg=COLORS["bg"])
        self.root.minsize(860, 600)

        family = self._pick_font()
        self.ui_font = tkfont.Font(family=family, size=10)
        self.mono_font = tkfont.Font(family=self._pick_mono(), size=11)
        self.display_font = tkfont.Font(family=self._pick_mono(), size=20)
        self.preview_font = tkfont.Font(family=self._pick_mono(), size=12)
        self.heading_font = tkfont.Font(family=family, size=13, weight="bold")
        self.small_font = tkfont.Font(family=family, size=9)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TNotebook", background=COLORS["bg"], borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=COLORS["display"],
            foreground=COLORS["ink_soft"],
            padding=(16, 7),
            font=self.ui_font,
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", COLORS["panel"])],
            foreground=[("selected", COLORS["accent"])],
        )
        style.configure("TFrame", background=COLORS["panel"])
        style.configure("Bg.TFrame", background=COLORS["bg"])
        style.configure("TLabel", background=COLORS["panel"], foreground=COLORS["ink"], font=self.ui_font)

    @staticmethod
    def _pick_font():
        available = set(tkfont.families())
        for name in ("Segoe UI", "Inter", "DejaVu Sans", "Liberation Sans", "Arial"):
            if name in available:
                return name
        return "TkDefaultFont"

    @staticmethod
    def _pick_mono():
        available = set(tkfont.families())
        for name in ("Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Liberation Mono", "Courier New"):
            if name in available:
                return name
        return "TkFixedFont"

    def _build_menu(self):
        menu = tk.Menu(self.root)
        self.root.configure(menu=menu)

        file_menu = tk.Menu(menu, tearoff=0)
        file_menu.add_command(label="Скопировать результат", command=self._copy_result)
        file_menu.add_command(label="Очистить историю", command=self._clear_history)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.root.destroy)
        menu.add_cascade(label="Файл", menu=file_menu)

        help_menu = tk.Menu(menu, tearoff=0)
        help_menu.add_command(label="Как писать выражения", command=self._show_help)
        help_menu.add_command(label="О программе", command=self._show_about)
        menu.add_cascade(label="Справка", menu=help_menu)

    # ------------------------------------------------------------- разметка

    def _build_layout(self):
        outer = tk.Frame(self.root, bg=COLORS["bg"])
        outer.pack(fill="both", expand=True, padx=14, pady=(12, 6))

        notebook = ttk.Notebook(outer)
        notebook.pack(fill="both", expand=True)

        calc_tab = tk.Frame(notebook, bg=COLORS["panel"])
        formulas_tab = tk.Frame(notebook, bg=COLORS["panel"])
        money_tab = tk.Frame(notebook, bg=COLORS["panel"])
        units_tab = tk.Frame(notebook, bg=COLORS["panel"])

        notebook.add(calc_tab, text="  Вычисления  ")
        notebook.add(formulas_tab, text="  Формулы  ")
        notebook.add(money_tab, text="  Деньги  ")
        notebook.add(units_tab, text="  Единицы  ")

        self._build_calc_tab(calc_tab)
        self._build_formulas_tab(formulas_tab)
        self._build_money_tab(money_tab)
        self._build_units_tab(units_tab)

        status = tk.Label(
            self.root,
            text="Enter — посчитать · ↑ — прошлое выражение · Esc — очистить",
            bg=COLORS["bg"],
            fg=COLORS["ink_faint"],
            font=self.small_font,
            anchor="w",
        )
        status.pack(fill="x", padx=18, pady=(0, 8))

    # ------------------------------------------------------------- вычисления

    def _build_calc_tab(self, parent):
        left = tk.Frame(parent, bg=COLORS["panel"])
        left.pack(side="left", fill="both", expand=True, padx=(14, 8), pady=14)

        right = tk.Frame(parent, bg=COLORS["panel"], width=250)
        right.pack(side="right", fill="y", padx=(8, 14), pady=14)
        right.pack_propagate(False)

        # строка состояния над дисплеем
        meta = tk.Frame(left, bg=COLORS["panel"])
        meta.pack(fill="x", pady=(0, 6))

        self.angle_btn = self._flat_button(meta, "DEG", self._toggle_angle, width=5)
        self.angle_btn.pack(side="left")

        self.inv_btn = self._flat_button(meta, "inv", self._toggle_inverse, width=5)
        self.inv_btn.pack(side="left", padx=(6, 0))

        self.memory_label = tk.Label(
            meta, text="", bg=COLORS["panel"], fg=COLORS["ok"], font=self.small_font, anchor="w"
        )
        self.memory_label.pack(side="left", padx=(10, 0))

        self.flash_label = tk.Label(
            meta, text="", bg=COLORS["panel"], fg=COLORS["accent"], font=self.small_font, anchor="e"
        )
        self.flash_label.pack(side="right")

        # дисплей
        display = tk.Frame(left, bg=COLORS["display"], bd=0, highlightthickness=1,
                           highlightbackground=COLORS["line"])
        display.pack(fill="x")

        self.expr_var = tk.StringVar()
        self.expression = tk.Entry(
            display,
            textvariable=self.expr_var,
            font=self.display_font,
            bg=COLORS["display"],
            fg=COLORS["ink"],
            insertbackground=COLORS["ink"],
            relief="flat",
            justify="right",
            bd=0,
        )
        self.expression.pack(fill="x", padx=12, pady=(10, 4))
        self.expr_var.trace_add("write", lambda *_: self._schedule_preview())

        self.preview_label = tk.Label(
            display,
            text="0",
            font=self.preview_font,
            bg=COLORS["display"],
            fg=COLORS["ink_soft"],
            anchor="e",
        )
        self.preview_label.pack(fill="x", padx=12, pady=(0, 10))

        # память и служебные кнопки
        tools = tk.Frame(left, bg=COLORS["panel"])
        tools.pack(fill="x", pady=(8, 8))

        for title, command, tip in (
            ("MC", self._memory_clear, "Очистить память"),
            ("MR", self._memory_recall, "Вставить из памяти"),
            ("M+", self._memory_add, "Прибавить к памяти"),
            ("M−", self._memory_sub, "Вычесть из памяти"),
        ):
            button = self._flat_button(tools, title, command, width=4)
            button.pack(side="left", padx=(0, 4))
            self._tooltip(button, tip)

        self.copy_btn = self._flat_button(tools, "копировать", self._copy_result)
        self.copy_btn.pack(side="right")
        self._tooltip(self.copy_btn, "Скопировать результат в буфер")

        # клавиатура
        keypad = tk.Frame(left, bg=COLORS["panel"])
        keypad.pack(fill="both", expand=True)

        layout = [
            [("sin", "sin("), ("cos", "cos("), ("tan", "tan("), ("ln", "ln("), ("lg", "lg(")],
            [("√", "sqrt("), ("x²", "^2"), ("xʸ", "^"), ("1/x", "recip"), ("|x|", "abs-wrap")],
            [("(", "("), (")", ")"), ("π", "pi"), ("e", "e"), ("%", "%")],
            [("7", "7"), ("8", "8"), ("9", "9"), ("÷", "÷"), ("⌫", "back")],
            [("4", "4"), ("5", "5"), ("6", "6"), ("×", "×"), ("C", "clear")],
            [("1", "1"), ("2", "2"), ("3", "3"), ("−", "−"), ("ans", "ans")],
            [("±", "sign"), ("0", "0"), (",", ","), ("+", "+"), ("=", "equals")],
        ]

        self.trig_buttons = []

        for row_index, row in enumerate(layout):
            keypad.rowconfigure(row_index, weight=1)
            for column_index, (label, action) in enumerate(row):
                keypad.columnconfigure(column_index, weight=1)
                button = self._make_key(keypad, label, action)
                button.grid(
                    row=row_index,
                    column=column_index,
                    sticky="nsew",
                    padx=3,
                    pady=3,
                )
                if action in ("sin(", "cos(", "tan("):
                    self.trig_buttons.append(button)

        self._build_history(right)

    def _make_key(self, parent, label, action):
        if action == "equals":
            bg, fg = COLORS["accent"], "#fff7ef"
        elif action in ("÷", "×", "−", "+"):
            bg, fg = COLORS["key_op"], COLORS["accent"]
        elif action in ("back", "clear"):
            bg, fg = COLORS["key"], COLORS["danger"]
        elif action in ("7", "8", "9", "4", "5", "6", "1", "2", "3", "0", ",", "sign"):
            bg, fg = COLORS["key"], COLORS["ink"]
        else:
            bg, fg = COLORS["key_fn"], COLORS["ink_soft"]

        button = tk.Button(
            parent,
            text=label,
            command=lambda: self._press(action),
            font=self.mono_font if len(label) <= 3 else self.ui_font,
            bg=bg,
            fg=fg,
            activebackground=COLORS["accent_soft"],
            activeforeground=COLORS["ink"],
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["line"],
            cursor="hand2",
            takefocus=0,
        )
        button.bind("<Enter>", lambda e, b=button: b.configure(highlightbackground=COLORS["accent"]))
        button.bind("<Leave>", lambda e, b=button: b.configure(highlightbackground=COLORS["line"]))
        return button

    def _flat_button(self, parent, text, command, width=None):
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=self.small_font if len(text) > 4 else self.ui_font,
            bg=COLORS["panel"],
            fg=COLORS["ink_soft"],
            activebackground=COLORS["accent_soft"],
            activeforeground=COLORS["accent"],
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["line"],
            padx=6,
            pady=2,
            width=width,
            cursor="hand2",
            takefocus=0,
        )

    # ------------------------------------------------------------- история

    def _build_history(self, parent):
        title = tk.Label(
            parent, text="История", font=self.heading_font, bg=COLORS["panel"], fg=COLORS["ink"], anchor="w"
        )
        title.pack(fill="x", pady=(0, 6))

        frame = tk.Frame(parent, bg=COLORS["panel"])
        frame.pack(fill="both", expand=True)

        scrollbar = tk.Scrollbar(frame, orient="vertical")
        scrollbar.pack(side="right", fill="y")

        self.history_box = tk.Listbox(
            frame,
            yscrollcommand=scrollbar.set,
            bg=COLORS["panel"],
            fg=COLORS["ink_soft"],
            selectbackground=COLORS["accent_soft"],
            selectforeground=COLORS["ink"],
            font=self.small_font,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["line"],
            activestyle="none",
            exportselection=False,
        )
        self.history_box.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=self.history_box.yview)

        self.history_box.bind("<Double-Button-1>", lambda event: self._use_history())
        self.history_box.bind("<Return>", lambda event: self._use_history())

        bottom = tk.Frame(parent, bg=COLORS["panel"])
        bottom.pack(fill="x", pady=(6, 0))

        hint = tk.Label(
            bottom,
            text="двойной клик — вставить",
            font=self.small_font,
            bg=COLORS["panel"],
            fg=COLORS["ink_faint"],
        )
        hint.pack(side="left")

        clear = self._flat_button(bottom, "очистить", self._clear_history)
        clear.pack(side="right")

    def _refresh_history(self):
        self.history_box.delete(0, "end")
        for expression_text, value in self.history:
            self.history_box.insert("end", "%s  =  %s" % (expression_text, expressions.format_number(value)))

    def _use_history(self):
        selection = self.history_box.curselection()
        if not selection:
            return
        index = selection[0]
        expression_text = self.history[index][0]
        self.expr_var.set(expression_text)
        self.after_result = False
        self.expression.icursor("end")
        self.expression.focus_set()

    def _clear_history(self):
        self.history = []
        self._refresh_history()

    # ------------------------------------------------------------- формулы

    def _build_formulas_tab(self, parent):
        body = tk.Frame(parent, bg=COLORS["panel"])
        body.pack(fill="both", expand=True, padx=14, pady=14)

        canvas = tk.Canvas(body, bg=COLORS["panel"], highlightthickness=0)
        scrollbar = tk.Scrollbar(body, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=COLORS["panel"])

        inner.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw", tags="inner")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure("inner", width=event.width))

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for group_name, formulas in geometry.grouped():
            heading = tk.Label(
                inner,
                text=group_name.upper(),
                font=self.small_font,
                bg=COLORS["panel"],
                fg=COLORS["ink_faint"],
                anchor="w",
            )
            heading.pack(fill="x", pady=(12 if self._formulas_started(inner) else 0, 4))

            for formula in formulas:
                self._formula_card(inner, formula)

        canvas.bind_all("<MouseWheel>", lambda event: canvas.yview_scroll(-1 * (event.delta // 120), "units"))
        canvas.bind_all("<Button-4>", lambda event: canvas.yview_scroll(-1, "units"))
        canvas.bind_all("<Button-5>", lambda event: canvas.yview_scroll(1, "units"))

    @staticmethod
    def _formulas_started(container):
        return bool(container.winfo_children())

    def _formula_card(self, parent, formula):
        card = tk.Frame(parent, bg=COLORS["panel"], highlightthickness=1, highlightbackground=COLORS["line"])
        card.pack(fill="x", pady=3)

        top = tk.Frame(card, bg=COLORS["panel"])
        top.pack(fill="x", padx=10, pady=(8, 4))

        name = tk.Label(
            top, text=formula["name"], font=self.ui_font, bg=COLORS["panel"], fg=COLORS["ink"], anchor="w"
        )
        name.pack(side="left")

        runner = self._flat_button(top, "посчитать", None)
        runner.configure(command=lambda: self._run_formula(formula, inputs, result))
        runner.pack(side="right")

        formula_label = tk.Label(
            top,
            text=formula["formula"],
            font=self.mono_font,
            bg=COLORS["panel"],
            fg=COLORS["ink_soft"],
        )
        formula_label.pack(side="right", padx=12)

        row = tk.Frame(card, bg=COLORS["panel"])
        row.pack(fill="x", padx=10, pady=(0, 8))

        inputs = []
        for field in formula["fields"]:
            label = tk.Label(
                row,
                text=field["label"] + (", " + field["unit"] if field["unit"] else ""),
                font=self.small_font,
                bg=COLORS["panel"],
                fg=COLORS["ink_faint"],
            )
            label.pack(side="left", padx=(0, 4))

            entry = tk.Entry(
                row,
                width=7,
                font=self.ui_font,
                bg=COLORS["key"],
                fg=COLORS["ink"],
                relief="flat",
                highlightthickness=1,
                highlightbackground=COLORS["line"],
                justify="right",
            )
            entry.insert(0, str(field["default"]))
            entry.pack(side="left", padx=(0, 12))
            inputs.append((field, entry))

        result = tk.Label(
            card,
            text="",
            font=self.mono_font,
            bg=COLORS["panel"],
            fg=COLORS["ok"],
            anchor="w",
            justify="left",
        )
        result.pack(fill="x", padx=10, pady=(0, 8))

    def _run_formula(self, formula, inputs, result_label):
        values = {}
        try:
            for field, entry in inputs:
                values[field["key"]] = parse_user_number(entry.get())
            lines = formula["compute"](values)
        except ValueError as error:
            result_label.configure(text=str(error) or "Проверьте числа в полях", fg=COLORS["danger"])
            return
        except Exception as error:  # расчёт не должен ронять окно
            result_label.configure(text="Не удалось посчитать: %s" % error, fg=COLORS["danger"])
            return

        text = "   ".join(
            "%s: %s %s" % (line["label"], expressions.format_number(line["value"], digits=8), line["unit"])
            for line in lines
        )
        result_label.configure(text=text, fg=COLORS["ok"])

    # ------------------------------------------------------------- деньги

    def _build_money_tab(self, parent):
        wrapper = tk.Frame(parent, bg=COLORS["panel"])
        wrapper.pack(fill="both", expand=True, padx=14, pady=14)

        columns = tk.Frame(wrapper, bg=COLORS["panel"])
        columns.pack(fill="both", expand=True)

        left = tk.Frame(columns, bg=COLORS["panel"])
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        right = tk.Frame(columns, bg=COLORS["panel"])
        right.pack(side="right", fill="both", expand=True, padx=(8, 0))

        self.vat_inputs = self._money_card(
            left, "НДС", [
                ("Сумма, ₽", "1000"),
                ("Ставка, %", "20"),
            ], mode_switch=True
        )
        self.discount_inputs = self._money_card(
            left, "Скидка", [
                ("Цена, ₽", "2500"),
                ("Скидка, %", "15"),
            ]
        )
        self.deposit_inputs = self._money_card(
            right, "Вклад", [
                ("Сумма, ₽", "100000"),
                ("Ставка, % год.", "12"),
                ("Срок, лет", "1"),
            ], with_period=True
        )
        self.loan_inputs = self._money_card(
            right, "Кредит", [
                ("Сумма, ₽", "500000"),
                ("Ставка, % год.", "16"),
                ("Срок, мес.", "36"),
            ]
        )

        self._recalculate_money()

    def _money_card(self, parent, title, fields, mode_switch=False, with_period=False):
        card = tk.Frame(parent, bg=COLORS["panel"], highlightthickness=1, highlightbackground=COLORS["line"])
        card.pack(fill="x", pady=(0, 10))

        header = tk.Frame(card, bg=COLORS["panel"])
        header.pack(fill="x", padx=12, pady=(10, 4))

        heading = tk.Label(
            header, text=title, font=self.heading_font, bg=COLORS["panel"], fg=COLORS["ink"], anchor="w"
        )
        heading.pack(side="left")

        state = {"mode": "add"}

        if mode_switch:
            switch = tk.Frame(header, bg=COLORS["panel"])
            switch.pack(side="right")

            add_btn = self._seg_button(switch, "начислить", True)
            extract_btn = self._seg_button(switch, "выделить", False)
            add_btn.pack(side="left")
            extract_btn.pack(side="left", padx=(4, 0))

            def choose(mode):
                state["mode"] = mode
                add_btn.configure(bg=COLORS["accent"] if mode == "add" else COLORS["panel"],
                                  fg="#fff7ef" if mode == "add" else COLORS["ink_soft"])
                extract_btn.configure(bg=COLORS["accent"] if mode == "extract" else COLORS["panel"],
                                      fg="#fff7ef" if mode == "extract" else COLORS["ink_soft"])
                self._recalculate_money()

            add_btn.configure(command=lambda: choose("add"))
            extract_btn.configure(command=lambda: choose("extract"))

        grid = tk.Frame(card, bg=COLORS["panel"])
        grid.pack(fill="x", padx=12)

        entries = {}
        for index, (label_text, default) in enumerate(fields):
            row = index // 2
            column = (index % 2) * 2

            label = tk.Label(
                grid, text=label_text, font=self.small_font, bg=COLORS["panel"],
                fg=COLORS["ink_faint"], anchor="w"
            )
            label.grid(row=row * 2, column=column, columnspan=2, sticky="w", pady=(6, 2))

            entry = tk.Entry(
                grid, font=self.ui_font, bg=COLORS["key"], fg=COLORS["ink"],
                relief="flat", highlightthickness=1, highlightbackground=COLORS["line"], width=14
            )
            entry.insert(0, default)
            entry.grid(row=row * 2 + 1, column=column, columnspan=2, sticky="we", padx=(0, 10))
            entry.bind("<KeyRelease>", lambda event: self._recalculate_money())
            entries[label_text] = entry

        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(2, weight=1)

        if with_period:
            period_row = tk.Frame(card, bg=COLORS["panel"])
            period_row.pack(fill="x", padx=12, pady=(8, 0))

            period_label = tk.Label(
                period_row, text="Капитализация", font=self.small_font,
                bg=COLORS["panel"], fg=COLORS["ink_faint"]
            )
            period_label.pack(side="left")

            period_var = tk.StringVar(value="ежемесячно")
            period_box = ttk.Combobox(
                period_row,
                textvariable=period_var,
                values=["ежемесячно", "ежеквартально", "раз в год", "каждый день", "без капитализации"],
                state="readonly",
                width=20,
                font=self.ui_font,
            )
            period_box.pack(side="right")
            period_box.bind("<<ComboboxSelected>>", lambda event: self._recalculate_money())
            state["period"] = period_var

        results = {}
        result_frame = tk.Frame(card, bg=COLORS["panel"])
        result_frame.pack(fill="x", padx=12, pady=(8, 10))

        for key in ("net", "tax", "total", "saved", "final", "income", "effective", "payment", "overpay"):
            row = tk.Frame(result_frame, bg=COLORS["panel"])
            label = tk.Label(
                row, text="", font=self.small_font, bg=COLORS["panel"], fg=COLORS["ink_faint"], anchor="w"
            )
            value = tk.Label(
                row, text="—", font=self.mono_font, bg=COLORS["panel"], fg=COLORS["ink"], anchor="e"
            )
            results[key] = (row, label, value)
            row.pack_forget()

        return {"entries": entries, "results": results, "state": state}

    def _seg_button(self, parent, text, active):
        return tk.Button(
            parent,
            text=text,
            font=self.small_font,
            bg=COLORS["accent"] if active else COLORS["panel"],
            fg="#fff7ef" if active else COLORS["ink_soft"],
            activebackground=COLORS["accent"],
            activeforeground="#fff7ef",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["line"],
            padx=8,
            cursor="hand2",
            takefocus=0,
        )

    def _recalculate_money(self):
        try:
            self._update_vat()
        except Exception:
            pass
        try:
            self._update_discount()
        except Exception:
            pass
        try:
            self._update_deposit()
        except Exception:
            pass
        try:
            self._update_loan()
        except Exception:
            pass

    def _read_money(self, card, labels):
        values = []
        for label in labels:
            try:
                values.append(parse_user_number(card["entries"][label].get()))
            except ValueError:
                raise ValueError("Введите число")
        return values

    def _show_rows(self, card, specs):
        """specs: (ключ, подпись, значение, важное?, суффикс)"""
        shown = set()
        for spec in specs:
            key, title, value, strong = spec[:4]
            suffix = spec[4] if len(spec) > 4 else "₽"
            row, label, field = card["results"][key]
            label.configure(text=title)
            field.configure(
                text=expressions.format_number(value) + ((" " + suffix) if suffix else ""),
                fg=COLORS["accent"] if strong else COLORS["ink"],
                font=self.mono_font if not strong else self.heading_font,
            )
            if not row.winfo_ismapped():
                row.pack(fill="x", pady=1)
            shown.add(key)
        for key, (row, label, field) in card["results"].items():
            if key not in shown and row.winfo_ismapped():
                row.pack_forget()

    def _update_vat(self):
        card = self.vat_inputs
        try:
            amount, rate = self._read_money(card, ["Сумма, ₽", "Ставка, %"])
            data = finance.vat(amount, rate, card["state"]["mode"])
        except ValueError as error:
            self._show_error_row(card, str(error))
            return
        self._show_rows(card, [
            ("net", "Без НДС", data["net"], False),
            ("tax", "НДС", data["tax"], False),
            ("total", "С НДС", data["total"], True),
        ])

    def _update_discount(self):
        card = self.discount_inputs
        try:
            price, percent = self._read_money(card, ["Цена, ₽", "Скидка, %"])
            data = finance.discount(price, percent)
        except ValueError as error:
            self._show_error_row(card, str(error))
            return
        self._show_rows(card, [
            ("saved", "Экономия", data["saved"], False),
            ("final", "К оплате", data["final"], True),
        ])

    def _update_deposit(self):
        card = self.deposit_inputs
        period_map = {
            "ежемесячно": 12,
            "ежеквартально": 4,
            "раз в год": 1,
            "каждый день": 365,
            "без капитализации": 0,
        }
        try:
            amount, rate, years = self._read_money(card, ["Сумма, ₽", "Ставка, % год.", "Срок, лет"])
            period = period_map.get(card["state"]["period"].get(), 12)
            data = finance.deposit(amount, rate, years, period)
        except ValueError as error:
            self._show_error_row(card, str(error))
            return
        self._show_rows(card, [
            ("income", "Доход", data["income"], False),
            ("effective", "Эффективная ставка", data["effective_percent"], False, "%"),
            ("total", "В конце срока", data["total"], True),
        ])

    def _update_loan(self):
        card = self.loan_inputs
        try:
            amount, rate, months = self._read_money(card, ["Сумма, ₽", "Ставка, % год.", "Срок, мес."])
            data = finance.loan(amount, rate, months)
        except ValueError as error:
            self._show_error_row(card, str(error))
            return
        self._show_rows(card, [
            ("payment", "Платёж в месяц", data["payment"], False),
            ("overpay", "Переплата", data["overpay"], False),
            ("total", "Всего банку", data["total"], True),
        ])

    def _show_error_row(self, card, message):
        for key, (row, label, field) in card["results"].items():
            row.pack_forget()
        first = next(iter(card["results"].values()))
        row, label, field = first
        label.configure(text="Проверьте числа")
        field.configure(text=message, fg=COLORS["danger"], font=self.small_font)
        row.pack(fill="x")

    # ------------------------------------------------------------- единицы

    def _build_units_tab(self, parent):
        wrapper = tk.Frame(parent, bg=COLORS["panel"])
        wrapper.pack(fill="both", expand=True, padx=14, pady=14)

        top = tk.Frame(wrapper, bg=COLORS["panel"])
        top.pack(fill="x", pady=(0, 12))

        category_label = tk.Label(
            top, text="Категория", font=self.small_font, bg=COLORS["panel"], fg=COLORS["ink_faint"]
        )
        category_label.pack(side="left", padx=(0, 8))

        self.category_var = tk.StringVar(value=units.CATEGORIES["length"][0])
        self.category_box = ttk.Combobox(
            top,
            textvariable=self.category_var,
            values=[title for title, _ in units.CATEGORIES.values()],
            state="readonly",
            width=18,
            font=self.ui_font,
        )
        self.category_box.pack(side="left")
        self.category_box.bind("<<ComboboxSelected>>", lambda event: self._load_units())

        row = tk.Frame(wrapper, bg=COLORS["panel"])
        row.pack(fill="x")

        from_column = tk.Frame(row, bg=COLORS["panel"])
        from_column.pack(side="left", fill="x", expand=True)

        to_column = tk.Frame(row, bg=COLORS["panel"])
        to_column.pack(side="right", fill="x", expand=True)

        swap_column = tk.Frame(row, bg=COLORS["panel"])
        swap_column.pack(side="left", padx=10)

        from_title = tk.Label(
            from_column, text="Из", font=self.small_font, bg=COLORS["panel"], fg=COLORS["ink_faint"]
        )
        from_title.pack(anchor="w")

        self.unit_from_var = tk.StringVar()
        self.unit_from_box = ttk.Combobox(
            from_column, textvariable=self.unit_from_var, state="readonly", width=24, font=self.ui_font
        )
        self.unit_from_box.pack(fill="x", pady=(2, 6))
        self.unit_from_box.bind("<<ComboboxSelected>>", lambda event: self._update_units())

        self.unit_value_var = tk.StringVar(value="1")
        self.unit_value_entry = tk.Entry(
            from_column,
            textvariable=self.unit_value_var,
            font=self.display_font,
            bg=COLORS["key"],
            fg=COLORS["ink"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["line"],
            justify="right",
        )
        self.unit_value_entry.pack(fill="x", ipady=6)
        self.unit_value_var.trace_add("write", lambda *_: self._update_units())

        swap = self._flat_button(swap_column, "⇄", self._swap_units, width=3)
        swap.pack(pady=(40, 0))

        to_title = tk.Label(
            to_column, text="В", font=self.small_font, bg=COLORS["panel"], fg=COLORS["ink_faint"]
        )
        to_title.pack(anchor="w")

        self.unit_to_var = tk.StringVar()
        self.unit_to_box = ttk.Combobox(
            to_column, textvariable=self.unit_to_var, state="readonly", width=24, font=self.ui_font
        )
        self.unit_to_box.pack(fill="x", pady=(2, 6))
        self.unit_to_box.bind("<<ComboboxSelected>>", lambda event: self._update_units())

        self.unit_result_label = tk.Label(
            to_column,
            text="—",
            font=self.display_font,
            bg=COLORS["display"],
            fg=COLORS["ink"],
            anchor="e",
            padx=10,
            pady=6,
            highlightthickness=1,
            highlightbackground=COLORS["line"],
        )
        self.unit_result_label.pack(fill="x")

        note = tk.Label(
            wrapper,
            text="1 КБ = 1024 байта, галлон и пинта — американские, баррель — нефтяной.",
            font=self.small_font,
            bg=COLORS["panel"],
            fg=COLORS["ink_faint"],
            anchor="w",
        )
        note.pack(fill="x", pady=(14, 0))

        self._unit_cache = {}
        self._load_units(initial=True)

    def _load_units(self, initial=False):
        title = self.category_var.get()
        category = next(code for code, (name, _) in units.CATEGORIES.items() if name == title)
        self._unit_category = category

        items = units.unit_list(category)
        labels = [label for _, label in items]
        self._unit_cache = dict(items)

        self.unit_from_box.configure(values=labels)
        self.unit_to_box.configure(values=labels)

        # при первом открытии категории подставляем удобную пару,
        # при переключении категорий сохраняем выбор, если единицы входят в новую
        current_from = self.unit_from_var.get()
        current_to = self.unit_to_var.get()
        defaults = {"length": ("метр", "километр")}.get(category)

        if not initial and current_from in labels and current_to in labels:
            self.unit_from_var.set(current_from)
            self.unit_to_var.set(current_to)
        elif defaults:
            self.unit_from_var.set(defaults[0])
            self.unit_to_var.set(defaults[1])
        else:
            self.unit_from_var.set(labels[0])
            self.unit_to_var.set(labels[1] if len(labels) > 1 else labels[0])

        self._update_units()

    def _unit_code(self, label):
        for code, title in self._unit_cache.items():
            if title == label:
                return code
        return None

    def _swap_units(self):
        from_label = self.unit_from_var.get()
        self.unit_from_var.set(self.unit_to_var.get())
        self.unit_to_var.set(from_label)
        self._update_units()

    def _update_units(self):
        try:
            value = parse_user_number(self.unit_value_var.get())
        except ValueError:
            self.unit_result_label.configure(text="введите число", fg=COLORS["danger"])
            return

        from_code = self._unit_code(self.unit_from_var.get())
        to_code = self._unit_code(self.unit_to_var.get())
        if not from_code or not to_code:
            return

        try:
            result = units.convert(self._unit_category, from_code, to_code, value)
        except ValueError as error:
            self.unit_result_label.configure(text=str(error), fg=COLORS["danger"])
            return

        self.unit_result_label.configure(
            text=expressions.format_number(result, digits=12), fg=COLORS["ink"]
        )

    # ------------------------------------------------------------- вычисления

    def _press(self, action):
        # кнопки не забирают клавиатурный фокус у поля ввода,
        # иначе Enter и ↑ перестанут работать после первого нажатия мышью
        self.expression.focus_set()

        if action == "equals":
            self._calculate()
        elif action == "clear":
            self.expr_var.set("")
            self.after_result = False
            self.expression.focus_set()
        elif action == "back":
            self._backspace()
        elif action == "sign":
            self._toggle_sign()
        elif action == "recip":
            self._wrap("1/(%s)", "Сначала введите выражение")
        elif action == "abs-wrap":
            self._wrap("abs(%s)", "Сначала введите выражение")
        elif action == "÷":
            self._insert("/")
        elif action == "×":
            self._insert("*")
        elif action == "−":
            self._insert("-")
        elif action == "ans":
            self._insert("ans")
        elif action in ("sin(", "cos(", "tan(") and self.inverse:
            self._insert("a" + action)
        else:
            self._insert(action)

    def _selection(self):
        """Начало и конец выделения в поле выражения; (курсор, курсор), если пусто."""
        if self.expression.selection_present():
            return self.expression.index("sel.first"), self.expression.index("sel.last")
        cursor = self.expression.index("insert")
        return cursor, cursor

    def _insert(self, text):
        if self.after_result and (text[0].isdigit() or text[0].isalpha() or text[0] == "."):
            self.expr_var.set("")
            self.expression.icursor(0)
        self.after_result = False

        start, end = self._selection()
        current = self.expr_var.get()
        self.expr_var.set(current[:start] + text + current[end:])
        self.expression.icursor(start + len(text))
        self.expression.focus_set()

    def _backspace(self):
        start, end = self._selection()
        if start == end:
            if start == 0:
                return
            start -= 1

        current = self.expr_var.get()
        self.expr_var.set(current[:start] + current[end:])
        self.expression.icursor(start)
        self.expression.focus_set()

    def _toggle_sign(self):
        text = self.expr_var.get().strip()
        if not text:
            self._insert("-")
            return

        try:
            float(text.replace(",", "."))
            self.expr_var.set(text[1:] if text.startswith("-") else "-" + text)
        except ValueError:
            self.expr_var.set("-(" + text + ")")

        self.expression.icursor("end")
        self.expression.focus_set()

    def _wrap(self, pattern, empty_message):
        text = self.expr_var.get().strip()
        if not text:
            self._flash(empty_message)
            return
        self.expr_var.set(pattern % text)
        self.after_result = False
        self.expression.icursor("end")
        self.expression.focus_set()

    def _calculate(self):
        text = self.expr_var.get().strip()
        if not text:
            return

        try:
            value = expressions.evaluate(text, degrees=self.degrees, ans=self.last_answer)
        except expressions.CalcError as error:
            self.preview_label.configure(text=str(error), fg=COLORS["danger"])
            self.expression.focus_set()
            return
        except Exception as error:
            self.preview_label.configure(text="Не получается посчитать: %s" % error, fg=COLORS["danger"])
            return

        if not self.history or self.history[0][0] != text or abs(self.history[0][1] - value) > 1e-12:
            self.history.insert(0, (text, value))
            del self.history[HISTORY_LIMIT:]
            self._refresh_history()

        self.last_answer = value
        self.after_result = True
        self.expr_var.set(expressions.to_input(value))
        self.expression.icursor("end")
        self.expression.focus_set()
        self.preview_label.configure(
            text="= " + expressions.format_number(value), fg=COLORS["ink_soft"]
        )

    def _schedule_preview(self):
        if self.preview_job is not None:
            self.root.after_cancel(self.preview_job)
        self.preview_job = self.root.after(120, self._update_preview)

    def _update_preview(self):
        self.preview_job = None
        text = self.expr_var.get().strip()

        if not text:
            self.preview_label.configure(text="0", fg=COLORS["ink_soft"])
            return

        if text.replace(",", ".").replace(".", "", 1).lstrip("-+").isdigit():
            try:
                self.preview_label.configure(
                    text=expressions.format_number(float(text.replace(",", "."))), fg=COLORS["ink_soft"]
                )
            except ValueError:
                pass
            return

        try:
            value = expressions.evaluate(text, degrees=self.degrees, ans=self.last_answer)
            self.preview_label.configure(
                text="= " + expressions.format_number(value), fg=COLORS["ink_soft"]
            )
        except expressions.CalcError as error:
            self.preview_label.configure(text=str(error), fg=COLORS["danger"])
        except Exception:
            self.preview_label.configure(text="Не получается посчитать", fg=COLORS["danger"])

    # ------------------------------------------------------------- память и буфер

    def _toggle_angle(self):
        self.degrees = not self.degrees
        self.angle_btn.configure(
            text="DEG" if self.degrees else "RAD",
            fg=COLORS["accent"] if not self.degrees else COLORS["ink_soft"],
        )
        self._flash("Градусы" if self.degrees else "Радианы")
        self._update_preview()

    def _toggle_inverse(self):
        self.inverse = not self.inverse
        self.inv_btn.configure(fg=COLORS["accent"] if self.inverse else COLORS["ink_soft"])

        for button in self.trig_buttons:
            label = button.cget("text")
            if self.inverse:
                button.configure(text="a" + label)
            else:
                button.configure(text=label.lstrip("a") if label.startswith("a") else label)

        self._flash("Обратные функции: asin, acos, atan" if self.inverse else "Прямые функции")
        self._update_preview()

    def _memory_line(self):
        return "M = " + expressions.format_compact(self.memory)

    def _memory_clear(self):
        self.memory = 0.0
        self.memory_on = False
        self.memory_label.configure(text="")
        self._flash("Память очищена")

    def _memory_recall(self):
        if not self.memory_on:
            self._flash("Память пуста")
            return
        self._insert(expressions.to_input(self.memory))

    def _current_value(self):
        text = self.expr_var.get().strip()
        if not text:
            return 0.0
        try:
            return expressions.evaluate(text, degrees=self.degrees, ans=self.last_answer)
        except expressions.CalcError:
            return None

    def _memory_add(self):
        value = self._current_value()
        if value is None:
            self._flash("Сначала исправьте выражение")
            return
        self.memory += value
        self.memory_on = True
        self.memory_label.configure(text=self._memory_line())
        self._flash("Добавлено в память")

    def _memory_sub(self):
        value = self._current_value()
        if value is None:
            self._flash("Сначала исправьте выражение")
            return
        self.memory -= value
        self.memory_on = True
        self.memory_label.configure(text=self._memory_line())
        self._flash("Вычтено из памяти")

    def _copy_result(self):
        text = self.expr_var.get().strip()
        if not text:
            self._flash("Нечего копировать")
            return

        try:
            value = expressions.evaluate(text, degrees=self.degrees, ans=self.last_answer)
            to_copy = expressions.to_input(value)
        except expressions.CalcError:
            to_copy = text

        self.root.clipboard_clear()
        self.root.clipboard_append(to_copy)
        self._flash("Скопировано")

    # ------------------------------------------------------------- мелочи

    def _flash(self, message, timeout=1800):
        self.flash_label.configure(text=message)
        self.root.after(timeout, lambda: self.flash_label.configure(text=""))

    def _tooltip(self, widget, text):
        def show(event):
            tip = tk.Toplevel(widget)
            tip.wm_overrideredirect(True)
            tip.wm_geometry("+%d+%d" % (event.x_root + 12, event.y_root + 8))
            label = tk.Label(
                tip, text=text, font=self.small_font, bg=COLORS["ink"], fg="#fff7ef", padx=6, pady=2
            )
            label.pack()
            widget._tip = tip

        def hide(event):
            tip = getattr(widget, "_tip", None)
            if tip is not None:
                tip.destroy()
                widget._tip = None

        widget.bind("<Enter>", show, add="+")
        widget.bind("<Leave>", hide, add="+")

    def _show_help(self):
        messagebox.showinfo(
            "Как писать выражения",
            "Обычная запись: 2 + 2 * 2, скобки, степень через ^, факториал !, проценты %.\n"
            "Углы переключаются кнопкой DEG/RAD.\n\n"
            "Функции: sin cos tan asin acos atan sinh cosh tanh asinh acosh atanh,\n"
            "sqrt cbrt abs exp ln lg log log2, round floor ceil sign fact,\n"
            "gcd lcm min max avg comb perm root.\n\n"
            "Константы: pi, e, tau, phi. Прошлый результат — ans.\n"
            "Несколько аргументов разделяются точкой с запятой: log(8; 2), root(27; 3).\n\n"
            "Неявное умножение работает: 2pi, 3(4+5).\n"
            "Проценты по-человечески: 200 + 10% = 220.",
        )

    def _show_about(self):
        messagebox.showinfo(
            "О программе",
            "%s %s\n\nИнженерный калькулятор на Python и Tkinter.\n"
            "Считает выражения, геометрические формулы, деньги и единицы.\n"
            "Только стандартная библиотека — ничего доустанавливать не нужно." % (APP_TITLE, APP_VERSION),
        )

    def _bind_keys(self):
        self.expression.bind("<Return>", lambda event: self._calculate())
        self.expression.bind("<KP_Enter>", lambda event: self._calculate())
        self.expression.bind("<Escape>", lambda event: self.expr_var.set(""))
        self.expression.bind("<Up>", lambda event: self._history_up())
        self.expression.bind("<Down>", lambda event: self.expr_var.set(""))

    def _history_up(self):
        if not self.history:
            return
        self.expr_var.set(self.history[0][0])
        self.after_result = False
        self.expression.icursor("end")
        self.expression.focus_set()


def main():
    root = tk.Tk()
    app = CalculatorApp(root)
    root.geometry("980x700")

    # на небольших экранах окно не должно вылезать за пределы монитора
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    width = min(980, screen_width - 40)
    height = min(700, screen_height - 80)
    root.geometry(
        "%dx%d+%d+%d"
        % (
            width,
            height,
            max(0, (screen_width - width) // 2),
            max(0, (screen_height - height) // 3),
        )
    )

    root.mainloop()


if __name__ == "__main__":
    main()
