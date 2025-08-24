import json
import os
from pathlib import Path
from typing import Dict, Any
from playwright.sync_api import sync_playwright

# Load JSON file
def load_json(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# Generate HTML for the PDF
def generate_html(data: Dict[str, Any]) -> str:
    school_name = data["schoolName"]
    exam_name = data["examName"]
    rooms = data["roomDetails"]

    table_html = """
    <table border="1" cellspacing="0" cellpadding="5" style="border-collapse: collapse; width:100%; text-align:center; font-size:12px; border-color: #000;">
        <thead>
            <tr>
                <th>Room Number</th>
                <th>Class/Section</th>
                <th>Roll No</th>
                <th>Total of Class/Section</th>
                <th>Total</th>
            </tr>
        </thead>
        <tbody>
    """

    for room in rooms:
        room_no = room["roomNo"]
        total_room = 0
        for column in room["students"]:
            for sections in column.values():
                for sec in sections:
                    total_room += sec["total_students"]

        student_groups = []
        for column in room["students"]:
            for col, sections in column.items():
                for sec in sections:
                    class_sec = sec["class/section"]
                    rolls = sec["roll"]
                    roll_range = f"{min(rolls)}-{max(rolls)}" if rolls else ""
                    total_sec = sec["total_students"]
                    student_groups.append((class_sec, roll_range, total_sec))

        first_row = True
        for sec, roll_range, total_sec in student_groups:
            table_html += "<tr>"
            if first_row:
                table_html += f"<td rowspan='{len(student_groups)}'>{room_no}</td>"
            table_html += f"<td>{sec}</td><td>{roll_range}</td><td>{total_sec}</td>"
            if first_row:
                table_html += f"<td rowspan='{len(student_groups)}'>{total_room}</td>"
                first_row = False
            table_html += "</tr>"

    table_html += "</tbody></table>"

    html = f"""
    <html>
    <head>
        <style>
            body {{
                font-family: "Arial", sans-serif;
                margin: 0.75in;
            }}
            h1 {{
                text-align: center;
                font-size: 18px;
                margin: 0;
            }}
            h2 {{
                text-align: center;
                font-size: 16px;
                margin: 5px 0 15px 0;
            }}
            thead {{ display: table-header-group; }}
            tfoot {{ display: table-row-group; }}
            tr {{ page-break-inside: avoid; }}
        </style>
    </head>
    <body>
        <h1>{school_name}</h1>
        <h2>{exam_name}</h2>
        <h2>Seat Plan Summary</h2>
        {table_html}
    </body>
    </html>
    """
    return html

# Export PDF using Playwright
def export_pdf(html: str, output_file: Path):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(html)
        page.pdf(
            path=str(output_file),
            format="A4",
            print_background=True
        )
        browser.close()

def main():
    json_path = Path("data/usr_data.json")
    data = load_json(json_path)
    html = generate_html(data)

    print("Choose save location:")
    print("1. Desktop")
    print("2. Documents")
    print("3. Custom Path")
    choice = input("Enter option (1/2/3): ").strip()

    home = Path.home()
    file_name = "Seat Plan Summary.pdf"

    if choice == "1":
        save_path = home / "Desktop" / file_name
    elif choice == "2":
        save_path = home / "Documents" / file_name
    elif choice == "3":
        custom = input("Enter full path to save (including filename): ").strip()
        save_path = Path(custom)
        try:
            save_path.parent.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            print(f"Error creating directory: {e}")
            return
    else:
        print("Invalid option. Exiting.")
        return

    try:
        export_pdf(html, save_path)
        print(f"PDF saved to {save_path}")
    except Exception as e:
        print(f"Error saving PDF: {e}")

if __name__ == "__main__":
    main()
