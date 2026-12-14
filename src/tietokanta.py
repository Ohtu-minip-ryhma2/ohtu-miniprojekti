"""Viitetietojen tallennus ja haku SQLite-tietokannasta."""

import sqlite3


# Luokka tietokannan käsittelyyn
class Tietokanta:
    """Hallinnoi viitteiden SQLite-tietokantaa."""

    # Luodaan tietokantayhteys ja taulukko, jos sitä ei ole olemassa
    def __init__(self, tietokanta_nimi="viitteet.db"):
        self.connection = sqlite3.connect(tietokanta_nimi)
        self.cursor = self.connection.cursor()
        self.luo_taulukko()

    # Luodaan taulukko viitteille, jos sitä ei ole olemassa
    def luo_taulukko(self):
        """Luo viitetaulun tai lisää puuttuvan tyyppisarakkeen vanhaan tauluun."""
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS viitteet (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL DEFAULT 'article',
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                year INTEGER NOT NULL,
                publisher TEXT NOT NULL,
                pages TEXT,
                tags TEXT
            )
        """)
        self.cursor.execute("PRAGMA table_info(viitteet)")
        sarakkeet = [rivi[1] for rivi in self.cursor.fetchall()]
        if "type" not in sarakkeet:
            self.cursor.execute(
                "ALTER TABLE viitteet ADD COLUMN type TEXT NOT NULL DEFAULT 'article'"
            )
        self.connection.commit()

    # Muutetaan dictionaarinen viite tietokantaan sopivaksi ja kutsutaan
    # kirjoita_viite-funktiota
    def lisaa_viite(self, viite):
        """Tallentaa viitesanakirjan tietokantaan."""
        self.kirjoita_viite(
            title=viite["title"],
            author=viite["author"],
            year=viite["year"],
            publisher=viite["publisher"],
            pages=viite.get("pages") or None,
            tags=", ".join(viite.get("tags", [])) if viite.get("tags") else None,
            viite_type=viite.get("type") or "article",
        )

    def kirjoita_viite(
        self,
        title,
        author,
        year,
        publisher,
        pages=None,
        tags=None,
        viite_type="article",
    ):
        """Lisää yksittäisen viitteen tietokantaan annetuista kentistä."""
        self.cursor.execute(
            """
            INSERT INTO viitteet (type, title, author, year, publisher, pages, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
            (viite_type, title, author, year, publisher, pages, tags),
        )
        self.connection.commit()

    # Korvataan viitteen tiedot. Viite annetaan samassa muodossa kuin
    # lisaa_viite-funktiolle. Palauttaa False, jos viitettä ei löytynyt.
    def muokkaa_viite(self, id, viite):
        """Päivittää viitteen ja kertoo, löytyikö päivitettävä tietue."""
        self.cursor.execute(
            """
            UPDATE viitteet
            SET type = ?, title = ?, author = ?, year = ?, publisher = ?, pages = ?, tags = ?
            WHERE id = ?
        """,
            (
                viite.get("type") or "article",
                viite["title"],
                viite["author"],
                viite["year"],
                viite["publisher"],
                viite.get("pages") or None,
                ", ".join(viite["tags"])
                if isinstance(viite.get("tags"), list)
                else viite.get("tags") or None,
                id,
            ),
        )
        self.connection.commit()
        return self.cursor.rowcount > 0

    def poista_viite(self, id):
        """Poistaa viitteen ja kertoo, löytyikö poistettava tietue."""
        self.cursor.execute("DELETE FROM viitteet WHERE id = ?", (id,))
        self.connection.commit()
        return self.cursor.rowcount > 0

    # Haetaan kaikki viitteet tietokannasta
    def hae_viitteet(self):
        """Palauttaa tietokannan viitteet sanakirjoina."""
        self.cursor.execute("""
            SELECT id, type, title, author, year, publisher, pages, tags
            FROM viitteet
        """)
        tulokset = self.cursor.fetchall()

        viitteet = []

        for tulos in tulokset:
            viitteet.append(
                {
                    "id": tulos[0],
                    "type": tulos[1],
                    "title": tulos[2],
                    "author": tulos[3],
                    "year": tulos[4],
                    "publisher": tulos[5],
                    "pages": tulos[6],
                    "tags": tulos[7],
                }
            )

        return viitteet

    def sulje(self):
        """Sulkee tietokantayhteyden."""
        self.connection.close()
