import sys
import os

# Garante que o pacote src seja encontrado ao rodar como script
sys.path.insert(0, os.path.dirname(__file__))

from src.ui.main_window import MainWindow


def main() -> None:
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
