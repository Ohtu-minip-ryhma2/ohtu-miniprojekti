"""Crossref-palvelusta tehtävät DOI-metatietohaun toiminnot."""

from crossref.restful import Etiquette, Works


class DoiHaku:
    """
    Hakee DOI-tietoja crossrefapi-kirjastolla.

    Crossrefin Etiquette-tiedot tunnistavat ohjelman ja sen ylläpitäjän.
    """

    def __init__(self):
        self.etiq = Etiquette(
            "JYU Student project, group 2",
            "0.0.1",
            "https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti",
            "jeremias.jt.kalmari@student.jyu.fi",
        )
        self.wrk = Works(etiquette=self.etiq)
        self.tulos = None

    def anna_tiedot(self, tunniste):
        """Hakee DOI-tunnisteen metatiedot ja palauttaa sovelluksen viitesanakirjan."""
        self.tulos = self.wrk.doi(tunniste)

        if self.tulos is None:
            return None

        # 1. Kirjoittajat (yhdistetään etunimi ja sukunimi)
        authors = [
            f"{a.get('given', '')} {a.get('family', '')}".strip()
            for a in self.tulos.get("author", [])
        ]

        # 2. Otsikko (Crossref palauttaa otsikon listana)
        titles = self.tulos.get("title", [])
        title = titles[0] if titles else None

        # 3. Vuosi (haetaan ensisijaisesti 'issued'-kentästä, varalla 'published')
        date_parts = self.tulos.get("issued", {}).get("date-parts") or self.tulos.get(
            "published", {}
        ).get("date-parts")
        year = date_parts[0][0] if date_parts and date_parts[0] else None

        # 4. Julkaisija ja artikkelin tyyppi
        publisher = self.tulos.get("publisher")
        article_type = self.tulos.get("type")

        return {
            "author": authors,
            "title": title,
            "year": year,
            "publisher": publisher,
            "type": article_type,
        }
