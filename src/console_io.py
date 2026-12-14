"""Konsolipohjainen syöte- ja tulostusrajapinta."""


class ConsoleIO:
    """Tarjoaa App-luokalle konsolin kautta toimivan IO-rajapinnan."""

    def write(self, value):
        """Tulostaa viestin konsoliin."""
        print(value)

    def read(self, prompt):
        """Lukee käyttäjän syötteen annetun kehotteen jälkeen."""
        return input(prompt)

    def give_stream(self):
        """Palauttaa BibTeX-vientiin käytettävän streamin, jos sellainen on."""
        return None
