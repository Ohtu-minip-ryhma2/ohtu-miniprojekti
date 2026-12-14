"""Testikäyttöön tarkoitettu IO-rajapinnan korvike."""

from io import StringIO


class StubIO:
    """Tallentaa testisyötteet, tulosteet ja BibTeX-sisällön muistissa."""

    def __init__(self, inputs=None, stream=None):
        self.inputs = inputs if inputs is not None else []
        self.outputs = []
        self.stream = stream if stream is not None else StringIO()
        self.cit_dicts = []  # Lista, johon tallennetaan luodut viitedictit testeihin
        self.last_prompt = None

    def write(self, value):
        """Tallentaa sovelluksen tulosteen tarkistamista varten."""
        self.outputs.append(value)

    def add_input(self, value):
        """Lisää seuraavan sovellukselle annettavan syötteen."""
        self.inputs.append(value)

    def read(self, prompt):
        """Palauttaa seuraavan syötteen tai nostaa virheen syötteiden loputtua."""
        self.last_prompt = prompt
        if len(self.inputs) > 0:
            return self.inputs.pop(0)
        raise RuntimeError(f"No more inputs available in StubIO (prompt: '{prompt}').")

    def give_stream(self):
        """Palauttaa BibTeX-viennin muistissa olevan streamin."""
        return self.stream

    def get_outputs(self):
        """Palauttaa tallennetut tulosteet."""
        return self.outputs

    def create_dict_for_testing_citation(self, citation):
        """Tallentaa testiviitteen odotusarvon myöhempiä tarkistuksia varten."""
        self.cit_dicts.append(citation)

    def get_citation_dict(self, number_of_dict):
        """Palauttaa viitteen tulosteen mukaisella 1-pohjaisella numerolla."""
        # Palautetaan viitedict sillä numerolla mitä haetaan (1-pohjainen indeksi,
        # jotta se vastaa tulosteen numerointia [1], [2], ...).
        index = int(number_of_dict) - 1
        if index < 0 or index >= len(self.cit_dicts):
            raise IndexError(
                f"Testiviitettä numerolla {number_of_dict} ei löydy "
                f"(tallennettu {len(self.cit_dicts)} kpl)."
            )
        return self.cit_dicts[index]
