import random
rng = random.Random(20261204)
# J: extraction tasks with known truth
CITIES = ["Lviv", "Kyiv", "Odesa", "Kharkiv", "Dnipro", "Poznan", "Krakow", "Vienna", "Berlin", "Prague"]
CARRIERS = ["DHL", "UPS", "FedEx", "Nova Poshta", "InPost", "DPD"]
J = []
for _ in range(40):
    oid = rng.randint(1000, 9999); y, m, d = 2026, rng.randint(1, 12), rng.randint(1, 28)
    city, car, amt = rng.choice(CITIES), rng.choice(CARRIERS), round(rng.uniform(9, 480), 2)
    templ = rng.choice([
        f"Order {oid} was shipped on {y}-{m:02d}-{d:02d} to {city} by {car} for {amt:.2f} EUR.",
        f"On {y}-{m:02d}-{d:02d}, {car} delivered order #{oid} to {city}; the customer paid {amt:.2f} EUR.",
        f"{car} picked up parcel {oid} ({amt:.2f} EUR) on {y}-{m:02d}-{d:02d}, destination: {city}."])
    q = f"Extract the fields from this sentence and answer with JSON only, using the keys order_id (number), date (YYYY-MM-DD), city, carrier, amount_eur (number). Sentence: {templ}"
    J.append({"q": q, "truth": {"order_id": oid, "date": f"{y}-{m:02d}-{d:02d}", "city": city, "carrier": car, "amount_eur": amt}})
# N: arithmetic with a single numeric answer
N = []
for _ in range(40):
    kind = rng.choice(["pct", "mul", "mix"])
    if kind == "pct":
        p, v = rng.choice([5, 12, 15, 17, 18, 23, 35, 45]), rng.randint(40, 900); N.append({"q": f"What is {p}% of {v}? Answer with the number only.", "truth": p * v / 100})
    elif kind == "mul":
        a, b = rng.randint(13, 98), rng.randint(13, 98); N.append({"q": f"What is {a} times {b}? Answer with the number only.", "truth": a * b})
    else:
        a, b, c = rng.randint(100, 900), rng.randint(2, 19), rng.randint(10, 99); N.append({"q": f"What is ({a} - {c}) divided by {b}, rounded to 2 decimals? Answer with the number only.", "truth": round((a - c) / b, 2)})
