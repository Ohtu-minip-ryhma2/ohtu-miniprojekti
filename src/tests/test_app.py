from app import App
from stub_io import StubIO


class TestApp:

    def test_yksi_tagi(self):
        # Testataan yhden tagin syöttäminen
        io = StubIO(["Python"])
        app = App(io, None, None)

        assert app.kysy_tagit() == ["python"]

    def test_useita_tageja(self):
        # Testataan usean tagin syöttäminen
        io = StubIO(["Python, Testaus"])
        app = App(io, None, None)

        assert app.kysy_tagit() == ["python", "testaus"]

    def test_tyhjät_tagit(self):
        # Testataan tagien ohittaminen
        io = StubIO([""])
        app = App(io, None, None)

        assert app.kysy_tagit() == []

    def test_tagien_valilyonnit(self):
        # Testataan ylimääräisten välilyöntien poistaminen
        io = StubIO([" Python , Testaus "])
        app = App(io, None, None)

        assert app.kysy_tagit() == ["python", "testaus"]

    def test_tyhja_tagi_listassa(self):
        # Testataan tyhjien tagien poistaminen
        io = StubIO(["python,,testaus"])
        app = App(io, None, None)

        assert app.kysy_tagit() == ["python", "testaus"]

    def test_yksi_sivunumero(self):
        # Testataan yksittäinen sivunumero
        io = StubIO(["15"])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == "15"

    def test_sivuvali(self):
        # Testataan sivuvälin muuttaminen BibTeX-muotoon
        io = StubIO(["10-25"])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == "10--25"

    def test_bibtex_sivuvali(self):
        # Testataan valmiiksi oikeassa muodossa oleva sivuväli
        io = StubIO(["10--25"])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == "10--25"

    def test_tyhjät_sivunumerot(self):
        # Testataan sivunumeroiden ohittaminen
        io = StubIO([""])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == ""

    def test_virheellinen_sivuvali(self):
        # Annetaan ensin virheellinen ja sitten oikea sivuväli
        io = StubIO(["25-10", "10-25"])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == "10--25"
        assert "Virhe: Anna kelvollinen sivunumero tai sivuväli." in io.get_outputs()

    def test_virheellinen_sivunumero(self):
        # Annetaan ensin tekstiä ja sitten oikea sivunumero
        io = StubIO(["abc", "15"])
        app = App(io, None, None)

        assert app.kysy_sivunumerot() == "15"
        assert "Virhe: Anna kelvollinen sivunumero tai sivuväli." in io.get_outputs()

    def test_vapaaehtoinen_kentta(self):
        # Testataan vapaaehtoisen kentän ohittaminen
        io = StubIO([""])
        app = App(io, None, None)

        assert app.kysy_vapaaehtoinen("Testi: ") == ""

    def test_viite_vapaaehtoisilla_kentilla(self):
        # Testataan viitteen muodostaminen kaikilla tiedoilla
        io = StubIO([
            "",
            "Maija Meikäläinen",
            "Testiartikkeli",
            "2026",
            "Testijulkaisu",
            "10-25",
            "Python, Testaus"
        ])

        app = App(io, None, None)
        viite = app.lisaa_viite()

        assert viite == {
            "type": "article",
            "author": "Maija Meikäläinen",
            "title": "Testiartikkeli",
            "year": 2026,
            "publisher": "Testijulkaisu",
            "pages": "10--25",
            "tags": ["python", "testaus"]
        }

    def test_viite_ilman_vapaaehtoisia_kenttia(self):
        # Testataan viitteen muodostaminen vain pakollisilla tiedoilla
        io = StubIO([
            "book",
            "Maija Meikäläinen",
            "Testiartikkeli",
            "2026",
            "Testijulkaisu",
            "",
            ""
        ])

        app = App(io, None, None)
        viite = app.lisaa_viite()

        assert viite["type"] == "book"
        assert viite["pages"] == ""
        assert viite["tags"] == []

    def test_tyyppi_oletuksena_article(self):
        io = StubIO([""])
        app = App(io, None, None)

        assert app.kysy_tyyppi() == "article"

    def test_tyyppi_sallitut_arvot(self):
        for syote, odotettu in [
            ("article", "article"),
            ("BOOK", "book"),
            (" misc ", "misc"),
        ]:
            io = StubIO([syote])
            app = App(io, None, None)
            assert app.kysy_tyyppi() == odotettu

    def test_virheellinen_tyyppi(self):
        io = StubIO(["inproceedings", "misc"])
        app = App(io, None, None)

        assert app.kysy_tyyppi() == "misc"
        assert (
            "Virhe: Tuntematon viitteen tyyppi. Sallitut tyypit: article, book, misc."
            in io.get_outputs()
        )

    def test_pakollinen_kentta(self):
        # Testataan kelvollinen syöte
        io = StubIO(["Maija Meikäläinen"])
        app = App(io, None, None)

        assert app.kysy_pakollinen("Kirjoittaja: ") == "Maija Meikäläinen"

    def test_tyhja_pakollinen_kentta(self):
        # Testataan tyhjän syötteen hylkääminen
        io = StubIO(["", "Maija"])
        app = App(io, None, None)

        assert app.kysy_pakollinen("Kirjoittaja: ") == "Maija"
        assert "Virhe: Kenttä ei voi olla tyhjä." in io.get_outputs()

    def test_pakollinen_kentta_valilyonneilla(self):
        # Testataan pelkkien välilyöntien hylkääminen
        io = StubIO(["   ", "Maija"])
        app = App(io, None, None)

        assert app.kysy_pakollinen("Kirjoittaja: ") == "Maija"
        assert "Virhe: Kenttä ei voi olla tyhjä." in io.get_outputs()

    def test_kelvollinen_vuosi(self):
        # Testataan oikean vuosiluvun hyväksyminen
        io = StubIO(["2026"])
        app = App(io, None, None)

        assert app.kysy_vuosi() == 2026

    def test_virheellinen_vuoden_pituus(self):
        # Testataan liian lyhyt ja liian pitkä vuosiluku
        io = StubIO(["26", "20260", "2026"])
        app = App(io, None, None)

        assert app.kysy_vuosi() == 2026
        assert io.get_outputs().count(
            "Virhe: Vuoden täytyy olla nelinumeroinen luku."
        ) == 2

    def test_vuosi_sisaltaa_kirjaimia(self):
        # Testataan kirjaimia sisältävän vuosiluvun hylkääminen
        io = StubIO(["20ab", "2026"])
        app = App(io, None, None)

        assert app.kysy_vuosi() == 2026
        assert "Virhe: Vuoden täytyy olla nelinumeroinen luku." in io.get_outputs()


class TestTietokantaJaTulostus:

    def test_tietokanta_tallentaa_ja_hakee_viitetyypin(self):
        from tietokanta import Tietokanta

        db = Tietokanta(":memory:")
        db.lisaa_viite({
            "type": "book",
            "author": "Matti Meikäläinen",
            "title": "Kirja",
            "year": 2024,
            "publisher": "Kustantaja",
            "pages": "10--20",
            "tags": ["testi"],
        })
        db.lisaa_viite({
            "type": "misc",
            "author": "Maija Meikäläinen",
            "title": "Sekalainen",
            "year": 2025,
            "publisher": "Julkaisija",
            "pages": "",
            "tags": [],
        })

        viitteet = db.hae_viitteet()
        assert len(viitteet) == 2
        assert viitteet[0]["type"] == "book"
        assert viitteet[1]["type"] == "misc"
        db.sulje()

    def test_tietokanta_migroi_vanhan_taulun(self, tmp_path):
        import sqlite3
        from tietokanta import Tietokanta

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
        from tietokanta import Tietokanta
        from tulostus import Tulostus

        io = StubIO()
        db = Tietokanta(":memory:")
        tulostus = Tulostus(io)

        for tyyppi, otsikko in [
            ("article", "Artikkeli"),
            ("book", "Kirja"),
            ("misc", "Sekalainen"),
        ]:
            db.lisaa_viite({
                "type": tyyppi,
                "author": "Matti Virtanen",
                "title": otsikko,
                "year": 2024,
                "publisher": "Julkaisija",
                "pages": "",
                "tags": [],
            })

        tulostus.luo_bib("testi", db)
        bib_sisalto = io.give_stream().getvalue()

        assert "@article{Mat2024," in bib_sisalto
        assert "@book{Mat2024_2," in bib_sisalto
        assert "@misc{Mat2024_3," in bib_sisalto
        db.sulje()

    def test_tulosta_viitteet_sisaltaa_viitetyypin(self):
        from tulostus import Tulostus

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
        from DoiHaku import DoiHaku

        haku = DoiHaku()
        esimerkki_doi = '10.1684/ejd.2026.5168'
        tulos = haku.anna_tiedot(esimerkki_doi)

        assert tulos.get('author') == [
            'Johanna E Kalmari',
            'Iida Rantalainen',
            'Laura Kummola',
            'Marja Roslund',
            'Heini Huhtala',
            'Riikka Puhakka',
            'Pekka Autio',
            'Heikki Hyöty',
            'Vesa P Hytönen',
            'Aki Sinkkonen',
            'Olli H Laitinen',
        ]
        assert tulos.get('year') == 2026
        assert tulos.get('publisher') == 'JLE'
        assert tulos.get('type') == 'journal-article'


