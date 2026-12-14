"""Pytest-testit komentorivisovellukselle, tietokannalle ja tulostukselle."""

import sqlite3
from unittest.mock import Mock, patch

from app import App
from doi_haku import DoiHaku
from stub_io import StubIO
from tietokanta import Tietokanta
from tulostus import Tulostus


class TestApp:
    """Testaa syötteiden validointia ja komentorivisovelluksen käyttötilanteita."""

    def test_yksi_tagi(self):
        """Hyväksyy yhden tagin ja normalisoi sen pienaakkosiksi."""
        # Testataan yhden tagin syöttäminen
        io = StubIO(["Python"])
        app = App(io, None, None)

        assert app.kysy_tagit() == ["python"]

    def test_useita_tageja(self):
        """Erottaa pilkulla annetut tagit omiksi arvoikseen."""
        # Testataan usean tagin syöttäminen
        io = StubIO(["Python, Testaus"])
        app = App(io, None, None)

        assert app.kysy_tagit() == ["python", "testaus"]

    def test_tyhjat_tagit(self):
        """Palauttaa tyhjän listan, kun käyttäjä ohittaa tagit."""
        # Testataan tagien ohittaminen
        io = StubIO([""])
        app = App(io, None, None)

        assert app.kysy_tagit() == []

    def test_tagien_valilyonnit(self):
        """Poistaa ylimääräiset välilyönnit tageista."""
        # Testataan ylimääräisten välilyöntien poistaminen
        io = StubIO([" Python , Testaus "])
        app = App(io, None, None)

        assert app.kysy_tagit() == ["python", "testaus"]

    def test_tyhja_tagi_listassa(self):
        """Ohittaa tyhjät arvot tagilistassa."""
        # Testataan tyhjien tagien poistaminen
        io = StubIO(["python,,testaus"])
        app = App(io, None, None)

        assert app.kysy_tagit() == ["python", "testaus"]

    def test_yksi_sivunumero(self):
        """Hyväksyy yksittäisen sivunumeron."""
        # Testataan yksittäinen sivunumero
        io = StubIO(["15"])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == "15"

    def test_sivuvali(self):
        """Muuntaa sivuvälin BibTeX-muotoon."""
        # Testataan sivuvälin muuttaminen BibTeX-muotoon
        io = StubIO(["10-25"])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == "10--25"

    def test_bibtex_sivuvali(self):
        """Säilyttää valmiiksi BibTeX-muotoisen sivuvälin."""
        # Testataan valmiiksi oikeassa muodossa oleva sivuväli
        io = StubIO(["10--25"])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == "10--25"

    def test_tyhjat_sivunumerot(self):
        """Hyväksyy sivunumeroiden ohittamisen."""
        # Testataan sivunumeroiden ohittaminen
        io = StubIO([""])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == ""

    def test_virheellinen_sivuvali(self):
        """Hylkää laskevan sivuvälin ja hyväksyy seuraavan kelvollisen syötteen."""
        # Annetaan ensin virheellinen ja sitten oikea sivuväli
        io = StubIO(["25-10", "10-25"])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == "10--25"
        assert "Virhe: Anna kelvollinen sivunumero tai sivuväli." in io.get_outputs()

    def test_virheellinen_sivunumero(self):
        """Hylkää tekstimuotoisen sivunumeron ja hyväksyy kelvollisen syötteen."""
        # Annetaan ensin tekstiä ja sitten oikea sivunumero
        io = StubIO(["abc", "15"])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == "15"
        assert "Virhe: Anna kelvollinen sivunumero tai sivuväli." in io.get_outputs()

    def test_vapaaehtoinen_kentta(self):
        """Sallii vapaaehtoisen kentän jättämisen tyhjäksi."""
        # Testataan vapaaehtoisen kentän ohittaminen
        io = StubIO([""])
        app = App(io, None, None)

        assert app.kysy_vapaaehtoinen("Testi: ") == ""

    def test_viite_vapaaehtoisilla_kentilla(self):
        """Muodostaa viitteen pakollisista ja annetuista vapaaehtoisista kentistä."""
        # Testataan viitteen muodostaminen kaikilla tiedoilla
        io = StubIO(
            [
                "",
                "Maija Meikäläinen",
                "Testiartikkeli",
                "2026",
                "Testijulkaisu",
                "10-25",
                "Python, Testaus",
            ]
        )

        app = App(io, None, None)
        viite = app.lisaa_viite()

        assert viite == {
            "type": "article",
            "author": "Maija Meikäläinen",
            "title": "Testiartikkeli",
            "year": 2026,
            "publisher": "Testijulkaisu",
            "pages": "10--25",
            "tags": ["python", "testaus"],
        }

    def test_viite_ilman_vapaaehtoisia_kenttia(self):
        """Muodostaa viitteen, kun sivunumerot ja tagit ohitetaan."""
        # Testataan viitteen muodostaminen vain pakollisilla tiedoilla
        io = StubIO(
            [
                "book",
                "Maija Meikäläinen",
                "Testiartikkeli",
                "2026",
                "Testijulkaisu",
                "",
                "",
            ]
        )

        app = App(io, None, None)
        viite = app.lisaa_viite()

        assert viite["type"] == "book"
        assert viite["pages"] == ""
        assert viite["tags"] == []

    def test_tyyppi_oletuksena_article(self):
        """Valitsee artikkelin oletustyypiksi tyhjällä syötteellä."""
        io = StubIO([""])
        app = App(io, None, None)

        assert app.kysy_tyyppi() == "article"

    def test_tyyppi_sallitut_arvot(self):
        """Hyväksyy sallitut viitetyypit kirjainkoosta riippumatta."""
        for syote, odotettu in [
            ("article", "article"),
            ("BOOK", "book"),
            (" misc ", "misc"),
        ]:
            io = StubIO([syote])
            app = App(io, None, None)
            assert app.kysy_tyyppi() == odotettu

    def test_virheellinen_tyyppi(self):
        """Pyytää uuden viitetyypin virheellisen valinnan jälkeen."""
        io = StubIO(["inproceedings", "misc"])
        app = App(io, None, None)

        assert app.kysy_tyyppi() == "misc"
        assert (
            "Virhe: Tuntematon viitteen tyyppi. Sallitut tyypit: article, book, misc."
            in io.get_outputs()
        )

    def test_pakollinen_kentta(self):
        """Palauttaa kelvollisen arvon pakollisesta kentästä."""
        # Testataan kelvollinen syöte
        io = StubIO(["Maija Meikäläinen"])
        app = App(io, None, None)

        assert app.kysy_pakollinen("Kirjoittaja: ") == "Maija Meikäläinen"

    def test_tyhja_pakollinen_kentta(self):
        """Hylkää tyhjän pakollisen kentän ja pyytää uuden arvon."""
        # Testataan tyhjän syötteen hylkääminen
        io = StubIO(["", "Maija"])
        app = App(io, None, None)

        assert app.kysy_pakollinen("Kirjoittaja: ") == "Maija"
        assert "Virhe: Kenttä ei voi olla tyhjä." in io.get_outputs()

    def test_pakollinen_kentta_valilyonneilla(self):
        """Hylkää pelkistä välilyönneistä koostuvan pakollisen arvon."""
        # Testataan pelkkien välilyöntien hylkääminen
        io = StubIO(["   ", "Maija"])
        app = App(io, None, None)

        assert app.kysy_pakollinen("Kirjoittaja: ") == "Maija"
        assert "Virhe: Kenttä ei voi olla tyhjä." in io.get_outputs()

    def test_kelvollinen_vuosi(self):
        """Hyväksyy nelinumeroisen vuosiluvun kokonaislukuna."""
        # Testataan oikean vuosiluvun hyväksyminen
        io = StubIO(["2026"])
        app = App(io, None, None)

        assert app.kysy_vuosi() == 2026

    def test_virheellinen_vuoden_pituus(self):
        """Hylkää liian lyhyet ja pitkät vuosiluvut."""
        # Testataan liian lyhyt ja liian pitkä vuosiluku
        io = StubIO(["26", "20260", "2026"])
        app = App(io, None, None)

        assert app.kysy_vuosi() == 2026
        assert (
            io.get_outputs().count("Virhe: Vuoden täytyy olla nelinumeroinen luku.")
            == 2
        )

    def test_vuosi_sisaltaa_kirjaimia(self):
        """Hylkää vuosiluvun, joka sisältää muita kuin numeroita."""
        # Testataan kirjaimia sisältävän vuosiluvun hylkääminen
        io = StubIO(["20ab", "2026"])
        app = App(io, None, None)

        assert app.kysy_vuosi() == 2026
        assert "Virhe: Vuoden täytyy olla nelinumeroinen luku." in io.get_outputs()

    def test_kelvollinen_doi(self):
        """Hyväksyy DOI-tunnisteen ilman URL-etuliitettä."""
        io = StubIO(["10.1684/ejd.2026.5168"])
        app = App(io, None, None)

        assert app.kysy_doi() == "10.1684/ejd.2026.5168"

    def test_doi_linkkina(self):
        """Poistaa doi.org-URL-etuliitteen ennen tunnisteen palauttamista."""
        io = StubIO(["https://doi.org/10.1684/ejd.2026.5168"])
        app = App(io, None, None)

        assert app.kysy_doi() == "10.1684/ejd.2026.5168"

    def test_virheellinen_doi(self):
        """Pyytää uuden tunnisteen virheellisen DOI-syötteen jälkeen."""
        io = StubIO(["abc", "10.1684/ejd.2026.5168"])
        app = App(io, None, None)

        assert app.kysy_doi() == "10.1684/ejd.2026.5168"
        assert "Virhe: Anna kelvollinen DOI-tunniste." in io.get_outputs()

    def test_tyhja_doi(self):
        """Hylkää tyhjän DOI-syötteen ja kysyy tunnisteen uudelleen."""
        io = StubIO(["", "10.1684/ejd.2026.5168"])
        app = App(io, None, None)

        assert app.kysy_doi() == "10.1684/ejd.2026.5168"
        assert "Virhe: Kenttä ei voi olla tyhjä." in io.get_outputs()

    @patch("app.DoiHaku")
    def test_viitteen_lisaaminen_doilla(self, mock_haku):
        """Hakee DOI-tiedot, täydentää valinnaiset kentät ja palauttaa viitteen."""
        mock_haku.return_value.anna_tiedot.return_value = {
            "author": ["Matti Meikäläinen", "Aku Ankka"],
            "title": "Testiartikkeli",
            "year": 2026,
            "publisher": "Testijulkaisija",
            "type": "journal-article",
        }

        io = StubIO(["10.1234/testi", "k", "20-23", "ankka, hanhi"])
        app = App(io, None, None)

        viite = app.lisaa_viite_doilla()

        assert viite == {
            "type": "article",
            "author": "Matti Meikäläinen, Aku Ankka",
            "title": "Testiartikkeli",
            "year": 2026,
            "publisher": "Testijulkaisija",
            "pages": "20--23",
            "tags": ["ankka", "hanhi"],
        }
        outputs = io.get_outputs()
        assert outputs.index("Viitteen tiedot löydetty:") < outputs.index(
            "Tyyppi: article"
        )
        assert io.last_prompt == "Tagit (pilkulla eroteltuna): "

        mock_haku.return_value.anna_tiedot.assert_called_once_with("10.1234/testi")

    @patch("app.DoiHaku")
    def test_epaonnistunut_doi_haku(self, mock_haku):
        """Ilmoittaa käyttäjälle epäonnistuneesta DOI-hausta."""
        mock_haku.return_value.anna_tiedot.side_effect = Exception("Haku epäonnistui")

        io = StubIO(["10.1234/testi"])
        app = App(io, None, None)

        assert app.lisaa_viite_doilla() is None
        assert "Virhe: DOI-haku epäonnistui." in io.get_outputs()

    @patch("app.DoiHaku")
    def test_doi_viitetta_ei_loydy(self, mock_haku):
        """Ilmoittaa, kun DOI-haussa ei löydy viitettä."""
        mock_haku.return_value.anna_tiedot.return_value = None

        io = StubIO(["10.1234/testi"])
        app = App(io, None, None)

        assert app.lisaa_viite_doilla() is None
        assert "Virhe: Viitettä ei löytynyt." in io.get_outputs()

    @patch("app.DoiHaku")
    def test_doi_komento(self, mock_haku):
        """Tallentaa DOI-haulla hyväksytyn viitteen tietokantaan."""
        mock_haku.return_value.anna_tiedot.return_value = {
            "author": ["Matti Meikäläinen"],
            "title": "Testiartikkeli",
            "year": 2026,
            "publisher": "Testijulkaisija",
            "type": "journal-article",
        }

        io = StubIO(["doi", "10.1234/testi", "k", "", "", ""])
        tietokanta = Mock()
        app = App(io, tietokanta, None)

        app.run()

        tietokanta.lisaa_viite.assert_called_once_with(
            {
                "type": "article",
                "author": "Matti Meikäläinen",
                "title": "Testiartikkeli",
                "year": 2026,
                "publisher": "Testijulkaisija",
                "pages": "",
                "tags": [],
            }
        )

        assert "Viitteen tiedot hyväksytty." in io.get_outputs()

    @patch("app.DoiHaku")
    def test_doi_puuttuvat_tiedot(self, mock_haku):
        """Pyytää käyttäjältä puuttuvat pakolliset DOI-metatiedot."""
        mock_haku.return_value.anna_tiedot.return_value = {
            "author": [],
            "title": None,
            "year": None,
            "publisher": None,
            "type": "journal-article",
        }

        io = StubIO(
            [
                "10.1234/testi",
                "k",
                "Aku Ankka",
                "Testiartikkeli",
                "2026",
                "Ankkalinna",
                "",
                "",
            ]
        )

        app = App(io, None, None)

        assert app.lisaa_viite_doilla() == {
            "type": "article",
            "author": "Aku Ankka",
            "title": "Testiartikkeli",
            "year": 2026,
            "publisher": "Ankkalinna",
            "pages": "",
            "tags": [],
        }

    @patch("app.DoiHaku")
    def test_doi_kirjan_tyyppi(self, mock_haku):
        """Muuntaa Crossrefin kirjatiedon kirja-viitetyypiksi."""
        mock_haku.return_value.anna_tiedot.return_value = {
            "author": ["Aku Ankka"],
            "title": "Testikirja",
            "year": 2026,
            "publisher": "Ankkalinna",
            "type": "book",
        }

        io = StubIO(["10.1234/testi", "k", "", ""])
        app = App(io, None, None)

        assert app.lisaa_viite_doilla()["type"] == "book"

    @patch("app.DoiHaku")
    def test_doi_muu_viitetyyppi(self, mock_haku):
        """Muuntaa tuntemattoman Crossref-tyypin sekalaiseksi viitteeksi."""
        mock_haku.return_value.anna_tiedot.return_value = {
            "author": ["Aku Ankka"],
            "title": "Testijulkaisu",
            "year": 2026,
            "publisher": "Ankkalinna",
            "type": "report",
        }

        io = StubIO(["10.1234/testi", "k", "", ""])
        app = App(io, None, None)

        assert app.lisaa_viite_doilla()["type"] == "misc"

    @patch("app.DoiHaku")
    def test_doi_viitteen_hylkaaminen(self, mock_haku):
        """Jättää DOI-haetun viitteen tallentamatta käyttäjän hylätessä sen."""
        mock_haku.return_value.anna_tiedot.return_value = {
            "author": ["Aku Ankka"],
            "title": "Testiartikkeli",
            "year": 2026,
            "publisher": "Testijulkaisija",
            "type": "journal-article",
        }

        io = StubIO(["10.1234/testi", "e"])
        app = App(io, None, None)

        assert app.lisaa_viite_doilla() is None
        assert "Viitettä ei lisätty." in io.get_outputs()
        assert "Kirjoittajat: Aku Ankka" in io.get_outputs()

    @patch("app.DoiHaku")
    def test_doi_viitteen_muokkaaminen(self, mock_haku):
        """Sallii DOI-haulla saadun otsikon muokkaamisen ennen tallennusta."""
        mock_haku.return_value.anna_tiedot.return_value = {
            "author": ["Aku Ankka"],
            "title": "Alkuperäinen otsikko",
            "year": 2026,
            "publisher": "Testijulkaisija",
            "type": "journal-article",
        }

        io = StubIO(["10.1234/testi", "m", "otsikko", "Muokattu otsikko", "k", "", ""])
        app = App(io, None, None)

        viite = app.lisaa_viite_doilla()

        assert viite["title"] == "Muokattu otsikko"


class TestTietokantaJaTulostus:
    """Testaa tietokantatoimintoja, BibTeX-vientiä ja viitteiden tulostusta."""

    def test_tietokanta_tallentaa_ja_hakee_viitetyypin(self):
        """Tallentaa ja palauttaa eri viitetyypit tietokannasta."""
        db = Tietokanta(":memory:")
        db.lisaa_viite(
            {
                "type": "book",
                "author": "Matti Meikäläinen",
                "title": "Kirja",
                "year": 2024,
                "publisher": "Kustantaja",
                "pages": "10--20",
                "tags": ["testi"],
            }
        )
        db.lisaa_viite(
            {
                "type": "misc",
                "author": "Maija Meikäläinen",
                "title": "Sekalainen",
                "year": 2025,
                "publisher": "Julkaisija",
                "pages": "",
                "tags": [],
            }
        )

        viitteet = db.hae_viitteet()
        assert len(viitteet) == 2
        assert viitteet[0]["type"] == "book"
        assert viitteet[1]["type"] == "misc"
        db.sulje()

    def test_tietokanta_migroi_vanhan_taulun(self, tmp_path):
        """Lisää vanhaan viitetauluun puuttuvan oletustyypin."""
        db_path = tmp_path / "vanha.db"
        conn = sqlite3.connect(db_path)
        conn.execute("""
            CREATE TABLE viitteet (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                year INTEGER NOT NULL,
                publisher TEXT NOT NULL,
                pages TEXT,
                tags TEXT
            )
        """)
        conn.execute(
            "INSERT INTO viitteet (title, author, year, publisher) VALUES (?, ?, ?, ?)",
            ("Vanha artikkeli", "Aku Ankka", 2020, "Ankkalinnan tiede"),
        )
        conn.commit()
        conn.close()

        db = Tietokanta(str(db_path))
        viitteet = db.hae_viitteet()
        assert len(viitteet) == 1
        assert viitteet[0]["type"] == "article"
        db.sulje()

    def test_bib_tiedoston_luonti_kayttaa_viitetyyppia(self):
        """Kirjoittaa eri viitetyypit uniikeilla avaimilla BibTeX-sisältöön."""
        io = StubIO()
        db = Tietokanta(":memory:")
        tulostus = Tulostus(io)

        for tyyppi, otsikko in [
            ("article", "Artikkeli"),
            ("book", "Kirja"),
            ("misc", "Sekalainen"),
        ]:
            db.lisaa_viite(
                {
                    "type": tyyppi,
                    "author": "Matti Virtanen",
                    "title": otsikko,
                    "year": 2024,
                    "publisher": "Julkaisija",
                    "pages": "",
                    "tags": [],
                }
            )

        tulostus.luo_bib("testi", db)
        bib_sisalto = io.give_stream().getvalue()

        assert "@article{Mat2024," in bib_sisalto
        assert "@book{Mat2024_2," in bib_sisalto
        assert "@misc{Mat2024_3," in bib_sisalto
        db.sulje()

    def test_tulosta_viitteet_sisaltaa_viitetyypin(self):
        """Näyttää viitetyypin ja muut kentät tulostetuissa viitteissä."""
        io = StubIO()
        tulostus = Tulostus(io)
        viitteet = [
            {
                "type": "book",
                "author": "Matti Meikäläinen",
                "title": "Kirja",
                "year": 2024,
                "publisher": "Kustantaja",
                "pages": "10--20",
                "tags": "python",
            },
            {
                "type": "misc",
                "author": "Aku Ankka",
                "title": "Muistiinpano",
                "year": 2025,
                "publisher": "Ankkalinna",
                "pages": None,
                "tags": None,
            },
        ]

        tulostus.tulosta_viitteet(viitteet)
        tuloste = io.get_outputs()

        assert "[1] (misc) Aku Ankka. Muistiinpano Ankkalinna, 2025." in tuloste
        assert (
            "[2] (book) Matti Meikäläinen. Kirja Kustantaja, 10--20, 2024, [python]."
            in tuloste
        )

    def test_haku_doi_tunnisteella(self):
        """Hakee tunnetun DOI-tunnisteen metatiedot Crossrefistä."""
        haku = DoiHaku()
        esimerkki_doi = "10.1684/ejd.2026.5168"
        tulos = haku.anna_tiedot(esimerkki_doi)

        assert tulos.get("author") == [
            "Johanna E Kalmari",
            "Iida Rantalainen",
            "Laura Kummola",
            "Marja Roslund",
            "Heini Huhtala",
            "Riikka Puhakka",
            "Pekka Autio",
            "Heikki Hyöty",
            "Vesa P Hytönen",
            "Aki Sinkkonen",
            "Olli H Laitinen",
        ]
        assert tulos.get("year") == 2026
        assert tulos.get("publisher") == "JLE"
        assert tulos.get("type") == "journal-article"
