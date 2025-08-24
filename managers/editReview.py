import json
import re
import sys
import os
from typing import Dict, List
from tabulate import tabulate

# ---------------- CLI Colors ----------------
BOLD = "\033[1m"
DIM = "\033[2m"
OK = "\033[32m"
WARN = "\033[33m"
ERR = "\033[31m"
RESET = "\033[0m"

# ---------------- Utility Functions ----------------
def clear_terminal():
    os.system('cls' if os.name == 'nt' else 'clear')

def heading(text: str):
    print(f"\n{BOLD}{text}{RESET}")

def info(text: str):
    print(f"{DIM}{text}{RESET}")

def ok(text: str):
    print(f"{OK}• {text}{RESET}")

def warn(text: str):
    print(f"{WARN}• {text}{RESET}")

def error(text: str):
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

# ---------------- JSON Handling ----------------
DATA_FILE = "data/usr_data.json"

def load_data() -> Dict:
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                warn(f"{DATA_FILE} is empty. Starting fresh.")
                return {"schoolName": "", "examName": "", "roomDetails": []}
            return json.loads(content)
    except FileNotFoundError:
        warn(f"No existing data file found ({DATA_FILE}). Starting fresh.")
        return {"schoolName": "", "examName": "", "roomDetails": []}
    except json.JSONDecodeError:
        error(f"{DATA_FILE} contains invalid JSON. Starting fresh.")
        return {"schoolName": "", "examName": "", "roomDetails": []}


def save_data(data: Dict):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    ok("Data saved successfully.")

# ---------------- Parsing ----------------
RANGE_RE = re.compile(r"^\s*(\d+)\s*-\s*(\d+)\s*$")
ITEM_RE = re.compile(r"^\s*(?P<section>[^:]+)\s*:\s*(?P<range>\d+\s*-\s*\d+|\d+)\s*$")

def parse_rolls(chunk: str) -> List[int]:
    m = RANGE_RE.match(chunk)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        if a > b:
            a, b = b, a
        return list(range(a, b + 1))
    try:
        return [int(chunk.strip())]
    except ValueError:
        raise ValueError(f"Invalid roll number: {chunk}")

def parse_column_input(raw: str) -> List[Dict]:
    if not raw:
        raise ValueError("Empty input.")
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    items = []
    used_rolls = set()
    for p in parts:
        m = ITEM_RE.match(p)
        if not m:
            raise ValueError(f"Invalid item: '{p}'. Expected 'Class/Section:Start-End' or 'Class/Section:Number'.")
        section = m.group("section").strip()
        rng = m.group("range")
        rolls = parse_rolls(rng)
        # # Duplicate check in same column
        # for r in rolls:
        #     if r in used_rolls:
        #         raise ValueError(f"Duplicate roll {r} detected in column for {section}.")
        #     used_rolls.add(r)
        items.append({
            "class/section": section,
            "roll": rolls,
            "total_students": len(rolls),
        })
    return items

# ---------------- Table Visualization ----------------
def print_room_table(room: Dict):
    heading(f"Room No {room['roomNo']}")
    dist = room["students"][0]
    col_keys = list(dist.keys())
    all_cols: List[List[str]] = []

    for key in col_keys:
        col_list = []
        for item in dist[key]:
            for r in item["roll"]:
                col_list.append(f"{item['class/section']}-{r}")
        all_cols.append(col_list)

    num_rows = room["rows"]
    half_rows = (num_rows + 1) // 2

    left_data, right_data = [], []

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
    left_table = tabulate(left_data, headers=headers, tablefmt="rounded_grid").splitlines()
    right_table = tabulate(right_data, headers=headers, tablefmt="rounded_grid").splitlines()

    max_lines = max(len(left_table), len(right_table))
    left_table += [" " * len(left_table[0])] * (max_lines - len(left_table))
    right_table += [" " * len(right_table[0])] * (max_lines - len(right_table))

    for l, r in zip(left_table, right_table):
        print(f"{l}    {r}")  # 4 spaces gap

# ---------------- Room Input ----------------
def input_room(room_no: str) -> Dict:
    rows = ask_int("Number of Benches (Rows):", 1)
    columns = ask_int("Number of Students per Bench (Columns):", 1)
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
                error(f"{col_key}: {total} students, but only {rows} seats available. Reduce.")
                continue
            elif total < rows:
                warn(f"{col_key}: {total} students, {rows} seats available. Some seats will remain empty.")
                ok("Accepted with empty seats.")
            else:
                ok(f"{col_key}: Perfect allocation ({total}/{rows}).")

            distribution[col_key] = items
            break

    room["students"].append(distribution)
    return room

# ---------------- Edit School/Exam ----------------
def edit_school_exam(data: Dict):
    heading("Edit School and Exam Name")
    school = ask(f"School Name [{data.get('schoolName','')}]:")
    exam = ask(f"Exam Name [{data.get('examName','')}]:")
    if school:
        data["schoolName"] = school
    if exam:
        data["examName"] = exam

# ---------------- Room Listing ----------------
def list_rooms(data: Dict):
    if not data["roomDetails"]:
        info("No rooms added yet.")
        return
    for i, room in enumerate(data["roomDetails"], 1):
        print(f"{i}. Room No {room['roomNo']}")

# ---------------- Room Selection ----------------
def select_room(data: Dict, prompt: str, allow_all=True) -> List[Dict]:
    if not data.get("roomDetails"):
        warn("No rooms available yet. Please add rooms first.")
        return []
    list_rooms(data)
    if allow_all:
        print("0. Cancel")
        print("ALL. View all rooms")
    while True:
        sel = ask(prompt).strip().lower()
        if sel == "0":
            return []
        if allow_all and sel == "all":
            return data["roomDetails"]
        if sel.isdigit():
            idx = int(sel)
            if 1 <= idx <= len(data["roomDetails"]):
                return [data["roomDetails"][idx-1]]
        warn("Invalid selection. Try again.")


# ---------------- Main Menu ----------------
def main():
    data = load_data()
    clear_terminal()
    while True:
        heading("Data Menegement Menu")
        print("1. Edit School/Exam Name")
        print("2. Add Room")
        print("3. View Rooms")
        print("4. Edit Room")
        print("5. Delete Room")
        print("6. Clear Screen")
        print("7. Back to Main Menu")
        choice = ask("Select an option [1-7]:")
        if choice == "1":
            edit_school_exam(data)
            save_data(data)
        elif choice == "2":
            room_no = ask("Room Number:")
            while True:
                try:
                    room = input_room(room_no)
                    print_room_table(room)
                    confirm = ask("Confirm this room? (Y/N):").strip().lower()
                    if confirm == "y":
                        data["roomDetails"].append(room)
                        save_data(data)
                        break
                    else:
                        warn("Re-enter room data...")
                except Exception as e:
                    error(str(e))
        elif choice == "3":
            rooms_to_view = select_room(data, "Enter room number or 'ALL':")
            for room in rooms_to_view:
                print_room_table(room)
        elif choice == "4":
            rooms_to_edit = select_room(data, "Enter room number to edit (0 to cancel):", allow_all=False)
            if not rooms_to_edit:
                continue
            room_no = rooms_to_edit[0]["roomNo"]
            while True:
                try:
                    room = input_room(room_no)
                    data["roomDetails"][data["roomDetails"].index(rooms_to_edit[0])] = room
                    print_room_table(room)
                    save_data(data)
                    break
                except Exception as e:
                    error(str(e))
        elif choice == "5":
            rooms_to_delete = select_room(data, "Enter room number to delete (0 to cancel):", allow_all=False)
            if not rooms_to_delete:
                continue
            confirm = ask(f"Confirm delete Room No {rooms_to_delete[0]['roomNo']}? (Y/N):").strip().lower()
            if confirm == "y":
                data["roomDetails"].remove(rooms_to_delete[0])
                save_data(data)
                ok("Room deleted.")
        elif choice == "6":
            clear_terminal()
        elif choice == "7":
            break
        else:
            warn("Invalid choice. Try again.")

if __name__ == "__main__":
    main()

