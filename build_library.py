#!/usr/bin/env python3
"""Перетворює devyatnytsi.json (результат devyatnytsi_molytva.py) на app/novenas-extra.js для застосунку.

Запуск:  python build_library.py devyatnytsi.json ../app/novenas-extra.js
Що робить:
  * шукає в тексті заголовки днів («Перший день», «ДЕНЬ 2», «3 день», «День п'ятий. Тема»...) і ділить текст по днях;
  * якщо знайдено послідовність днів 1,2,3... (щонайменше 3) — дев'ятниця отримує молитву на кожен день;
    інакше додається як звичайний текст для читання (без відстеження днів);
  * прибирає повтори (однакові назви або однаковий текст) та дев'ятниці зі списку SKIP (вже є в застосунку);
  * пише звіт novenas-extra-report.txt.
"""
import json, re, sys, hashlib

src = sys.argv[1] if len(sys.argv) > 1 else "devyatnytsi.json"
out = sys.argv[2] if len(sys.argv) > 2 else "novenas-extra.js"
SKIP = ("помпейськ",)          # ці вже є у вбудованій бібліотеці (за назвою, без урахування регістру)
MIN_DAYS = 3

ORD = {"перший":1,"другий":2,"третій":3,"четвертий":4,"п'ятий":5,"п’ятий":5,"шостий":6,"сьомий":7,"восьмий":8,
       "дев'ятий":9,"дев’ятий":9,"десятий":10,"одинадцятий":11,"дванадцятий":12,"тринадцятий":13,"чотирнадцятий":14,
       "п'ятнадцятий":15,"п’ятнадцятий":15,"шістнадцятий":16,"сімнадцятий":17,"вісімнадцятий":18,"дев'ятнадцятий":19,
       "дев’ятнадцятий":19,"двадцятий":20,"двадцять":20}
ROMAN = {"i":1,"і":1,"ii":2,"іі":2,"iii":3,"ііі":3,"iv":4,"v":5,"vi":6,"vii":7,"viii":8,"ix":9,"x":10,
         "xi":11,"xii":12,"xiii":13,"xiv":14,"xv":15}
ORDRE = "|".join(sorted(map(re.escape, ORD), key=len, reverse=True))
NUM = rf"(\d{{1,2}}(?:\s*-?\s*(?:й|ий|ій|го|ого))?|{ORDRE}|[ivxі]{{1,5}})"
P1 = re.compile(rf"^{NUM}\s+день\b(.*)$")          # «Перший день ...», «3 день», «3-й день»
P2 = re.compile(rf"^день\s+{NUM}\b(.*)$")           # «День перший ...», «День 3. ...»

def to_num(tok):
    t = tok.strip().lower()
    m = re.match(r"\d+", t)
    if m: return int(m.group())
    return ORD.get(t) or ROMAN.get(t)

def marker(line):
    if len(line) > 120: return None
    low = re.sub(r"^[\W_]+", "", line.lower()).strip()
    for P in (P1, P2):
        m = P.match(low)
        if not m: continue
        n = to_num(m.group(1))
        if not n: return None
        rest = m.group(2).strip()
        roman = m.group(1).strip() in ROMAN
        if roman and rest and not re.match(r"^[.:–—-]", rest): return None   # «і день ...» — це не заголовок
        # заголовок — коротка стрічка; довге речення на кшталт «перший день ми ...» ігноруємо
        title = re.sub(r"^[\s.:–—-]+", "", rest)
        if len(title) > 90 or (rest and not re.match(r"^[\s.:–—-]", rest) and len(rest.split()) > 6): return None
        # відновлюємо оригінальний регістр для заголовка
        orig = line[len(line) - len(title):] if title else ""
        return n, orig.strip()
    return None

def split_days(lines):
    marks = [(i, *mk) for i, l in enumerate(lines) if (mk := marker(l))]
    best = []
    for si, (i, n, _) in enumerate(marks):
        if n != 1: continue
        chain, want = [marks[si]], 2
        for mk in marks[si + 1:]:
            if mk[1] == want:
                chain.append(mk); want += 1
        if len(chain) > len(best): best = chain
    return best if len(best) >= MIN_DAYS else []

def norm(s): return re.sub(r"[^0-9a-zа-яіїєґ]", "", s.lower())
def short_title(l): return len(l) <= 80 and not l.rstrip().endswith((".", "!", ",", ";", ":"))

data = json.load(open(src, encoding="utf-8"))
res, seen_t, seen_h = [], set(), set()
rep = {"skip": [], "empty": [], "dup": [], "days": [], "single": []}

for d in data:
    title, text = d["title"].strip(), (d.get("text") or "").strip()
    if not text: rep["empty"].append(title); continue
    if any(k in title.lower() for k in SKIP): rep["skip"].append(title); continue
    nt, h = norm(title), hashlib.md5(norm(text)[:3000].encode()).hexdigest()
    if nt in seen_t or h in seen_h: rep["dup"].append(title); continue
    seen_t.add(nt); seen_h.add(h)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if lines and norm(lines[0]) == nt: lines = lines[1:]          # перший рядок часто повторює назву
    uid = "m-" + hashlib.md5(d["source"].encode()).hexdigest()[:8]
    e = {"id": uid, "short": title[:28], "title": title, "church": "molytva.at.ua", "extra": True,
         "desc": d.get("category", ""), "source": {"name": "molytva.at.ua", "url": d["source"]}}
    chain = split_days(lines)
    if chain:
        pre = lines[:chain[0][0]]
        items = []
        for k, (i, n, rest) in enumerate(chain):
            end = chain[k + 1][0] if k + 1 < len(chain) else len(lines)
            body = lines[i + 1:end]
            t = rest
            if not t and body and short_title(body[0]): t, body = body[0], body[1:]
            items.append({"t": t or f"День {n}", "p": body or ["(текст дня відсутній у джерелі)"]})
        e.update(days=len(items), items=items, pre=pre, intro="")
        rep["days"].append(f"{title} — {len(items)} дн.")
    else:
        e.update(days=0, items=[], text=lines, intro="")
        rep["single"].append(title)
    res.append(e)

with open(out, "w", encoding="utf-8") as f:
    f.write("window.CATALOG_EXTRA=" + json.dumps(res, ensure_ascii=False, separators=(",", ":")) + ";\n")
with open("novenas-extra-report.txt", "w", encoding="utf-8") as f:
    for k, name in (("days", "З розбивкою на дні"), ("single", "Лише текст (дні не знайдено)"),
                    ("dup", "Повтори (пропущено)"), ("skip", "Вже є в застосунку (пропущено)"), ("empty", "Порожні (пропущено)")):
        f.write(f"\n== {name}: {len(rep[k])} ==\n" + "\n".join(rep[k]) + "\n")
print(f"Готово: {len(res)} записів у {out} (з днями: {len(rep['days'])}, лише текст: {len(rep['single'])}, "
      f"повторів: {len(rep['dup'])}, пропущено: {len(rep['skip'])+len(rep['empty'])}). Звіт: novenas-extra-report.txt")
