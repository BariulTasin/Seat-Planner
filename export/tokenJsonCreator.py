import json

def transform_exam_data(data):
    output = {
        "schoolName": data["schoolName"],
        "examName": data["examName"],
        "roomNumbers": []
    }

    for room in data["roomDetails"]:
        room_no = room["roomNo"]
        columns = room["columns"]
        room_tokens = {}

        # column wise rolls with class mapping
        column_rolls = {}
        for idx, col in enumerate(room["students"][0].keys(), start=1):
            col_students = room["students"][0][col]
            roll_class_map = []  # (roll, class/section)
            for s in col_students:
                for r in s["roll"]:
                    roll_class_map.append((r, s["class/section"]))
            column_rolls[f"Column {idx}"] = roll_class_map

        # Make tokens row by row
        tokens = {}
        max_rows = max(len(v) for v in column_rolls.values())
        for i in range(max_rows):
            token_key = f"token_{i+1:02d}"
            merged_sections = []
            merged_rolls = []

            for col in range(1, columns+1):
                col_key = f"Column {col}"
                if i < len(column_rolls[col_key]):
                    roll, section = column_rolls[col_key][i]
                    merged_sections.append(section)
                    merged_rolls.append(roll)

            tokens[token_key] = [{
                "class/Section": merged_sections,
                "rolls": merged_rolls
            }]

        room_tokens[room_no] = [tokens]
        output["roomNumbers"].append(room_tokens)

    return output


def main():
    input_file = "data/usr_data.json"
    output_file = "export/token.json"

    with open(input_file, "r", encoding="utf-8") as f:
        input_data = json.load(f)

    transformed = transform_exam_data(input_data)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(transformed, f, indent=4, ensure_ascii=False)

if __name__ == "__main__":
    main()