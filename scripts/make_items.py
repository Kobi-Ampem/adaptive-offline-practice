"""Writes web/src/items.json: 60 JHS maths items over 6 skills, 10 per skill.

Every answer is computed here, not typed, so an item cannot carry a wrong answer. Each app skill
is matched to one ASSISTments skill of the same topic, whose fitted BKT parameters are the
app's starting point (see oap.priors).
"""

import json
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "web" / "src" / "items.json"

SKILLS = [
    {"id": "integers", "name": "Adding and subtracting integers", "assistments": "277"},
    {"id": "fractions", "name": "Adding and subtracting fractions", "assistments": "280"},
    {"id": "percent", "name": "Percentage of a quantity", "assistments": "70"},
    {"id": "proportion", "name": "Ratio and proportion", "assistments": "79"},
    {"id": "equations", "name": "Solving linear equations", "assistments": "311"},
    {"id": "area", "name": "Area of rectangles and triangles", "assistments": "296"},
]


def frac(x: F) -> str:
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def num(x) -> str:
    x = F(x)
    return str(x.numerator) if x.denominator == 1 else str(float(x))


items = []


def add(skill, prompt, answer, kind="number"):
    n = sum(1 for i in items if i["skill"] == skill) + 1
    items.append({"id": f"{skill}-{n:02d}", "skill": skill, "kind": kind, "prompt": prompt, "answer": answer})


# Integers
for a, b, op in [(-7, 4, "+"), (5, -9, "+"), (-3, -8, "+"), (6, 11, "-"), (-4, 6, "-"),
                 (-12, -5, "-"), (15, -20, "+"), (-9, -9, "-")]:
    add("integers", f"Work out {a} {op} ({b})" if b < 0 else f"Work out {a} {op} {b}", num(a + b if op == "+" else a - b))
add("integers", "The temperature at night was -3 degrees. By noon it rose by 11 degrees. What was the temperature at noon?", num(-3 + 11))
add("integers", "Ama had GHS 20. She spent GHS 26 and borrowed the rest. What is her balance in cedis? (Use a negative number for a debt.)", num(20 - 26))

# Fractions (answers in lowest terms; equivalent fractions are accepted)
for x, y, op in [(F(1, 2), F(1, 3), "+"), (F(3, 4), F(1, 8), "+"), (F(5, 6), F(1, 3), "-"), (F(2, 5), F(3, 10), "+"),
                 (F(7, 8), F(1, 4), "-"), (F(1, 3), F(1, 4), "+"), (F(9, 10), F(2, 5), "-"), (F(1, 6), F(2, 3), "+")]:
    add("fractions", f"Work out {frac(x)} {op} {frac(y)}. Give a fraction.", frac(x + y if op == "+" else x - y), "fraction")
add("fractions", "Kofi ate 1/4 of a loaf and Esi ate 3/8 of it. What fraction of the loaf did they eat together?", frac(F(1, 4) + F(3, 8)), "fraction")
add("fractions", "A tank was 5/6 full. After watering the garden it was 1/2 full. What fraction of the tank was used?", frac(F(5, 6) - F(1, 2)), "fraction")

# Percentages
for p, q in [(10, 250), (25, 80), (50, 46), (5, 300), (20, 45), (75, 120), (15, 200), (40, 35)]:
    add("percent", f"What is {p}% of {q}?", num(F(p, 100) * q))
add("percent", "A school has 640 students and 25% of them walk to school. How many students walk?", num(F(25, 100) * 640))
add("percent", "A trader at Kejetia market gives a 10% discount on a GHS 150 dress. How many cedis is the discount?", num(F(10, 100) * 150))

# Ratio and proportion
add("proportion", "2 pens cost GHS 5. At the same price, how many cedis do 8 pens cost?", num(F(5, 2) * 8))
add("proportion", "3 exercise books cost GHS 12. How many cedis do 5 exercise books cost?", num(F(12, 3) * 5))
add("proportion", "4 oranges cost GHS 6. At the same price, how many cedis do 10 oranges cost?", num(F(6, 4) * 10))
add("proportion", "5 m of cloth costs GHS 40. How many cedis do 3 m of the same cloth cost?", num(F(40, 5) * 3))
add("proportion", "A drink is mixed 1 cup of concentrate to 4 cups of water. How many cups of water go with 3 cups of concentrate?", num(4 * 3))
add("proportion", "On a map, 1 cm stands for 5 km. Two towns are 7 cm apart on the map. How many km apart are they?", num(5 * 7))
add("proportion", "Share GHS 60 between Yaw and Abena in the ratio 2 : 3. How many cedis does Abena get?", num(F(60 * 3, 5)))
add("proportion", "A recipe uses 3 cups of rice for 4 people. How many cups are needed for 12 people?", num(F(3, 4) * 12))
add("proportion", "A trotro travels 45 km in 1 hour. At the same speed, how many km does it travel in 3 hours?", num(45 * 3))
add("proportion", "The ratio of boys to girls in a class is 3 : 5. There are 15 boys. How many girls are there?", num(F(15, 3) * 5))

# Linear equations (one or two steps)
for a, b, c in [(1, 7, 12), (3, 0, 21), (2, 5, 17), (4, -3, 25), (5, 10, 0), (6, 1, 37), (7, -4, 31), (2, -9, -1)]:
    lhs = (f"{a}x" if a != 1 else "x") + (f" + {b}" if b > 0 else f" - {-b}" if b < 0 else "")
    add("equations", f"Solve for x: {lhs} = {c}", num(F(c - b, a)))
add("equations", "Esi thinks of a number, multiplies it by 3 and adds 4. The result is 19. What is the number?", num(F(19 - 4, 3)))
add("equations", "A taxi charges GHS 5 to start plus GHS 2 per km. A trip cost GHS 23. How many km was the trip?", num(F(23 - 5, 2)))

# Area
for w, h in [(6, 4), (12, 5), (9, 9), (15, 3)]:
    add("area", f"A rectangle is {w} cm long and {h} cm wide. What is its area in square cm?", num(w * h))
for b, h in [(10, 6), (8, 5), (14, 3), (7, 4)]:
    add("area", f"A triangle has base {b} cm and height {h} cm. What is its area in square cm?", num(F(b * h, 2)))
add("area", "A school farm is a rectangle 20 m by 15 m. What is its area in square metres?", num(20 * 15))
add("area", "A classroom floor is 8 m by 6 m. Tiles cover 2 square metres per box. How many boxes are needed?", num(F(8 * 6, 2)))

assert len(items) == 60 and all(sum(i["skill"] == s["id"] for i in items) == 10 for s in SKILLS)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({"skills": SKILLS, "items": items}, indent=1) + "\n")
print(f"wrote {len(items)} items to {OUT}")
