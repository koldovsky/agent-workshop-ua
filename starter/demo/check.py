"""Звірка трьох вигаданих документів за умовами одного навчального договору."""
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
CASES = {"mismatch": "a", "match": "b", "missing": "c"}
STATUS = ("Поля збігаються", "Є розбіжність", "Недостатньо даних для звірки")


def money(kopecks):
    whole, fraction = divmod(kopecks, 100)
    return f"{whole:_},{fraction:02} грн".replace("_", " ")


def read_document(path):
    doc = json.loads(path.read_text(encoding="utf-8-sig"))
    if path.name == "contract.json":
        if doc["§ 3"]["потрібен_підписаний_акт"] is not True:
            raise ValueError("§ 3 виходить за межі навчального правила")
        doc = doc["§ 2"]

    service, price = doc["послуга"], doc["сума_коп"]
    if not isinstance(service, str) or not service.strip():
        raise ValueError("поле «послуга» має містити назву")
    if type(price) is not int or price <= 0:
        raise ValueError("поле «сума_коп» має містити додатне ціле число")
    if path.name == "act.json" and type(doc["підписано"]) is not bool:
        raise ValueError("поле «підписано» має містити true або false")
    return doc


def check(folder):
    docs, lines, gaps, differences = {}, [], [], []
    for name in ("contract.json", "act.json", "invoice.json"):
        try:
            doc = read_document(folder / name)
        except FileNotFoundError:
            gaps.append(f"{name} — файл відсутній")
        except KeyError as error:
            gaps.append(f"{name} — відсутнє поле {error}")
        except (OSError, TypeError, UnicodeError, json.JSONDecodeError):
            gaps.append(f"{name} — перевірте доступ, кодування та структуру JSON")
        except ValueError as error:
            gaps.append(f"{name} — {error}")
        else:
            docs[name] = doc
            suffix = ""
            if name == "contract.json":
                suffix = " (§ 2). За § 3 потрібен підписаний акт"
            if name == "act.json":
                suffix = " · підписано" if doc["підписано"] else " · без підпису"
                if not doc["підписано"]:
                    gaps.append("act.json — за § 3 бракує підпису на акті")
            lines.append(f"{name} — {doc['послуга']}, {money(doc['сума_коп'])}{suffix}")

    if "contract.json" in docs:
        contract = docs["contract.json"]
        for name in ("act.json", "invoice.json"):
            if name not in docs:
                continue
            if docs[name]["послуга"] != contract["послуга"]:
                differences.append(f"{name} — інша послуга, ніж у § 2")
            delta = docs[name]["сума_коп"] - contract["сума_коп"]
            if delta:
                direction = "більша" if delta > 0 else "менша"
                differences.append(f"{name} — сума на {money(abs(delta))} {direction}, ніж у § 2")

    code = 2 if gaps else 1 if differences else 0
    return code, [STATUS[code], *lines, *differences, *gaps]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    case = sys.argv[1] if len(sys.argv) > 1 else "mismatch"
    if case not in CASES or len(sys.argv) > 2:
        print("Виклик команди — python demo/check.py [mismatch|match|missing]")
        sys.exit(2)
    result, report = check(DATA / CASES[case])
    for line in report:
        print(line)
    sys.exit(result)
