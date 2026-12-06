#!/usr/bin/env python3
"""Збирає app/prayers.js з markdown-файлів молитов (ранішні, вечірні, літургія).

Запуск (додавайте лише ті розділи, які оновлюєте; решта лишається як є):
  python build_prayers.py morning=Ранішні_молитви.md -o ../app/prayers.js
  python build_prayers.py evening=Вечірні_молитви.md -o ../app/prayers.js
  python build_prayers.py liturgy=Літургія.md -o ../app/prayers.js

Формат markdown:
  **Назва молитви**        — заголовок молитви (перший заголовок суцільними літерами, напр. «РАНІШНІ МОЛИТВИ», пропускається)
  звичайні абзаци           — текст молитви
  *(пояснення)*             — курсив: примітка (відпуст, вказівка), у застосунку виводиться сірим
  *курсив* усередині абзацу — теж курсив
  Абзац одразу після назви розділу, до першого заголовка молитви, стає вступом.
"""
import json, re, sys, os

args = [a for a in sys.argv[1:] if not a.startswith("-o")]
out = "prayers.js"
if "-o" in sys.argv: out = sys.argv[sys.argv.index("-o") + 1]; args = [a for a in args if a != out]
SECTIONS = ("morning", "evening", "liturgy")

try:
    old = open(out, encoding="utf-8").read()
    data = json.loads(old[old.index("=") + 1:].strip().rstrip(";"))
except Exception:
    data = {}
for k in SECTIONS: data.setdefault(k, [])

HEAD = re.compile(r"^\*\*(.+?)\*\*([А-Яа-яІіЇїЄєҐґ'’]*)$")

def parse(path):
    t = open(path, encoding="utf-8").read().replace("\r\n", "\n").replace("\r", "\n")
    t = re.sub(r"\\+\*", "", t)                    # самотні екрановані зірочки (позначки зносок без тексту)
    intro, items, cur, first = [], [], None, True
    for b in (x.strip() for x in re.split(r"\n\s*\n", t) if x.strip()):
        b = re.sub(r"\s*\n\s*", " ", b)
        m = HEAD.match(b)
        if m:
            title = (m.group(1) + m.group(2)).strip()
            if first and title.upper() == title and len(items) == 0 and cur is None:   # назва розділу
                first = False; continue
            first = False
            cur = {"t": title, "p": []}; items.append(cur); continue
        first = False
        (cur["p"] if cur else intro).append(b)
    return {"intro": intro, "items": items}

for a in args:
    key, _, path = a.partition("=")
    if key not in SECTIONS or not os.path.exists(path):
        sys.exit(f"Невірний аргумент: {a}  (розділи: {', '.join(SECTIONS)})")
    data[key] = parse(path)
    n = len(data[key]["items"])
    print(f"{key}: {n} молитов, абзаців: {sum(len(i['p']) for i in data[key]['items'])}")

with open(out, "w", encoding="utf-8") as f:
    f.write("/* Тексти молитов. Генерується скриптом tools/build_prayers.py з markdown-файлів. */\n")
    f.write("window.PRAYERS=" + json.dumps(data, ensure_ascii=False, indent=1) + ";\n")
