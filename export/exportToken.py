import json
from pathlib import Path
from typing import Dict, Any, List
from playwright.sync_api import sync_playwright
import threading
import time
import sys

# --- Logo file path as file URI ---
logo_file = Path(__file__).parent / "logo.png"
if not logo_file.exists():
    raise FileNotFoundError(f"Logo file not found: {logo_file}")

logo_url = logo_file.as_uri()  # e.g., file:///C:/Projects/export/logo.png
html_img_tag = f'<img src="{logo_url}" alt="Logo" class="logo">'

# --- Load JSON ---
json_file = Path("export/token.json")
if not json_file.exists():
    raise FileNotFoundError(f"JSON file not found: {json_file}")

data = json.loads(json_file.read_text(encoding="utf-8"))
school_name = data["schoolName"]
exam_name = data["examName"]
room_data = data["roomNumbers"]

# --- Token builder ---
def build_tokens(room_data: List[Dict[str, Any]]) -> List[str]:
    tokens_html = []
    for room in room_data:
        for room_no, token_list in room.items():
            for token_dict in token_list:
                for _, details in token_dict.items():
                    table_rows = ""
                    for entry in details:
                        class_sections = entry["class/Section"]
                        rolls = entry["rolls"]
                        for i, sec in enumerate(class_sections):
                            table_rows += f"""
                                <tr>
                                    <td>{room_no}</td>
                                    <td>{sec}</td>
                                    <td>{rolls[i]}</td>
                                </tr>
                            """
                    token_html = f"""
                    <div class="token">
                        <div class="header">
                            {html_img_tag}
                            <div class="title">
                                <h2>{school_name}</h2>
                                <p>{exam_name}</p>
                            </div>
                        </div>
                        <table>
                            <thead>
                                <tr>
                                    <th>Room</th>
                                    <th>Class / Section</th>
                                    <th>Roll</th>
                                </tr>
                            </thead>
                            <tbody>
                                {table_rows}
                            </tbody>
                        </table>
                    </div>
                    """
                    tokens_html.append(token_html)
    return tokens_html

tokens = build_tokens(room_data)

# --- HTML template ---
def make_html(tokens: List[str]) -> str:
    rows_html = ""
    for i in range(0, len(tokens), 2):
        row_tokens = tokens[i:i+2]
        row_html = "<div class='row'>" + "".join(f"<div class='grid-item'>{t}</div>" for t in row_tokens) + "</div>"
        rows_html += row_html
        rows_html += "<div class='cut-line'></div>"

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        @page {{
            size: A4;
            margin: 5mm;
        }}
        body {{
            font-family: Arial, sans-serif;
            font-size: 11px;
            margin: 0;
            padding: 0;
        }}
        .row {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin-bottom: 5px;
            page-break-inside: avoid;
            position: relative;
        }}
        .grid-item {{
            box-sizing: border-box;
            page-break-inside: avoid;
        }}
        .row .grid-item:first-child {{
            border-right: 1px dashed #999;
            padding-right: 10px;
        }}
        .token {{
            border: 1px solid #ccc;
            border-radius: 8px;
            margin-top: 12px;
            padding: 15px;
            margin-bottom: 12px;
            margin-right: 10px;
            margin-left: 5px;
            background: #fff;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            display: flex;
            flex-direction: column;
            justify-content: flex-start;
            box-sizing: border-box;
        }}
        .header {{
            display: flex;
            align-items: center;
            margin-bottom: 6px;
            border-bottom: 1px solid #ddd;
            padding-bottom: 3px;
        }}
        .logo {{
            width: 35px;
            margin-right: 10px;
            margin-bottom: 3px;
        }}
        .title h2 {{
            margin: 0;
            font-size: 12px;
        }}
        .title p {{
            margin: 0;
            font-size: 10px;
            color: #555;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 5px;
        }}
        th, td {{
            border: 1px solid #aaa;
            padding: 4px 6px;
            text-align: center;
        }}
        th {{
            background: #f7f7f7;
        }}
        .cut-line {{
            border-top: 1px dashed #999;
            margin: 5px 0;
        }}
    </style>
</head>
<body>
    {rows_html}
</body>
</html>"""

# --- PDF export ---
def export_pdf(html_content: str, output_file: Path):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(html_content, wait_until="domcontentloaded")
        page.pdf(
            path=str(output_file),
            format="A4",
            margin={"top": "5mm", "bottom": "5mm", "left": "5mm", "right": "5mm"},
            print_background=True
        )
        browser.close()

# --- CLI spinner ---
def cli_spinner(stop_event):
    while not stop_event.is_set():
        for char in "|/-\\":
            sys.stdout.write(f"\rGenerating PDF... {char}")
            sys.stdout.flush()
            time.sleep(0.1)
    sys.stdout.write("\rPDF generation complete!   \n")

# --- Main ---
def main():
    html_content = make_html(tokens)

    # Save HTML file
    html_save_path = Path(__file__).parent / "SeatToken.html"
    html_save_path.write_text(html_content, encoding="utf-8")
    print(f"HTML saved to {html_save_path}")

    print("Choose save location for PDF:")
    print("1. Desktop")
    print("2. Documents")
    print("3. Custom Path")
    choice = input("Enter option (1/2/3): ").strip()

    home = Path.home()
    file_name = "Seat Token.pdf"

    if choice == "1":
        save_path = home / "Desktop" / file_name
    elif choice == "2":
        save_path = home / "Documents" / file_name
    elif choice == "3":
        custom = input("Enter full path to save (including filename): ").strip()
        save_path = Path(custom)
        save_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        print("Invalid option. Exiting.")
        return

    stop_event = threading.Event()
    spinner_thread = threading.Thread(target=cli_spinner, args=(stop_event,))
    pdf_thread = threading.Thread(target=export_pdf, args=(html_content, save_path))

    spinner_thread.start()
    pdf_thread.start()

    pdf_thread.join()
    stop_event.set()
    spinner_thread.join()

    print(f"\nPDF saved to {save_path}\n")

if __name__ == "__main__":
    main()
