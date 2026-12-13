"""Команда з кореня набору — python -B -m unittest discover -s demo"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from check import CASES, DATA, check, money


class DemoTests(unittest.TestCase):
    def test_examples(self):
        for case, expected, phrase in (
            ("mismatch", 1, "на 180,00 грн більша"),
            ("match", 0, "Поля збігаються"),
            ("missing", 2, "act.json — файл відсутній"),
        ):
            with self.subTest(case=case):
                code, lines = check(DATA / CASES[case])
                self.assertEqual(code, expected)
                self.assertTrue(any(phrase in line for line in lines))

    def test_other_inputs(self):
        # Змінюємо лише тимчасову копію зразка.
        for name, field, value, expected, phrase in (
            ("act", "підписано", False, 2, "бракує підпису"),
            ("act", "підписано", "так", 2, "true або false"),
            ("invoice", "послуга", "переклад", 1, "інша послуга"),
            ("invoice", "сума_коп", 734999, 1, "на 0,01 грн менша"),
            ("invoice", "сума_коп", 1.2, 2, "додатне ціле число"),
            ("invoice", "сума_коп", True, 2, "додатне ціле число"),
            ("invoice", "сума_коп", None, 2, "відсутнє поле"),
            ("contract", "§ 3", None, 2, "відсутнє поле"),
        ):
            with self.subTest(field=field, value=value), tempfile.TemporaryDirectory() as tmp:
                folder = shutil.copytree(DATA / CASES["match"], Path(tmp) / "sample")
                path = folder / f"{name}.json"
                obj = json.loads(path.read_text(encoding="utf-8"))
                if value is None:
                    del obj[field]
                else:
                    obj[field] = value
                path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
                code, lines = check(folder)
                self.assertEqual(code, expected)
                self.assertTrue(any(phrase in line for line in lines))

    def test_money(self):
        self.assertEqual(money(735005), "7 350,05 грн")


if __name__ == "__main__":
    unittest.main()
