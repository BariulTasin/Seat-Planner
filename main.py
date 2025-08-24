from managers import editReview as editReviewManager
from managers import inputNewData as seatPlanManager
from export import exportRooms, exportSummary, exportToken
from export import tokenJsonCreator
import sys

# ---------- CLI Colors ----------
BOLD = "\033[1m"
DIM = "\033[2m"
OK = "\033[32m"
WARN = "\033[33m"
ERR = "\033[31m"
RESET = "\033[0m"
SEPARATOR = "=" * 50

def heading(text: str):
    print(f"\n{BOLD}{text}{RESET}")

def menu_option(num, desc):
    print(f"{OK}{num}. {RESET}{desc}")

def pause():
    input(f"\n{DIM}Press Enter to return to Main Menu...{RESET}")

def main():
    print(f"{SEPARATOR}")
    heading("Tasinix™️ Seat Plan Manager v1.0")
    print(f"{DIM}Developed by S. M. Bariul Kahar Tasin{RESET}")
    print(f"{SEPARATOR}\n")

    while True:
        heading("Main Menu")
        menu_option(1, "Input Seat Plan Data (previous will be lost)")
        menu_option(2, "Edit / Review Seat Plan")
        menu_option(3, "Export Room Wise Seat Plan")
        menu_option(4, "Export Summary")
        menu_option(5, "Export Tokens")
        menu_option(6, "Exit")

        choice = input(f"\n{BOLD}Enter your choice (1-6): {RESET}").strip()

        if choice == "1":
            try:
                seatPlanManager.main()
                continue
            except Exception as e:
                print(f"{ERR}Error: {e}{RESET}")

        elif choice == "2":
            try:
                editReviewManager.main()
                continue
            except Exception as e:
                print(f"{ERR}Error: {e}{RESET}")

        elif choice == "3":
            try:
                exportRooms.main()
                continue
            except Exception as e:
                print(f"{ERR}Error: {e}{RESET}")

        elif choice == "4":
            try:
                exportSummary.main()
                continue
            except Exception as e:
                print(f"{ERR}Error: {e}{RESET}")

        elif choice == "5":
            try:
                tokenJsonCreator.main()
                exportToken.main()
                continue
            except Exception as e:
                print(f"{ERR}Error: {e}{RESET}")

        elif choice == "6":
            print(f"{OK}Exiting... Goodbye!{RESET}")
            sys.exit(0)

        else:
            print(f"{WARN}Invalid choice. Please select a number from 1 to 6.{RESET}")

if __name__ == "__main__":
    main()
