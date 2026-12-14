"""Komentoriviversion käynnistyspiste."""

from app import App
from console_io import ConsoleIO
from tietokanta import Tietokanta
from tulostus import Tulostus


def main():
    """Luo sovelluksen riippuvuudet ja käynnistää komentorivisovelluksen."""
    console_io = ConsoleIO()
    tietokanta = Tietokanta()
    tulostus = Tulostus(console_io)
    app = App(console_io, tietokanta, tulostus)
    app.run()


if __name__ == "__main__":
    main()
