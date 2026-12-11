"""
Проверка интерфейса без дисплея.

Настоящий Tkinter требует экран, поэтому здесь подменены только виджеты:
расчёты и логика окна — настоящие. Это ловит ошибки вида «не тот метод
виджета», «забыл переменную», «клавиша вызывает не ту функцию».
"""

import os
import sys
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


# ------------------------------------------------------------ заглушки tkinter

class FakeVar:
    def __init__(self, master=None, value="", **kwargs):
        self._value = value
        self._traces = []

    def get(self):
        return self._value

    def set(self, value):
        self._value = value
        for callback in self._traces:
            callback()

    def trace_add(self, mode, callback):
        self._traces.append(callback)


class FakeWidget:
    def __init__(self, master=None, **kwargs):
        self.master = master
        self.options = dict(kwargs)
        self.children = []
        self._text = kwargs.get("text", "")
        self._cursor = 0
        self._selection = (0, 0)
        self.clipboard = ""
        if master is not None and hasattr(master, "children"):
            master.children.append(self)

    # --- геометрия
    def pack(self, **kwargs):
        self._packed = kwargs
        return self

    def pack_forget(self):
        self._packed = None

    def grid(self, **kwargs):
        self._grid = kwargs
        return self

    def pack_propagate(self, flag):
        pass

    def rowconfigure(self, index, weight=0):
        pass

    def columnconfigure(self, index, weight=0):
        pass

    def winfo_children(self):
        return list(self.children)

    def winfo_ismapped(self):
        return True

    def winfo_screenwidth(self):
        return 1920

    def winfo_screenheight(self):
        return 1080

    def bind(self, sequence, func=None, add=None):
        self._bindings = getattr(self, "_bindings", {})
        self._bindings[sequence] = func

    def bind_all(self, sequence, func=None, add=None):
        pass

    def configure(self, **kwargs):
        if "text" in kwargs:
            self._text = kwargs["text"]
        self.options.update(kwargs)

    def config(self, **kwargs):
        self.configure(**kwargs)

    def cget(self, key):
        if key == "text":
            return self._text
        return self.options.get(key, "")

    def focus_set(self):
        pass

    def destroy(self):
        pass

    def after(self, delay, callback=None):
        if callback is not None:
            return "job"
        return "job"

    def after_cancel(self, job):
        pass

    def title(self, value=None):
        pass

    def geometry(self, value=None):
        pass

    def minsize(self, width, height):
        pass

    def mainloop(self):
        pass

    def wait_visibility(self, window=None):
        pass

    def wm_overrideredirect(self, flag):
        pass

    def wm_geometry(self, value):
        pass


class FakeEntry(FakeWidget):
    def __init__(self, master=None, textvariable=None, **kwargs):
        super().__init__(master, **kwargs)
        self.variable = textvariable
        self._cursor = 0
        self._selection = (0, 0)

    def _get_text(self):
        return self.variable.get() if self.variable else self._text

    def get(self):
        return self._get_text()

    def insert(self, index, text):
        current = self._get_text()
        position = len(current) if index == "end" else index
        if self.variable is not None:
            self.variable.set(current[:position] + text + current[position:])
        else:
            self._text = current[:position] + text + current[position:]

    def icursor(self, index):
        if index == "end":
            self._cursor = len(self.get())
        elif index == "insert":
            pass
        else:
            self._cursor = int(index)

    def index(self, value):
        if value == "insert":
            return self._cursor
        if value == "end":
            return len(self.get())
        if value == "sel.first":
            if not self.selection_present():
                raise _tcl_error("no selection")
            return self._selection[0]
        if value == "sel.last":
            if not self.selection_present():
                raise _tcl_error("no selection")
            return self._selection[1]
        return int(value)

    def select_range(self, start, end):
        self._selection = (start, end)

    def selection_present(self):
        return self._selection[0] != self._selection[1]

    def focus_set(self):
        pass


_tcl_error = type("TclError", (Exception,), {})


class FakeListbox(FakeWidget):
    def __init__(self, master=None, **kwargs):
        super().__init__(master, **kwargs)
        self.items = []
        self.selection = ()

    def insert(self, index, value):
        self.items.append(value)

    def delete(self, first, last=None):
        self.items.clear()

    def curselection(self):
        return self.selection

    def yview(self, *args):
        pass

    def yview_scroll(self, *args):
        pass

    def configure(self, **kwargs):
        super().configure(**kwargs)


class FakeCanvas(FakeWidget):
    def create_window(self, *args, **kwargs):
        return 1

    def itemconfigure(self, tag, **kwargs):
        pass

    def configure(self, **kwargs):
        pass

    def bbox(self, tag):
        return (0, 0, 100, 100)

    def yview(self, *args):
        pass

    def yview_scroll(self, amount, unit):
        pass

    def pack(self, **kwargs):
        return self


class FakeCombobox(FakeEntry):
    def configure(self, **kwargs):
        super().configure(**kwargs)


# tk.Entry создаёт StringVar внутри, а наши тесты устанавливают значение
# через .variable — пусть заглушка сама создаёт переменную
_orig_entry_init = FakeEntry.__init__


def _entry_init(self, master=None, textvariable=None, **kwargs):
    if textvariable is None:
        textvariable = FakeVar()
    _orig_entry_init(self, master, textvariable=textvariable, **kwargs)


FakeEntry.__init__ = _entry_init


class FakeScrollbar(FakeWidget):
    def set(self, *args):
        pass

    def configure(self, **kwargs):
        pass


class FakeToplevel(FakeWidget):
    pass


class FakeFont:
    def __init__(self, *args, **kwargs):
        self.options = kwargs

    def families(self):
        return ("DejaVu Sans", "DejaVu Sans Mono", "TkDefaultFont", "TkFixedFont")


class FakeStyle:
    def theme_use(self, name):
        pass

    def configure(self, *args, **kwargs):
        pass

    def map(self, *args, **kwargs):
        pass


class FakeMenu(FakeWidget):
    def add_cascade(self, **kwargs):
        pass

    def add_command(self, **kwargs):
        pass

    def add_separator(self):
        pass


class FakeRoot(FakeWidget):
    def __init__(self):
        super().__init__()
        self.clipboard_text = ""
        self._menu = None

    def clipboard_clear(self):
        self.clipboard_text = ""

    def clipboard_append(self, text):
        self.clipboard_text += text

    def configure(self, **kwargs):
        if "menu" in kwargs:
            self._menu = kwargs["menu"]

    def bind(self, sequence, func=None, add=None):
        pass


def install_fake_tk():
    """Подменяет tkinter до импорта main."""
    tk = types.ModuleType("tkinter")
    ttk = types.ModuleType("tkinter.ttk")
    font_module = types.ModuleType("tkinter.font")
    messagebox = types.ModuleType("tkinter.messagebox")

    tk.Tk = FakeRoot
    tk.Toplevel = FakeToplevel
    tk.Frame = FakeWidget
    tk.Label = FakeWidget
    tk.Button = FakeWidget
    tk.Entry = FakeEntry
    tk.Listbox = FakeListbox
    tk.Canvas = FakeCanvas
    tk.Scrollbar = FakeScrollbar
    tk.Menu = FakeMenu
    tk.StringVar = FakeVar
    tk.TclError = type("TclError", (Exception,), {})
    tk.BOTH = "both"
    tk.LEFT = "left"
    tk.RIGHT = "right"
    tk.TOP = "top"
    tk.X = "x"
    tk.Y = "y"
    tk.END = "end"

    class FakeNotebook(FakeWidget):
        def add(self, child, text=""):
            self.children.append(child)

    ttk.Notebook = FakeNotebook
    ttk.Combobox = FakeCombobox
    ttk.Style = FakeStyle

    font_module.Font = FakeFont
    font_module.families = lambda: ("DejaVu Sans", "DejaVu Sans Mono")

    messagebox.showinfo = lambda *args, **kwargs: None
    messagebox.showerror = lambda *args, **kwargs: None

    tk.font = font_module
    tk.ttk = ttk
    tk.messagebox = messagebox

    sys.modules["tkinter"] = tk
    sys.modules["tkinter.ttk"] = ttk
    sys.modules["tkinter.font"] = font_module
    sys.modules["tkinter.messagebox"] = messagebox


install_fake_tk()

import main  # noqa: E402  (импорт после подмены tkinter)


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.root = FakeRoot()
        self.app = main.CalculatorApp(self.root)

    # --- вычисления

    def test_typing_and_equals(self):
        self.app.expr_var.set("2+2*2")
        self.app._calculate()
        self.assertEqual(self.app.expr_var.get(), "6")
        self.assertEqual(self.app.last_answer, 6)
        self.assertEqual(self.app.history[0][0], "2+2*2")

    def test_preview(self):
        self.app.expr_var.set("10/4")
        self.app._update_preview()
        self.assertIn("2,5", self.app.preview_label.cget("text"))

    def test_preview_error_is_readable(self):
        self.app.expr_var.set("5/0")
        self.app._update_preview()
        self.assertIn("ноль", self.app.preview_label.cget("text"))

    def test_keypad_insert(self):
        self.app._press("7")
        self.app._press("+")
        self.app._press("3")
        self.app._press("equals")
        self.assertEqual(self.app.expr_var.get(), "10")

    def test_after_result_digit_starts_new(self):
        self.app.expr_var.set("2+2")
        self.app._calculate()
        self.app._press("7")
        self.assertEqual(self.app.expr_var.get(), "7")

    def test_after_result_operator_continues(self):
        self.app.expr_var.set("2+2")
        self.app._calculate()
        self.app._press("×")
        self.app._press("3")
        self.app._press("equals")
        self.assertEqual(self.app.expr_var.get(), "12")

    def test_minus_result_survives_multiplication(self):
        self.app.expr_var.set("2-5")
        self.app._calculate()
        self.assertEqual(self.app.expr_var.get(), "-3")
        self.app._press("×")
        self.app._press("2")
        self.app._press("equals")
        self.assertEqual(self.app.expr_var.get(), "-6")

    # --- клавиши

    def test_sign_toggle(self):
        self.app.expr_var.set("5")
        self.app._toggle_sign()
        self.assertEqual(self.app.expr_var.get(), "-5")
        self.app._toggle_sign()
        self.assertEqual(self.app.expr_var.get(), "5")

    def test_sign_on_expression(self):
        self.app.expr_var.set("2+3")
        self.app._toggle_sign()
        self.assertEqual(self.app.expr_var.get(), "-(2+3)")

    def test_wrap_reciprocal(self):
        self.app.expr_var.set("4")
        self.app._wrap("1/(%s)", "пусто")
        self.assertEqual(self.app.expr_var.get(), "1/(4)")
        self.app._calculate()
        self.assertEqual(self.app.last_answer, 0.25)

    def test_backspace(self):
        self.app.expr_var.set("123")
        self.app.expression.icursor(2)
        self.app._backspace()
        self.assertEqual(self.app.expr_var.get(), "13")

    def test_escape_clears(self):
        self.app.expr_var.set("123")
        binding = self.app.expression._bindings["<Escape>"]
        binding(None)
        self.assertEqual(self.app.expr_var.get(), "")

    # --- проценты и функции через кнопки

    def test_percent_key(self):
        self.app.expr_var.set("1500")
        self.app.expression.icursor("end")
        self.app._press("%")
        self.app._calculate()
        self.assertEqual(self.app.last_answer, 15)

    def test_inverse_switch(self):
        self.app._toggle_inverse()
        sin_button = None
        for button in self.app.trig_buttons:
            if button.cget("text") in ("asin",):
                sin_button = button
        self.assertIsNotNone(sin_button)

        self.app.expr_var.set("")
        self.app._press("sin(")
        self.assertTrue(self.app.expr_var.get().startswith("asin("))

        self.app._toggle_inverse()
        for button in self.app.trig_buttons:
            self.assertFalse(button.cget("text").startswith("a"))

    def test_angle_switch(self):
        self.app._toggle_angle()
        self.assertFalse(self.app.degrees)
        self.assertEqual(self.app.angle_btn.cget("text"), "RAD")
        self.app._toggle_angle()
        self.assertEqual(self.app.angle_btn.cget("text"), "DEG")

    # --- память

    def test_memory_flow(self):
        self.app.expr_var.set("15")
        self.app._memory_add()
        self.assertTrue(self.app.memory_on)
        self.assertEqual(self.app.memory, 15)

        self.app._memory_sub()
        self.assertEqual(self.app.memory, 0)

        self.app._memory_clear()
        self.assertFalse(self.app.memory_on)

    def test_memory_recall_requires_value(self):
        self.app.expr_var.set("")
        self.app._memory_recall()
        self.assertEqual(self.app.expr_var.get(), "")

    # --- история

    def test_history_limit_and_reuse(self):
        for value in range(5):
            self.app.expr_var.set("%d+1" % value)
            self.app._calculate()
        self.assertEqual(len(self.app.history), 5)

        self.app.history_box.selection = (0,)
        self.app._use_history()
        self.assertEqual(self.app.expr_var.get(), "4+1")

        self.app._clear_history()
        self.assertEqual(self.app.history, [])

    def test_duplicate_not_stored(self):
        self.app.expr_var.set("2+2")
        self.app._calculate()
        self.app.expr_var.set("2+2")
        self.app._calculate()
        self.assertEqual(len(self.app.history), 1)

    # --- деньги

    def test_vat_cards(self):
        self.assertIn("200", self.app.vat_inputs["results"]["tax"][2].cget("text"))
        self.assertIn("1 200", self.app.vat_inputs["results"]["total"][2].cget("text"))

    def test_vat_extract(self):
        self.app.vat_inputs["entries"]["Сумма, ₽"].variable.set("1200")
        # кнопка режима: переключаем вручную
        self.app.vat_inputs["state"]["mode"] = "extract"
        self.app._update_vat()
        self.assertIn("200", self.app.vat_inputs["results"]["tax"][2].cget("text"))
        self.assertIn("1 000", self.app.vat_inputs["results"]["net"][2].cget("text"))

    def test_discount_card(self):
        self.assertIn("2 125", self.app.discount_inputs["results"]["final"][2].cget("text"))

    def test_deposit_card(self):
        text = self.app.deposit_inputs["results"]["total"][2].cget("text")
        self.assertIn("112 682,5", text)

    def test_loan_card(self):
        text = self.app.loan_inputs["results"]["payment"][2].cget("text")
        self.assertIn("17 578,52", text)

    def test_money_bad_input_shows_message(self):
        self.app.loan_inputs["entries"]["Ставка, % год."].variable.set("abc")
        self.app._update_loan()
        texts = [value.cget("text") for _, _, value in self.app.loan_inputs["results"].values()]
        self.assertTrue(any("Проверьте" in t or "число" in t for t in texts), texts)

    # --- единицы

    def test_units_default(self):
        self.assertEqual(self.app.unit_value_var.get(), "1")
        self.assertIn("0,001", self.app.unit_result_label.cget("text"))

    def test_units_conversion_and_swap(self):
        self.app.unit_value_var.set("2500")
        self.assertIn("2,5", self.app.unit_result_label.cget("text"))
        self.app._swap_units()
        self.assertIn("2 500 000", self.app.unit_result_label.cget("text"))

    def test_units_temperature(self):
        self.app.category_var.set("Температура")
        self.app._load_units()
        self.app.unit_from_var.set("°C")
        self.app.unit_to_var.set("°F")
        self.app.unit_value_var.set("100")
        self.assertIn("212", self.app.unit_result_label.cget("text"))

    def test_units_bad_value(self):
        self.app.unit_value_var.set("abc")
        self.assertIn("число", self.app.unit_result_label.cget("text"))

    # --- копирование

    def test_copy_result(self):
        self.app.expr_var.set("2+2")
        self.app._copy_result()
        self.assertEqual(self.root.clipboard_text, "4")

    def test_copy_expression_as_is_when_not_solved(self):
        self.app.expr_var.set("2+")
        self.app._copy_result()
        self.assertEqual(self.root.clipboard_text, "2+")

    # --- служебное

    def test_history_up(self):
        self.app.expr_var.set("7*6")
        self.app._calculate()
        self.app.expr_var.set("")
        self.app._history_up()
        self.assertEqual(self.app.expr_var.get(), "7*6")

    def test_help_and_about_open(self):
        self.app._show_help()
        self.app._show_about()

    def test_all_formulas_have_runner(self):
        self.assertTrue(main.geometry.FORMULAS)


if __name__ == "__main__":
    unittest.main()
