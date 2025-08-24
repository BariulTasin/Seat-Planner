import json
import re
import sys
from tabulate import tabulate
from typing import List, Dict

# ---------- UI Helpers ----------
BOLD = "\033[1m"
DIM = "\033[2m"
OK = "\033[32m"
WARN = "\033[33m"
ERR = "\033[31m"
RESET = "\033[0m"

def heading(text: str) -> None:
    print(f"\n{BOLD}{text}{RESET}")

def info(text: str) -> None:
    print(f"{DIM}{text}{RESET}")

def ok(text: str) -> None:
    print(f"{OK}• {text}{RESET}")

def warn(text: str) -> None:
    print(f"{WARN}• {text}{RESET}")

def error(text: str) -> None:
    print(f"{ERR}• {text}{RESET}")

def ask(prompt: str) -> str:
    return input(f"{BOLD}{prompt}{RESET} ").strip()

def ask_int(prompt: str, min_val: int = 1) -> int:
    while True:
        val = ask(prompt)
        if not re.fullmatch(r"\d+", val):
            error("Please enter a valid positive integer.")
            continue
        num = int(val)
        if num < min_val:
            error(f"Please enter a number ≥ {min_val}.")
            continue
        return num

# ---------- Parsing ----------
RANGE_RE = re.compile(r"^\s*(\d+)\s*-\s*(\d+)\s*$")
ITEM_RE = re.compile(r"^\s*(?P<section>[^:]+)\s*:\s*(?P<range>\d+\s*-\s*\d+|\d+)\s*$")

def parse_rolls(chunk: str) -> List[int]:
    """Parse '1-14' or '7' into a list of ints (inclusive range)."""
    m = RANGE_RE.match(chunk)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        if a > b:
            a, b = b, a
        return list(range(a, b + 1))
    return [int(chunk.strip())]

def parse_column_input(raw: str) -> List[Dict]:
    """Parse input like 'X-A:1-14, X-B:62-63' into structured dicts."""
    if not raw:
        raise ValueError("Empty input.")
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    items = []
    for p in parts:
        m = ITEM_RE.match(p)
        if not m:
            raise ValueError(f"Invalid item: '{p}'. Expected 'Class/Section:Start-End' or 'Class/Section:Number'.")
        section = m.group("section").strip()
        rng = m.group("range")
        rolls = parse_rolls(rng)
        items.append({
            "class/section": section,
            "roll": rolls,
            "total_students": len(rolls),
        })
    return items

# ---------- Visualization ----------
def print_room_table(room: Dict):
    heading(f"Room No {room['roomNo']}")

    dist = room["students"][0]  # JSON structure
    col_keys = list(dist.keys())  # Column keys e.g., Column 1, Column 2
    all_cols: List[List[str]] = []

    # Flatten all columns
    for key in col_keys:
        col_list = []
        for item in dist[key]:
            for r in item["roll"]:
                col_list.append(f"{item['class/section']}-{r}")
        all_cols.append(col_list)

    num_rows = room["rows"]
    half_rows = (num_rows + 1) // 2  # round up

    # Prepare left-half and right-half data
    left_data = []
    right_data = []
    for i in range(half_rows):
        row = []
        for col in all_cols:
            row.append(col[i] if i < len(col) else "")
        left_data.append(row)

    for i in range(half_rows, num_rows):
        row = []
        for col in all_cols:
            row.append(col[i] if i < len(col) else "")
        right_data.append(row)

    headers = col_keys

    # Generate tables as strings
    left_table = tabulate(left_data, headers=headers, tablefmt="rounded_grid").splitlines()
    right_table = tabulate(right_data, headers=headers, tablefmt="rounded_grid").splitlines()

    # Pad shorter table
    max_lines = max(len(left_table), len(right_table))
    left_table += [" " * len(left_table[0])] * (max_lines - len(left_table))
    right_table += [" " * len(right_table[0])] * (max_lines - len(right_table))

    # Print side by side
    print()
    for l, r in zip(left_table, right_table):
        print(f"{l}    {r}")  # 4 spaces gap

# ---------- Main ----------
def input_room(room_no: str) -> Dict:
    rows = ask_int("Number of Benches (Rows):", 1)
    columns = ask_int("Students per Bench (Columns):", 2)  # min 2 for left-right
    capacity = rows * columns
    info(f"\nRoom {room_no}: rows = {rows}, columns = {columns}, capacity = {capacity}")

    room = {
        "roomNo": room_no,
        "capacity": capacity,
        "columns": columns,
        "rows": rows,
        "students": []
    }

    distribution: Dict[str, List[Dict]] = {}

    for c in range(1, columns + 1):
        col_key = f"Column {c}"
        heading(f"Details for {col_key}")
        info("Format: Class/Section:Start-End [, Class/Section:Start-End]")

        while True:
            raw = ask("> ")
            try:
                items = parse_column_input(raw)
            except ValueError as e:
                error(str(e))
                continue

            total = sum(x["total_students"] for x in items)

            if total > rows:
                error(f"{col_key}: {total} students, but only {rows} seats available. Please reduce.")
                continue
            elif total < rows:
                warn(f"{col_key}: {total} students, {rows} seats available. Some seats will remain empty.")
                ok("Input accepted with empty seats.")
            else:
                ok(f"{col_key}: Perfect allocation ({total}/{rows}).")

            distribution[col_key] = items
            break

    room["students"].append(distribution)
    return room

def main():
    heading("Exam Seating Arrangement")
    school = ask("School Name:")
    exam = ask("Exam Name:")

    rooms = []
    while True:
        room_no = ask("\nRoom Number:")
        while True:
            room = input_room(room_no)
            print_room_table(room)
            choice = ask("\nIs this correct? (Y/N): ").lower()
            if choice == "y":
                rooms.append(room)
                break
            else:
                warn("Re-entering data for this room...")
                continue

        more = ask("Do you want to add another room? (Y/N): ").lower()
        if more != "y":
            break

    data = {
        "schoolName": school,
        "examName": exam,
        "roomDetails": rooms
    }

    with open("data/usr_data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    heading("All Rooms Summary")
    for room in rooms:
        print_room_table(room)

if __name__ == "__main__":
    main()