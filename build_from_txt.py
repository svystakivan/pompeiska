#!/usr/bin/env python3
"""Перетворює ваш текстовий файл із дев'ятницями на app/novenas-user.js.

Формат файлу (як у «девятниці.txt»):
  * на початку — список назв дев'ятниць (рядки, що починаються на «Дев'ятниця ...»), без тексту;
  * далі кожна дев'ятниця з текстом починається рядком «• Назва»;
  * дні відокремлені заголовками «Перший день», «Другий день» ... (під заголовком у дужках — тема дня);
  * після останнього дня — ДВА порожні рядки, а далі спільні молитви дев'ятниці (вступ/щоденні).
Дев'ятниці зі списку, для яких тексту немає, додаються як «лише назви»: їх можна розпочати, але молитви дня не показуються.

Запуск:  python build_from_txt.py девятниці.txt ../app/novenas-user.js
Додавайте нові тексти в той самий файл і запускайте скрипт знову.
"""
import json, re, sys, hashlib

src = sys.argv[1] if len(sys.argv) > 1 else "девятниці.txt"
out = sys.argv[2] if len(sys.argv) > 2 else "novenas-user.js"
# назви зі списку, які НЕ треба додавати як «лише назви» (напр., бо їхній текст уже є під іншою назвою)
DROP_TOC = ("зіслання святого духа",)
CHURCH = "Зі збірки користувача"

ORD = {"перший":1,"другий":2,"третій":3,"четвертий":4,"п'ятий":5,"п’ятий":5,"шостий":6,"сьомий":7,"восьмий":8,
       "дев'ятий":9,"дев’ятий":9,"десятий":10,"одинадцятий":11,"дванадцятий":12,"тринадцятий":13,"чотирнадцятий":14,
       "п'ятнадцятий":15,"п’ятнадцятий":15,"шістнадцятий":16,"сімнадцятий":17,"вісімнадцятий":18,"дев'ятнадцятий":19,
       "дев’ятнадцятий":19,"двадцятий":20}
ORDRE = "|".join(sorted(map(re.escape, ORD), key=len, reverse=True))
P1 = re.compile(rf"^(\d{{1,2}}(?:\s*-?\s*(?:й|ий|ій))?|{ORDRE})\s+день\b(.*)$")
P2 = re.compile(rf"^день\s+(\d{{1,2}}|{ORDRE})\b(.*)$")

def to_num(tok):
    t = tok.strip().lower(); m = re.match(r"\d+", t)
    return int(m.group()) if m else ORD.get(t)

def marker(line):
    if len(line) > 60: return None
    low = line.lower().strip()
    for P in (P1, P2):
        m = P.match(low)
        if m and not m.group(2).strip():
            return to_num(m.group(1))
    return None

def norm(s): return re.sub(r"[^0-9a-zа-яіїєґ]", "", s.lower())
def uid(t): return "u-" + hashlib.md5(norm(t).encode()).hexdigest()[:8]
def is_paren(l): return l.startswith("(") and l.endswith(")")
def dash(t): return re.sub(r"\s[-–]\s", " — ", t)

text = open(src, encoding="utf-8").read().replace("\r\n", "\n").replace("\r", "\n")
lines = text.split("\n")
first = next(i for i, l in enumerate(lines) if l.strip().startswith("•"))
toc = [l.strip() for l in lines[:first] if l.strip()]

blocks, cur = [], None
for l in lines[first:]:
    if l.strip().startswith("•"):
        cur = {"title": l.strip().lstrip("•").strip(), "raw": []}; blocks.append(cur)
    else:
        cur["raw"].append(l.strip())

res, with_text = [], set()
for b in blocks:
    raw = b["raw"]
    marks = [(i, marker(l)) for i, l in enumerate(raw) if l and marker(l)]
    chain, want = [], 1
    for i, n in marks:
        if n == want: chain.append(i); want += 1
    if len(chain) < 3:
        print("УВАГА: не знайдено днів у:", b["title"]); continue
    intro, items, post = [], [], []
    for k, i in enumerate(chain):
        end = chain[k + 1] if k + 1 < len(chain) else len(raw)
        seg = raw[i + 1:end]
        if k + 1 == len(chain):                                 # після останнього дня — два порожні рядки
            blank, cut = 0, None
            for j, l in enumerate(seg):
                blank = blank + 1 if not l else 0
                if blank == 2 and any(seg[:j]): cut = j; break
            if cut is not None: seg, post = seg[:cut - 1], seg[cut + 1:]
        body = [l for l in seg if l]
        theme = ""
        if body and is_paren(body[0]): theme, body = body[0][1:-1].strip(), body[1:]
        while body and is_paren(body[0]):
            note = body.pop(0)[1:-1].strip().replace("дев'ятнщях", "дев'ятницях")
            if note not in intro: intro.append(note)
        items.append({"t": dash(theme) or f"День {k + 1}", "p": body or ["(текст дня відсутній)"]})
    pre = []
    paras = [l for l in post if l]
    for j, l in enumerate(paras):
        head = len(l) <= 60 and not re.search(r"[.!?,;:]$", l) and l != "Амінь" and j + 1 < len(paras)
        pre.append(("▸ " + l) if head else l)
    pre = pre[:]
    with_text.add(norm(b["title"]))
    res.append({"id": uid(b["title"]), "short": b["title"][:28], "title": b["title"], "church": CHURCH, "extra": True,
                "days": len(items), "desc": f"{len(items)} днів" + (", є додаткові молитви" if pre else ""),
                "intro": " ".join(intro), "pre": pre, "items": items, "source": {"name": "Власна збірка", "url": ""}})
    print("OK:", b["title"], "—", len(items), "днів,", len(pre), "абзаців додаткових молитов")

seen = set(with_text)
for t in toc:
    n = norm(t)
    if n in seen or any(norm(d) in n for d in DROP_TOC): continue
    seen.add(n)
    res.append({"id": uid(t), "short": t[:28], "title": t, "church": CHURCH, "extra": True, "noText": True,
                "days": 9, "desc": "Назва без тексту: можна розпочати й відмічати дні", "items": [], "source": None})

with open(out, "w", encoding="utf-8") as f:
    f.write("window.CATALOG_USER=" + json.dumps(res, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(f"Записано {len(res)} позицій у {out}")
