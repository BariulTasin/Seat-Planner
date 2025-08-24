import json
import os
from pathlib import Path
from typing import Dict, Any, List
from playwright.sync_api import sync_playwright

OUTPUT_PDF = "room_seating.pdf"

def load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def build_room_table(room: Dict[str, Any]) -> str:
    students_data = room.get("students", [{}])[0]
    total_rows = room.get("rows", 0)
    columns = room.get("columns", 2)

    col_rolls: List[List[str]] = []
    col_headers: List[str] = []

    for i in range(1, columns + 1):
        col_entries = students_data.get(f"Column {i}", [])
        rolls = []
        header_labels = []
        for entry in col_entries:
            section = entry.get("class/section", "")
            header_labels.append(section)
            for j, r in enumerate(entry.get("roll", [])):
                if j == 0:
                    rolls.append(f"{section}-{str(r).zfill(2)}")
                else:
                    rolls.append(str(r).zfill(2))
        col_rolls.append(rolls)

        if len(header_labels) > 1:
            col_headers.append("/".join(header_labels))
        elif header_labels:
            col_headers.append(header_labels[0])
        else:
            col_headers.append("")

    max_len = max(len(r) for r in col_rolls) if col_rolls else total_rows
    for col in col_rolls:
        col.extend([""] * (max_len - len(col)))

    half = (max_len + 1) // 2
    tables_html = []
    for part in [range(0, half), range(half, max_len)]:
        header_html = "".join(f"<th>{h}</th>" for h in col_headers)
        rows_html = []
        for r in part:
            row_cells = []
            for col in col_rolls:
                val = col[r] if r < len(col) else ""
                row_cells.append(f"<td>{val}</td>")
            rows_html.append("<tr>" + "".join(row_cells) + "</tr>")
        tables_html.append(f"""
        <table class="seating">
            <thead><tr>{header_html}</tr></thead>
            <tbody>{''.join(rows_html)}</tbody>
        </table>
        """)

    return f"""
    <div class="row">
        <div class="half">{tables_html[0]}</div>
        <div class="half">{tables_html[1]}</div>
    </div>
    """

def render_room_block(school: str, exam: str, room: Dict[str, Any]) -> str:
    table_html = build_room_table(room)
    return f"""
    <div class="room-block">
        <h2 class="school">{school}</h2>
        <h3 class="exam">{exam}</h3>
        <h4 class="title">Seat Arrangement</h4>
        <h4 class="room">Room No. - {room.get("roomNo","")}</h4>
        {table_html}
    </div>
    """

def build_html(data: Dict[str, Any]) -> str:
    school = data.get("schoolName", "")
    exam = data.get("examName", "")
    rooms = data.get("roomDetails", [])

    blocks = [render_room_block(school, exam, r) for r in rooms]

    pages = []
    for i in range(0, len(blocks), 2):
        top_block = blocks[i]
        bottom_block = blocks[i + 1] if i + 1 < len(blocks) else ""
        page_html = f"""
        <section class='page'>
            {top_block}
            {f"<div class='separator'><span class='scissors'>✂</span></div>" if bottom_block else ""}
            {bottom_block}
        </section>
        """
        pages.append(page_html)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Room Seating</title>
<style>
  @page {{ size: A4; margin: 1in; }}

  body {{ font-family: Arial, sans-serif; color: #111; margin:0; padding:0; }}

  .page {{
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      height: 100vh;
      break-after: page;
  }}

  .room-block {{
      text-align: center;
      flex: 1;
      display: flex;
      flex-direction: column;
      justify-content: center;
      margin: 0;
  }}

  .school {{ font-size: 20px; font-weight: bold; margin: 2px 0; }}
  .exam {{ font-size: 16px; font-weight: 600; margin: 2px 0; }}
  .title, .room {{ font-size: 14px; font-weight: 600; margin: 2px 0; }}

  .row {{
      display: flex;
      justify-content: space-between;
      gap: 2%;
      padding: 0 2%;
  }}
  .half {{
      width: 48%;
  }}

  .seating {{
      width: 100%;
      max-width: 100%;
      border-collapse: collapse;
      margin: 5px 0;
      table-layout: fixed;
      word-wrap: break-word;
  }}
  .seating th, .seating td {{
    border: 1px solid #000;
    text-align: center;
    padding: 4px;
    font-size: 12px;
  }}

  .separator {{
      border-top: 1px dashed #000;
      width: 100%;
      margin: 0 auto;
      position: relative;
  }}
  .scissors {{
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
      top: -12px;
      font-size: 14px;
      background: #fff;
      padding: 0 4px;
  }}
</style>
</head>
<body>
{''.join(pages)}
</body>
</html>"""

def html_to_pdf(html: str, pdf_path: str):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context()
        page = context.new_page()
        page.set_content(html, wait_until="load")
        page.pdf(
            path=pdf_path,
            format="A4",
            margin={"top": ".75in", "right": ".75in", "bottom": ".75in", "left": ".75in"},
            print_background=True,
        )
        browser.close()

def main():
    data = load_json("data/usr_data.json")
    html = build_html(data)

    print("Choose save location:")
    print("1. Desktop")
    print("2. Documents")
    print("3. Custom Path")
    choice = input("Enter option (1/2/3): ").strip()

    home = Path.home()
    file_name = "Room Wise Seat Plan.pdf"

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
        html_to_pdf(html, str(save_path))
        print(f"PDF saved to {save_path}")
    except Exception as e:
        print(f"Error saving PDF: {e}")

if __name__ == "__main__":
    main()
