"""Komentorivisovelluksen viitteiden käsittely ja käyttäjän syötteet."""

import re
import sys

from doi_haku import DoiHaku


class App:
    """Käsittelee käyttöliittymän komennot ja viitteiden elinkaaren."""

    HAKUKENTAT = ["type", "author", "title", "year", "publisher", "pages", "tags"]
    VIITETYYPIT = ("article", "book", "misc")

    def __init__(self, io, tietokanta, tulostus):
        self.io = io
        self.tietokanta = tietokanta
        self.tulostus = tulostus

    def run(self):
        """Pääsilmukka, joka kysyy komentoja kunnes käyttäjä lopettaa"""
        while True:
            command = self.io.read(
                "(lisää) viite, (doi) lisää DOI-tunnisteella, \n"
                "(muokkaa) viitettä, (poista) viite, \n"
                "(tulosta) viiteluettelo, (suodata) viitteitä tai luo (bib) tiedosto. \n"
                "(exit/enter) lopettaa: "
            )
            # Tyhjä komento lopettaa ohjelman
            if not command:
                break

            if command == "lisää":
                viite = self.lisaa_viite()
                try:
                    self.tietokanta.lisaa_viite(viite)
                    self.io.write("Viitteen tiedot hyväksytty.")
                except Exception as e:
                    self.io.write(f"Virhe lisättäessä viitettä: {e}")

            elif command == "doi":
                try:
                    viite = self.lisaa_viite_doilla()

                    if viite is not None:
                        self.tietokanta.lisaa_viite(viite)
                        self.io.write("Viitteen tiedot hyväksytty.")

                except Exception as e:
                    self.io.write(f"Virhe lisättäessä DOI-viitettä: {e}")

            elif command == "tulosta":
                try:
                    viitteet = self.tietokanta.hae_viitteet()
                    self.tulostus.tulosta_viitteet(viitteet)
                except Exception as e:
                    self.io.write(f"Virhe tulostaessa viitteitä: {e}")

            elif command == "suodata":
                try:
                    kentta = self.kysy_hakukentta()
                    hakutermi = self.kysy_pakollinen("Hakutermi:")
                    viitteet = self.tietokanta.hae_viitteet()
                    self.tulostus.tulosta_viitteet(viitteet, kentta, hakutermi)
                except Exception as e:
                    self.io.write(f"Virhe suodattaessa viitteitä: {e}")

            elif command == "bib":
                try:
                    nimi = self.kysy_pakollinen("Tiedoston nimi (ilman .bib): ")
                    self.tulostus.luo_bib(nimi, self.tietokanta)
                except Exception as e:
                    self.io.write(f"Virhe tulostettaessa bib-tiedostoa: {e}")

            elif command == "muokkaa":
                try:
                    self.muokkaa_viite()
                except Exception as e:
                    self.io.write(f"Virhe muokattaessa viitettä: {e}")

            elif command == "poista":
                try:
                    self.poista_viite()
                except Exception as e:
                    self.io.write(f"Virhe poistettaessa viitettä: {e}")

            elif command == "exit":
                sys.exit()

            else:
                self.io.write("Tuntematon komento")

    def kysy_tyyppi(self):
        """Kysytään viitteen tyyppi, oletuksena article."""
        while True:
            tyyppi = (
                self.io.read("Viitteen tyyppi (article, book, misc) [article]: ")
                .strip()
                .lower()
            )

            if not tyyppi:
                return "article"

            if tyyppi in self.VIITETYYPIT:
                return tyyppi

            tyypit = ", ".join(self.VIITETYYPIT)
            self.io.write(
                f"Virhe: Tuntematon viitteen tyyppi. Sallitut tyypit: {tyypit}."
            )

    def kysy_pakollinen(self, kysymys):
        """Kysytään tietoja kunnes tulee kelvollinen syöte."""
        while True:
            vastaus = self.io.read(kysymys).strip()

            if vastaus:
                return vastaus

            self.io.write("Virhe: Kenttä ei voi olla tyhjä.")

    def kysy_vuosi(self):
        """Kysytään vuosilukua, kunnes oikea muoto."""
        while True:
            vuosi = self.io.read("Vuosi: ").strip()

            if len(vuosi) == 4 and vuosi.isascii() and vuosi.isdigit():
                return int(vuosi)

            self.io.write("Virhe: Vuoden täytyy olla nelinumeroinen luku.")

    def kysy_tagit(self):
        """Kysytään vapaaehtoiset tagit pilkulla eroteltuna."""
        vastaus = self.kysy_vapaaehtoinen("Tagit (pilkulla eroteltuna): ")

        # Poistetaan ylimääräiset välilyönnit ja tyhjät tagit
        tagit = [tagi.strip().lower() for tagi in vastaus.split(",") if tagi.strip()]

        return tagit

    def kysy_vapaaehtoinen(self, kysymys):
        """Kysytään tieto, jonka voi jättää tyhjäksi"""
        return self.io.read(kysymys).strip()

    def kysy_sivunumerot(self):
        """Kysytään vapaaehtoiset sivunumerot."""
        while True:
            pages = self.kysy_vapaaehtoinen(
                "Sivunumerot (esim. 10-25 tai 10-25, 30-32): "
            )

            if not pages:
                return ""

            osat = [self.tarkista_sivuformaatti(osa) for osa in pages.split(",")]

            if None not in osat:
                return ", ".join(osat)

            self.io.write("Virhe: Anna kelvollinen sivunumero tai sivuväli.")

    def tarkista_sivuformaatti(self, osa):
        """Normalisoi sivunumeron tai -välin; virheellisessä muodossa palauttaa None."""

        osa = osa.strip()

        if re.fullmatch(r"[0-9]+", osa):
            return osa

        valit = re.fullmatch(r"([0-9]+)\s*[-–]{1,2}\s*([0-9]+)", osa)

        if valit:
            alku, loppu = valit.groups()

            if int(alku) <= int(loppu):
                return f"{alku}--{loppu}"

        return None

    def kysy_hakukentta(self):
        """Kysytään hakukenttää kunnes käyttäjä antaa sallitun kentän."""

        while True:
            kentta = (
                self.io.read(
                    "Minkä kentän mukaan haet? "
                    "(type, author, title, year, publisher, pages, tags): "
                )
                .strip()
                .lower()
            )

            if kentta in self.HAKUKENTAT:
                return kentta

            kentat = ", ".join(self.HAKUKENTAT)
            self.io.write(f"Virhe: Tuntematon kenttä. Sallitut kentät: {kentat}")

    def kysy_doi_muokkauskentta(self):
        """Kysyy DOI-haun jälkeen muokattavan kentän ja palauttaa sen avaimen."""
        kentat = {
            "tyyppi": "type",
            "kirjoittajat": "author",
            "otsikko": "title",
            "vuosi": "year",
            "julkaisija": "publisher",
            "sivunumerot": "pages",
            "tagit": "tags",
        }

        while True:
            valinta = (
                self.io.read(
                    "Mitä haluat muokata? "
                    "(tyyppi, kirjoittajat, otsikko, vuosi, julkaisija, "
                    "sivunumerot, tagit): "
                )
                .strip()
                .lower()
            )

            if valinta in kentat:
                return kentat[valinta]

            self.io.write(
                "Virhe: Tuntematon kenttä. Valitse tyyppi, kirjoittajat, "
                "otsikko, vuosi, julkaisija, sivunumerot tai tagit."
            )

    def lisaa_viite(self):
        """Kysytään käyttäjältä pakolliset tiedot viitteeseen."""
        self.io.write("Lisätään uusi viite")

        viite_type = self.kysy_tyyppi()
        author = self.kysy_pakollinen("Kirjoittajat (erota nimet ',' merkillä): ")
        title = self.kysy_pakollinen("Otsikko: ")
        year = self.kysy_vuosi()
        publisher = self.kysy_pakollinen("Julkaisija: ")

        # Kysytään vapaaehtoiset tiedot
        self.io.write("Vapaaehtoiset kentät voi ohittaa painamalla Enteriä.")

        pages = self.kysy_sivunumerot()
        tags = self.kysy_tagit()

        # Kootaan annetut tiedot
        viite = {
            "type": viite_type,
            "author": author,
            "title": title,
            "year": year,
            "publisher": publisher,
            "pages": pages,
            "tags": tags,
        }

        return viite

    def valitse_viite(self):
        """Näytetään viitteet samalla numeroinnilla kuin tulosta-komennossa
           ja palautetaan käyttäjän valitsema viite. Id ei näy käyttäjälle."""
        viitteet = self.tulostus.jarjesta_viitteet(self.tietokanta.hae_viitteet())

        if not viitteet:
            self.io.write("Viitteitä ei löydy")
            return None

        self.tulostus.tulosta_viitteet(viitteet)
        valinta = self.kysy_pakollinen("Viitteen numero: ")

        if valinta.isdigit() and 1 <= int(valinta) <= len(viitteet):
            return viitteet[int(valinta) - 1]

        self.io.write("Virhe: Tuntematon viitteen numero.")
        return None

    def _muokkaa_kenttaa(self, viite, kentta):
        """Käytetään samoja kysymyksiä kuin viitettä lisättäessä,
           jolloin myös tarkistukset ovat samat"""
        if kentta == "type":
            viite["type"] = self.kysy_tyyppi()
        elif kentta == "author":
            viite["author"] = self.kysy_pakollinen(
                "Kirjoittajat (erota nimet ',' merkillä): "
            )
        elif kentta == "title":
            viite["title"] = self.kysy_pakollinen("Otsikko: ")
        elif kentta == "year":
            viite["year"] = self.kysy_vuosi()
        elif kentta == "publisher":
            viite["publisher"] = self.kysy_pakollinen("Julkaisija: ")
        elif kentta == "pages":
            viite["pages"] = self.kysy_sivunumerot()
        elif kentta == "tags":
            viite["tags"] = self.kysy_tagit()

    def _tulosta_viitteen_tiedot(self, viite):
        """Tulostaa viitteen kentät DOI-tietojen tarkistusta varten."""
        tagit = (
            ", ".join(viite["tags"])
            if isinstance(viite.get("tags"), list)
            else (viite.get("tags") or "")
        )
        self.io.write(f"Tyyppi: {viite.get('type') or 'article'}")
        self.io.write(f"Kirjoittajat: {viite.get('author') or '-'}")
        self.io.write(f"Otsikko: {viite.get('title') or '-'}")
        self.io.write(f"Vuosi: {viite.get('year') or '-'}")
        self.io.write(f"Julkaisija: {viite.get('publisher') or '-'}")
        self.io.write(f"Sivunumerot: {viite.get('pages') or '-'}")
        self.io.write(f"Tagit: {tagit or '-'}")

    def muokkaa_viite(self):
        """Kysyy viitteen ja kentän, muokkaa tiedon sekä tallentaa päivityksen."""
        viite = self.valitse_viite()
        if viite is None:
            return

        kentta = self.kysy_hakukentta()
        self._muokkaa_kenttaa(viite, kentta)

        self.tietokanta.muokkaa_viite(viite["id"], viite)
        self.io.write("Viite päivitetty.")

    def poista_viite(self):
        """Poistaa valitun viitteen käyttäjän vahvistuksen jälkeen."""
        viite = self.valitse_viite()
        if viite is None:
            return

        vastaus = self.io.read("Haluatko varmasti poistaa viitteen? (k/e): ")

        if vastaus.strip().lower() == "k":
            self.tietokanta.poista_viite(viite["id"])
            self.io.write("Viite poistettu.")
        else:
            self.io.write("Poisto peruttu.")

    def kysy_doi(self):
        """Kysytään DOI-tunnistetta, kunnes muoto on kelvollinen."""
        while True:
            doi = self.kysy_pakollinen("Anna DOI-tunniste: ")

            # Poistetaan mahdollinen DOI-linkin alku
            doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi, flags=re.IGNORECASE)

            # Tarkistetaan DOI-tunnisteen perusmuoto
            if re.fullmatch(r"10\.[0-9]{4,9}/\S+", doi):
                return doi

            self.io.write("Virhe: Anna kelvollinen DOI-tunniste.")

    def lisaa_viite_doilla(self):
        """Hakee viitteen DOI-tunnisteella ja pyytää käyttäjää hyväksymään tiedot."""
        doi = self.kysy_doi()

        self.io.write("Haetaan viitteen tietoja...")

        # Haetaan tiedot
        try:
            haku = DoiHaku()
            tiedot = haku.anna_tiedot(doi)
        except Exception:
            self.io.write("Virhe: DOI-haku epäonnistui.")
            return None

        if not tiedot:
            self.io.write("Virhe: Viitettä ei löytynyt.")
            return None

        # Muutetaan kirjoittajalista merkkijonoksi
        author = ", ".join(tiedot.get("author") or [])
        title = tiedot.get("title")
        year = tiedot.get("year")
        publisher = tiedot.get("publisher")

        tyyppi = tiedot.get("type")

        if tyyppi == "journal-article":
            viite_type = "article"
        elif tyyppi == "book":
            viite_type = "book"
        else:
            viite_type = "misc"

        viite = {
            "type": viite_type,
            "author": author,
            "title": title,
            "year": year,
            "publisher": publisher,
            "pages": "",
            "tags": [],
        }

        while True:
            self.io.write("Viitteen tiedot löydetty:")
            self._tulosta_viitteen_tiedot(viite)
            valinta = (
                self.io.read("Hyväksytkö viitteen? kyllä (k), ei (e), muokkaa (m): ")
                .strip()
                .lower()
            )

            if valinta == "k":
                if not viite["author"]:
                    viite["author"] = self.kysy_pakollinen("Kirjoittajat: ")
                if not viite["title"]:
                    viite["title"] = self.kysy_pakollinen("Otsikko: ")
                if not viite["year"]:
                    viite["year"] = self.kysy_vuosi()
                if not viite["publisher"]:
                    viite["publisher"] = self.kysy_pakollinen("Julkaisija: ")

                self.io.write("Vapaaehtoiset kentät voi ohittaa painamalla Enteriä.")
                viite["pages"] = self.kysy_sivunumerot()
                viite["tags"] = self.kysy_tagit()
                return viite
            if valinta == "e":
                self.io.write("Viitettä ei lisätty.")
                return None
            if valinta == "m":
                kentta = self.kysy_doi_muokkauskentta()
                self._muokkaa_kenttaa(viite, kentta)
            else:
                self.io.write("Virhe: Anna k, e tai m.")
