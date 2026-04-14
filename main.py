import datetime as dt
import json
import os

DATA_FILE = "hydrotrack_data.json"
REMINDER_INTERVAL_SECONDS = 3600  # 1 hr
MALE_GOAL_OZ = 125.0
FEMALE_GOAL_OZ = 91.0


BEVERAGES = {
    "water": {"name": "Water", "factor": 1.0, "icon": "[W]",
              "electrolytes": {"sodium": 0, "potassium": 0, "magnesium": 0}},
    "tea": {"name": "Tea", "factor": 0.9, "icon": "[T]",
            "electrolytes": {"sodium": 0, "potassium": 12, "magnesium": 2}},
    "juice": {"name": "Juice", "factor": 0.85, "icon": "[J]",
              "electrolytes": {"sodium": 2, "potassium": 220, "magnesium": 10}},
    "coffee": {"name": "Coffee", "factor": 0.8, "icon": "[C]",
               "electrolytes": {"sodium": 5, "potassium": 96, "magnesium": 7}},
    "sport": {"name": "Sport drink", "factor": 1.1, "icon": "[S]",
              "electrolytes": {"sodium": 160, "potassium": 45, "magnesium": 0}},
    "milk": {"name": "Milk", "factor": 0.87, "icon": "[M]",
             "electrolytes": {"sodium": 105, "potassium": 366, "magnesium": 24}},
}


WORKOUT_TYPES = {
    "run": {"extra": 16},
    "gym": {"extra": 12},
    "cycle": {"extra": 20},
    "swim": {"extra": 16},
    "yoga": {"extra": 6},
    "hiit": {"extra": 20},
}

BADGES = [
    {"id": "first", "check": lambda d: d["total_drinks"] >= 1},
    {"id": "goal", "check": lambda d: d["goal_days"] >= 1},
    {"id": "streak3", "check": lambda d: d["streak"] >= 3},
]

ELECTROLYTE_TARGETS = {"sodium": 2300, "potassium": 4700, "magnesium": 320}


# ───── data stuff ─────

def new_data():
    return {
        "today": dt.date.today().isoformat(),
        "base_goal": MALE_GOAL_OZ,
        "extra_goal": 0,
        "today_total": 0,
        "drinks": [],
        "history": [],
        "workouts": [],
        "streak": 0,
        "goal_days": 0,
        "total_drinks": 0,
        "badges": []
    }


def load():
    if not os.path.exists(DATA_FILE):
        return new_data()

    try:
        with open(DATA_FILE) as f:
            d = json.load(f)
    except:
        print("file broke, resetting")
        return new_data()

    # patch any missing keys from older/corrupt saves
    defaults = new_data()
    for key, val in defaults.items():
        d.setdefault(key, val)

    if d.get("today") != dt.date.today().isoformat():
        d = rollover(d)

    return d


def save(d):
    with open(DATA_FILE, "w") as f:
        json.dump(d, f, indent=2)


def rollover(d):
    y = {
        "date": d.get("today", dt.date.today().isoformat()),
        "amt": d.get("today_total", 0),
        "goal": d.get("base_goal", MALE_GOAL_OZ) + d.get("extra_goal", 0)
    }

    d["history"].append(y)

    if y["amt"] >= y["goal"]:
        d["streak"] = d.get("streak", 0) + 1
        d["goal_days"] = d.get("goal_days", 0) + 1
    else:
        d["streak"] = 0

    d["today"] = dt.date.today().isoformat()
    d["today_total"] = 0
    d["drinks"] = []
    d["extra_goal"] = 0
    d["workouts"] = []

    return d


# ───── helpers ─────

def get_goal(d):
    return d["base_goal"] + d.get("extra_goal", 0)


def bar(p):
    blocks = int(p / 5)
    if blocks > 20:
        blocks = 20
    s = "[" + ("█" * blocks) + ("░" * (20 - blocks)) + "]"
    return s + " " + str(int(p)) + "%"


def oz_to_l(x):
    return x / 33.814


def fmt(x):
    return str(round(x, 1)) + " oz"


# ───── features ─────

def log_drink(d):
    print("\ndrink type?")
    for k in BEVERAGES:
        print(" ", k)

    t = input("> ").strip().lower()
    if t == "":
        t = "water"
    if t not in BEVERAGES:
        print("?? using water")
        t = "water"

    raw = input("size: ")
    try:
        size = float(raw)
    except:
        size = 16

    bev = BEVERAGES[t]
    net = size * bev["factor"]

    d["today_total"] = d["today_total"] + net
    d["total_drinks"] = d["total_drinks"] + 1

    entry = {
        "time": dt.datetime.now().strftime("%H:%M"),
        "type": t,
        "amt": size,
        "net": net
    }

    d["drinks"].append(entry)
    print("logged:", size, "oz", bev["name"])

    goal_val = get_goal(d)
    pct = (d["today_total"] / goal_val) * 100
    print(bar(pct))

    check_badges(d)
    save(d)


def log_workout(d):
    print("\nworkout?")
    for k in WORKOUT_TYPES:
        print(" ", k)

    t = input("> ").strip().lower()
    if t not in WORKOUT_TYPES:
        t = "run"

    mins_raw = input("mins: ")
    try:
        mins = int(mins_raw)
    except:
        mins = 30

    extra = WORKOUT_TYPES[t]["extra"] * (mins / 30)
    d["extra_goal"] += extra
    d["workouts"].append({"t": t, "m": mins})

    print("added", extra, "oz extra goal")


def show_today(d):
    print("\n-- today --")
    if len(d["drinks"]) == 0:
        print("nothing yet")
        return

    total_net = 0
    for item in d["drinks"]:
        print(item["time"], item["type"], item["amt"])
        total_net += item["net"]

    print("total:", d["today_total"])
    print("net:", round(total_net, 1))

    g = get_goal(d)
    print("goal:", g)


def show_electro(d):
    totals = {"sodium": 0, "potassium": 0, "magnesium": 0}

    for item in d["drinks"]:
        bev = BEVERAGES.get(item["type"], {})
        elec = bev.get("electrolytes", {})
        factor = item["amt"] / 8
        for k in totals:
            totals[k] += elec.get(k, 0) * factor

    print("\nelectro:")
    for k in totals:
        val = totals[k]
        target = ELECTROLYTE_TARGETS[k]
        pct = (val / target) * 100
        print(k, int(val), "/", target, bar(pct))


def check_badges(d):
    for b in BADGES:
        if b["id"] not in d["badges"]:
            try:
                if b["check"](d):
                    d["badges"].append(b["id"])
                    print("badge:", b["id"])
            except:
                pass


def report(d):
    print("\nreport:")
    hist = d["history"][-7:]

    hist.append({
        "date": d["today"],
        "amt": d["today_total"],
        "goal": get_goal(d)
    })

    for h in hist:
        if h["goal"] == 0:
            continue
        pct = (h["amt"] / h["goal"]) * 100
        print(h["date"], bar(pct))


# ───── reminder ─────

def remind(d, last):
    now = dt.datetime.now()
    diff = (now - last).total_seconds()
    if diff > REMINDER_INTERVAL_SECONDS:
        if d["today_total"] < get_goal(d):
            print("\n💧 drink something...\n")
        return now
    return last


# ───── main ─────

def main():
    d = load()
    last = dt.datetime.now()

    print("\nHydroTrack\n")

    while True:
        last = remind(d, last)

        cmd = input("l drink | w workout | s show | e electro | r report | q quit\n> ").strip().lower()

        if cmd == "l":
            log_drink(d)
        elif cmd == "w":
            log_workout(d)
        elif cmd == "s":
            show_today(d)
        elif cmd == "e":
            show_electro(d)
        elif cmd == "r":
            report(d)
        elif cmd == "q":
            save(d)
            print("ok bye")
            break
        else:
            print("no idea what that is")


if __name__ == "__main__":
    main()