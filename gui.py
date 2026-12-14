"""Graafinen käyttöliittymä (tkinter/ttk) viitteiden hallintaan.

Graafinen käyttöliittymä on toteutettu Google Antigravity -tekoälyagentilla (vibe coding)
tekijöiden tarkasti rajaamien kehotteiden pohjalta. Agentin muokkausoikeudet
on rajattu yksinomaan tähän tiedostoon.
"""

import queue
import re
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from app import App  # pylint: disable=wrong-import-position
from doi_haku import DoiHaku  # pylint: disable=wrong-import-position
from tietokanta import Tietokanta  # pylint: disable=wrong-import-position
from tulostus import Tulostus  # pylint: disable=wrong-import-position


class _SingleShotIO:
    """Kevyt IO-sovitin olemassa olevan App-komentojen, validoinnin ja Tulostus-luokan käyttöön."""

    def __init__(self, value=""):
        if isinstance(value, (list, tuple)):
            self._inputs = list(value)
        else:
            self._inputs = [value]
        self.outputs = []

    def read(self, _prompt):
        """Palauttaa seuraavan ennalta annetun syötteen tai muodostaa syötevirheen."""
        if self._inputs:
            return self._inputs.pop(0)
        viesti = self.outputs[-1] if self.outputs else "Virheellinen syöte."
        if viesti.startswith("Virhe: "):
            viesti = viesti[len("Virhe: ") :]
        raise ValueError(viesti)

    def write(self, message):
        """Tallentaa App-sovittimen tulosteen tarkasteltavaksi."""
        self.outputs.append(message)

    def give_stream(self):
        """Palauttaa None, koska GUI-sovitin ei käytä tiedostostreamia."""
        return None


class ViiteGUI:
    """Pääikkuna viitteiden lisäämiseen, muokkaamiseen, poistamiseen,
    selaamiseen, suodatukseen ja BibTeX-vientiin.
    """

    KENTTA_OTSIKOT = {
        "kaikki": "Kaikki kentät",
        "type": "Tyyppi",
        "author": "Kirjoittajat",
        "title": "Otsikko",
        "year": "Vuosi",
        "publisher": "Julkaisija",
        "pages": "Sivunumerot",
        "tags": "Tagit",
    }

    def __init__(self, root, tietokanta=None):
        self.root = root
        self.root.title("Viitteiden hallinta")
        self.root.geometry("1040x660")
        self.root.minsize(860, 540)

        self.tietokanta = tietokanta if tietokanta is not None else Tietokanta()
        self.tulostus = Tulostus(_SingleShotIO())
        self._naytetyt_viitteet = []

        self._lajittelu_sarake = None
        self._lajittelu_laskeva = False

        self._rakenna_kayttoliittyma()
        self.paivita_nakyma()
        self.root.protocol("WM_DELETE_WINDOW", self.sulje)

    def _rakenna_kayttoliittyma(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        paa_kehys = ttk.Frame(self.root, padding=12)
        paa_kehys.grid(row=0, column=0, sticky="nsew")
        paa_kehys.columnconfigure(0, weight=0)
        paa_kehys.columnconfigure(1, weight=1)
        paa_kehys.rowconfigure(0, weight=1)

        self._rakenna_lomake(paa_kehys)
        self._rakenna_oikea_paneeli(paa_kehys)

        self.tila_var = tk.StringVar(value="Valmis.")
        tilarivi = ttk.Label(
            self.root,
            textvariable=self.tila_var,
            relief="sunken",
            anchor="w",
            padding=(8, 4),
        )
        tilarivi.grid(row=1, column=0, sticky="ew")

    def _rakenna_lomake(self, parent):
        vasen_paneeli = ttk.Frame(parent)
        vasen_paneeli.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        vasen_paneeli.rowconfigure(1, weight=1)

        doi_kehys = ttk.LabelFrame(
            vasen_paneeli, text="Hae tiedot DOI-tunnisteella", padding=10
        )
        doi_kehys.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        doi_kehys.columnconfigure(0, weight=1)

        self.doi_var = tk.StringVar()
        self.doi_entry = ttk.Entry(doi_kehys, textvariable=self.doi_var, width=26)
        self.doi_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.doi_entry.bind("<Return>", lambda _event: self.hae_doi_tiedot())

        self.doi_hae_nappi = ttk.Button(
            doi_kehys, text="Hae DOI", command=self.hae_doi_tiedot
        )
        self.doi_hae_nappi.grid(row=0, column=1)

        ttk.Label(
            doi_kehys,
            text="Esim. 10.1684/ejd.2026.5168 tai https://doi.org/...",
            foreground="#555555",
            font=("TkDefaultFont", 8),
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))

        lomake = ttk.LabelFrame(vasen_paneeli, text="Lisää uusi viite", padding=12)
        lomake.grid(row=1, column=0, sticky="nsew")
        lomake.columnconfigure(1, weight=1)

        self.type_var = tk.StringVar(value="article")
        self.author_var = tk.StringVar()
        self.title_var = tk.StringVar()
        self.year_var = tk.StringVar()
        self.publisher_var = tk.StringVar()
        self.pages_var = tk.StringVar()
        self.tags_var = tk.StringVar()

        ttk.Label(lomake, text="Viitteen tyyppi *").grid(
            row=0, column=0, sticky="w", pady=(0, 6), padx=(0, 8)
        )
        self.type_combo = ttk.Combobox(
            lomake,
            textvariable=self.type_var,
            values=list(App.VIITETYYPIT),
            state="readonly",
            width=28,
        )
        self.type_combo.grid(row=0, column=1, sticky="ew", pady=(0, 6))

        kentat = [
            ("Kirjoittajat *", self.author_var, "Erota nimet ',' merkillä"),
            ("Otsikko *", self.title_var, ""),
            ("Vuosi *", self.year_var, "Nelinumeroinen luku, esim. 2026"),
            ("Julkaisija *", self.publisher_var, ""),
            (
                "Sivunumerot",
                self.pages_var,
                "Valinnainen, esim. 10-25 tai 10-25, 30-32",
            ),
            ("Tagit", self.tags_var, "Valinnainen, pilkulla eroteltuna"),
        ]

        self._lomake_syotteet = {}
        rivi = 1
        for otsikko, muuttuja, vihje in kentat:
            ttk.Label(lomake, text=otsikko).grid(
                row=rivi, column=0, sticky="w", pady=(2, 2), padx=(0, 8)
            )
            syote = ttk.Entry(lomake, textvariable=muuttuja, width=30)
            syote.grid(row=rivi, column=1, sticky="ew", pady=(2, 2))
            syote.bind("<Return>", lambda _event: self.lisaa_viite())
            self._lomake_syotteet[otsikko] = syote
            rivi += 1

            if vihje:
                ttk.Label(
                    lomake,
                    text=vihje,
                    foreground="#555555",
                    font=("TkDefaultFont", 8),
                ).grid(row=rivi, column=1, sticky="w", pady=(0, 6))
                rivi += 1

        ttk.Label(
            lomake,
            text="* Pakollinen kenttä",
            foreground="#555555",
            font=("TkDefaultFont", 8),
        ).grid(row=rivi, column=0, columnspan=2, sticky="w", pady=(6, 10))
        rivi += 1

        painikkeet = ttk.Frame(lomake)
        painikkeet.grid(row=rivi, column=0, columnspan=2, sticky="ew")
        painikkeet.columnconfigure(0, weight=1)
        painikkeet.columnconfigure(1, weight=1)

        ttk.Button(painikkeet, text="Lisää viite", command=self.lisaa_viite).grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        ttk.Button(painikkeet, text="Tyhjennä", command=self.tyhjenna_lomake).grid(
            row=0, column=1, sticky="ew", padx=(4, 0)
        )

    def _rakenna_oikea_paneeli(self, parent):
        self.valilehdet = ttk.Notebook(parent)
        self.valilehdet.grid(row=0, column=1, sticky="nsew")
        self.valilehdet.bind("<<NotebookTabChanged>>", self._valilehti_vaihtui)

        self._rakenna_listaus_valilehti()
        self._rakenna_bib_valilehti()

    def _rakenna_listaus_valilehti(self):
        sivu = ttk.Frame(self.valilehdet, padding=10)
        sivu.columnconfigure(0, weight=1)
        sivu.rowconfigure(1, weight=1)
        self.valilehdet.add(sivu, text="Viiteluettelo")

        suodatus_kehys = ttk.LabelFrame(sivu, text="Suodata viitteitä", padding=8)
        suodatus_kehys.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        suodatus_kehys.columnconfigure(3, weight=1)

        self.hakukentta_valinnat = ["kaikki"] + list(App.HAKUKENTAT)
        self.hakukentta_naytto = [
            self.KENTTA_OTSIKOT.get(k, k) for k in self.hakukentta_valinnat
        ]

        ttk.Label(suodatus_kehys, text="Kenttä:").grid(
            row=0, column=0, sticky="w", padx=(0, 6)
        )
        self.hakukentta_combo = ttk.Combobox(
            suodatus_kehys,
            values=self.hakukentta_naytto,
            state="readonly",
            width=16,
        )
        self.hakukentta_combo.current(0)
        self.hakukentta_combo.grid(row=0, column=1, sticky="w", padx=(0, 10))

        ttk.Label(suodatus_kehys, text="Hakutermi:").grid(
            row=0, column=2, sticky="w", padx=(0, 6)
        )
        self.hakutermi_var = tk.StringVar()
        hakusyote = ttk.Entry(suodatus_kehys, textvariable=self.hakutermi_var)
        hakusyote.grid(row=0, column=3, sticky="ew", padx=(0, 8))
        hakusyote.bind("<Return>", lambda _event: self.paivita_lista())

        ttk.Button(suodatus_kehys, text="Suodata", command=self.paivita_lista).grid(
            row=0, column=4, padx=(0, 4)
        )
        ttk.Button(
            suodatus_kehys, text="Näytä kaikki", command=self.tyhjenna_suodatus
        ).grid(row=0, column=5)

        taulukko_kehys = ttk.Frame(sivu)
        taulukko_kehys.grid(row=1, column=0, sticky="nsew")
        taulukko_kehys.columnconfigure(0, weight=1)
        taulukko_kehys.rowconfigure(0, weight=1)

        sarakkeet = (
            "nro",
            "type",
            "author",
            "title",
            "year",
            "publisher",
            "pages",
            "tags",
        )
        self.taulukko = ttk.Treeview(
            taulukko_kehys, columns=sarakkeet, show="headings", selectmode="browse"
        )
        sarake_asetukset = [
            ("nro", "#", 42, False, "center"),
            ("type", "Tyyppi", 72, False, "center"),
            ("author", "Kirjoittajat", 165, True, "w"),
            ("title", "Otsikko", 190, True, "w"),
            ("year", "Vuosi", 60, False, "center"),
            ("publisher", "Julkaisija", 130, True, "w"),
            ("pages", "Sivut", 75, False, "center"),
            ("tags", "Tagit", 110, True, "w"),
        ]

        for tunniste, otsikko, leveys, venyy, ankkuri in sarake_asetukset:
            self.taulukko.heading(tunniste, text=otsikko)
            self.taulukko.column(
                tunniste, width=leveys, minwidth=40, stretch=venyy, anchor=ankkuri
            )

        self._sarake_otsikot = {s[0]: s[1] for s in sarake_asetukset}
        for sarake in App.HAKUKENTAT:
            self.taulukko.heading(
                sarake, command=lambda s=sarake: self.vaihda_lajittelu(s)
            )

        pysty_palkki = ttk.Scrollbar(
            taulukko_kehys, orient="vertical", command=self.taulukko.yview
        )
        vaaka_palkki = ttk.Scrollbar(
            taulukko_kehys, orient="horizontal", command=self.taulukko.xview
        )
        self.taulukko.configure(
            yscrollcommand=pysty_palkki.set, xscrollcommand=vaaka_palkki.set
        )

        self.taulukko.grid(row=0, column=0, sticky="nsew")
        pysty_palkki.grid(row=0, column=1, sticky="ns")
        vaaka_palkki.grid(row=1, column=0, sticky="ew")
        self.taulukko.bind("<<TreeviewSelect>>", self._rivi_valittu)
        self.taulukko.bind("<Double-1>", self._tuplaklikkaus)
        self.taulukko.bind(
            "<Delete>", lambda _event: self.poista_valittu_viite(hiljainen=True)
        )
        self.taulukko.bind("<Button-3>", self._nayta_kontekstivalikko)

        self._kontekstivalikko = tk.Menu(self.taulukko, tearoff=0)
        self._kontekstivalikko.add_command(
            label="Muokkaa...", command=self.avaa_muokkaus
        )
        self._kontekstivalikko.add_command(
            label="Poista", command=self.poista_valittu_viite
        )

        alatieto = ttk.Frame(sivu, padding=(0, 8, 0, 0))
        alatieto.grid(row=2, column=0, sticky="ew")
        alatieto.columnconfigure(0, weight=1)

        self.maara_var = tk.StringVar(value="Viitteitä: 0")
        ttk.Label(alatieto, textvariable=self.maara_var).grid(
            row=0, column=0, sticky="w"
        )

        toimintopainikkeet = ttk.Frame(alatieto)
        toimintopainikkeet.grid(row=0, column=1, sticky="e")

        self.muokkaa_nappi = ttk.Button(
            toimintopainikkeet,
            text="Muokkaa valittua...",
            command=self.avaa_muokkaus,
            state="disabled",
        )
        self.muokkaa_nappi.pack(side="left", padx=(0, 6))

        self.poista_nappi = ttk.Button(
            toimintopainikkeet,
            text="Poista valittu",
            command=self.poista_valittu_viite,
            state="disabled",
        )
        self.poista_nappi.pack(side="left")

        self.esikatselu_var = tk.StringVar(value="")
        ttk.Label(
            alatieto,
            textvariable=self.esikatselu_var,
            foreground="#333333",
            wraplength=650,
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))

    def _rakenna_bib_valilehti(self):
        sivu = ttk.Frame(self.valilehdet, padding=10)
        sivu.columnconfigure(0, weight=1)
        sivu.rowconfigure(1, weight=1)
        self.valilehdet.add(sivu, text="BibTeX-vienti (.bib)")

        toiminnot = ttk.Frame(sivu)
        toiminnot.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        ttk.Button(
            toiminnot, text="Päivitä esikatselu", command=self.paivita_bib_esikatselu
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            toiminnot, text="Kopioi leikepöydälle", command=self.kopioi_bib
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            toiminnot, text="Tallenna .bib-tiedostoon...", command=self.tallenna_bib
        ).pack(side="left")

        teksti_kehys = ttk.Frame(sivu)
        teksti_kehys.grid(row=1, column=0, sticky="nsew")
        teksti_kehys.columnconfigure(0, weight=1)
        teksti_kehys.rowconfigure(0, weight=1)

        self.bib_teksti = tk.Text(
            teksti_kehys, wrap="none", font=("TkFixedFont", 10), state="disabled"
        )
        bib_pysty = ttk.Scrollbar(
            teksti_kehys, orient="vertical", command=self.bib_teksti.yview
        )
        bib_vaaka = ttk.Scrollbar(
            teksti_kehys, orient="horizontal", command=self.bib_teksti.xview
        )
        self.bib_teksti.configure(
            yscrollcommand=bib_pysty.set, xscrollcommand=bib_vaaka.set
        )

        self.bib_teksti.grid(row=0, column=0, sticky="nsew")
        bib_pysty.grid(row=0, column=1, sticky="ns")
        bib_vaaka.grid(row=1, column=0, sticky="ew")

    @staticmethod
    def _normalisoi_sivut_appille(pages):
        return re.sub(r"([0-9])\s*-{1,2}\s*([0-9])", r"\1–\2", pages.strip())

    def _validoi_kentat(self, arvot_ja_widgetit):
        def _validoi_pakollinen(nimi):
            return lambda arvo: App(_SingleShotIO(arvo), None, None).kysy_pakollinen(
                f"{nimi}: "
            )

        validoitavat = [
            (
                "Viitteen tyyppi",
                lambda v: App(_SingleShotIO(v), None, None).kysy_tyyppi(),
                *arvot_ja_widgetit["type"],
            ),
            (
                "Kirjoittajat",
                _validoi_pakollinen("Kirjoittajat"),
                *arvot_ja_widgetit["author"],
            ),
            (
                "Otsikko",
                _validoi_pakollinen("Otsikko"),
                *arvot_ja_widgetit["title"],
            ),
            (
                "Vuosi",
                lambda v: App(_SingleShotIO(v), None, None).kysy_vuosi(),
                *arvot_ja_widgetit["year"],
            ),
            (
                "Julkaisija",
                _validoi_pakollinen("Julkaisija"),
                *arvot_ja_widgetit["publisher"],
            ),
            (
                "Sivunumerot",
                lambda v: App(
                    _SingleShotIO(self._normalisoi_sivut_appille(v)), None, None
                ).kysy_sivunumerot(),
                *arvot_ja_widgetit["pages"],
            ),
            (
                "Tagit",
                lambda v: App(_SingleShotIO(v), None, None).kysy_tagit(),
                *arvot_ja_widgetit["tags"],
            ),
        ]

        tulokset = []
        for nimi, validaattori, arvo, widget in validoitavat:
            try:
                tulokset.append(validaattori(arvo))
            except ValueError as virhe:
                widget.focus_set()
                raise ValueError(f"{nimi}: {virhe}") from virhe

        return {
            "type": tulokset[0],
            "author": tulokset[1],
            "title": tulokset[2],
            "year": tulokset[3],
            "publisher": tulokset[4],
            "pages": tulokset[5],
            "tags": tulokset[6],
        }

    def _validoi_lomake(self):
        return self._validoi_kentat(
            {
                "type": (self.type_var.get(), self.type_combo),
                "author": (
                    self.author_var.get(),
                    self._lomake_syotteet["Kirjoittajat *"],
                ),
                "title": (self.title_var.get(), self._lomake_syotteet["Otsikko *"]),
                "year": (self.year_var.get(), self._lomake_syotteet["Vuosi *"]),
                "publisher": (
                    self.publisher_var.get(),
                    self._lomake_syotteet["Julkaisija *"],
                ),
                "pages": (self.pages_var.get(), self._lomake_syotteet["Sivunumerot"]),
                "tags": (self.tags_var.get(), self._lomake_syotteet["Tagit"]),
            }
        )

    def _suorita_app_komento(self, syotteet):
        io = _SingleShotIO(syotteet)
        tulostus = Tulostus(io)
        app = App(io, self.tietokanta, tulostus)
        app.run()
        for rivi in io.outputs:
            if isinstance(rivi, str) and (
                rivi.startswith("Virhe") or rivi == "Tuntematon komento"
            ):
                viesti = rivi[len("Virhe: ") :] if rivi.startswith("Virhe: ") else rivi
                raise ValueError(viesti)
        return io.outputs

    def _hae_viitteen_jarjestysnumero(self, viite_id):
        jarjestetyt = self.tulostus.jarjesta_viitteet(self.tietokanta.hae_viitteet())
        for numero, viite in enumerate(jarjestetyt, start=1):
            if viite.get("id") == viite_id:
                return numero
        raise ValueError("Valittua viitettä ei löytynyt tietokannasta.")

    def hae_doi_tiedot(self):
        """Validoi DOI-tunnisteen ja käynnistää taustahaun Crossrefistä."""
        try:
            doi = App(_SingleShotIO(self.doi_var.get()), None, None).kysy_doi()
        except ValueError as virhe:
            self.doi_entry.focus_set()
            self.tila_var.set(f"Virhe: {virhe}")
            messagebox.showerror(
                "Virheellinen DOI-tunniste", str(virhe), parent=self.root
            )
            return

        self.doi_var.set(doi)
        self.doi_entry.configure(state="disabled")
        self.doi_hae_nappi.configure(state="disabled")
        self.tila_var.set("Haetaan viitteen tietoja...")

        tulos_jono = queue.SimpleQueue()

        def _hae_taustalla():
            try:
                tiedot = DoiHaku().anna_tiedot(doi)
                virhe_viesti = None
            except Exception as virhe:  # pylint: disable=broad-exception-caught
                tiedot = None
                virhe_viesti = f"DOI-haku epäonnistui ({virhe})."
            tulos_jono.put((tiedot, virhe_viesti))

        threading.Thread(target=_hae_taustalla, daemon=True).start()
        self.root.after(20, self._tarkista_doi_jono, tulos_jono)

    def _tarkista_doi_jono(self, tulos_jono):
        try:
            tiedot, virhe_viesti = tulos_jono.get_nowait()
        except queue.Empty:
            try:
                self.root.after(30, self._tarkista_doi_jono, tulos_jono)
            except tk.TclError:
                pass
            return

        self._kasittele_doi_tulos(tiedot, virhe_viesti)

    def _kasittele_doi_tulos(self, tiedot, virhe_viesti):
        self.doi_entry.configure(state="normal")
        self.doi_hae_nappi.configure(state="normal")

        if virhe_viesti:
            self.tila_var.set(f"Virhe: {virhe_viesti}")
            messagebox.showerror("DOI-haku epäonnistui", virhe_viesti, parent=self.root)
            self.doi_entry.focus_set()
            return

        if not tiedot:
            self.tila_var.set("Virhe: Viitettä ei löytynyt.")
            messagebox.showerror(
                "Viitettä ei löytynyt",
                "DOI-tunnisteella ei löytynyt viitettä.",
                parent=self.root,
            )
            self.doi_entry.focus_set()
            return

        tyyppi = tiedot.get("type")
        if tyyppi == "journal-article":
            viite_type = "article"
        elif tyyppi == "book":
            viite_type = "book"
        else:
            viite_type = "misc"

        self.type_var.set(viite_type)
        self.author_var.set(", ".join(tiedot.get("author") or []))
        self.title_var.set(tiedot.get("title") or "")
        self.year_var.set(str(tiedot["year"]) if tiedot.get("year") else "")
        self.publisher_var.set(tiedot.get("publisher") or "")

        puuttuvat = [
            nimi
            for nimi, muuttuja in [
                ("Kirjoittajat *", self.author_var),
                ("Otsikko *", self.title_var),
                ("Vuosi *", self.year_var),
                ("Julkaisija *", self.publisher_var),
            ]
            if not muuttuja.get().strip()
        ]
        if puuttuvat:
            self._lomake_syotteet[puuttuvat[0]].focus_set()
            self.tila_var.set(
                "Viitteen tiedot löydetty. Täydennä puuttuvat pakolliset kentät "
                "ja klikkaa 'Lisää viite'."
            )
        else:
            self._lomake_syotteet["Sivunumerot"].focus_set()
            self.tila_var.set(
                "Viitteen tiedot löydetty. Lisää halutessasi sivunumerot ja tagit "
                "ja klikkaa 'Lisää viite'."
            )

    def lisaa_viite(self):
        """Validoi lomakkeen ja tallentaa sen viitteen sovelluksen kautta."""
        try:
            viite = self._validoi_lomake()
            self._suorita_app_komento(
                [
                    "lisää",
                    viite["type"],
                    viite["author"],
                    viite["title"],
                    str(viite["year"]),
                    viite["publisher"],
                    self._normalisoi_sivut_appille(viite["pages"]),
                    ", ".join(viite["tags"]),
                    "",
                ]
            )
        except Exception as virhe:  # pylint: disable=broad-exception-caught
            self.tila_var.set(f"Virhe: {virhe}")
            messagebox.showerror("Virheellinen syöte", str(virhe), parent=self.root)
            return

        self.tyhjenna_lomake()
        self.paivita_nakyma()
        self.tila_var.set("Viitteen tiedot hyväksytty ja tallennettu tietokantaan.")

    def tyhjenna_lomake(self):
        """Palauttaa lisäyslomakkeen oletusarvoihin."""
        self.doi_var.set("")
        self.type_var.set("article")
        self.author_var.set("")
        self.title_var.set("")
        self.year_var.set("")
        self.publisher_var.set("")
        self.pages_var.set("")
        self.tags_var.set("")
        self._lomake_syotteet["Kirjoittajat *"].focus_set()

    def _valittu_hakukentta(self):
        indeksi = self.hakukentta_combo.current()
        if 0 <= indeksi < len(self.hakukentta_valinnat):
            return self.hakukentta_valinnat[indeksi]
        return "kaikki"

    def paivita_lista(self, valittu_id=None):
        """Suodattaa, järjestää ja näyttää tietokannan viitteet taulukossa."""
        kaikki_viitteet = self.tietokanta.hae_viitteet()
        hakutermi = self.hakutermi_var.get().strip()
        kentta = self._valittu_hakukentta()

        if hakutermi:
            if kentta == "kaikki":
                suodatetut = [
                    viite
                    for viite in kaikki_viitteet
                    if any(
                        self.tulostus.suodata_viitteet([viite], hakukentta, hakutermi)
                        for hakukentta in App.HAKUKENTAT
                    )
                ]
            else:
                suodatetut = self.tulostus.suodata_viitteet(
                    kaikki_viitteet, kentta, hakutermi
                )
        else:
            suodatetut = kaikki_viitteet

        jarjestetyt = self._lajittele(suodatetut)
        self._naytetyt_viitteet = jarjestetyt

        for rivi_id in self.taulukko.get_children():
            self.taulukko.delete(rivi_id)

        valittava_rivi = None
        for numero, viite in enumerate(jarjestetyt, start=1):
            rivi_id = str(numero - 1)
            self.taulukko.insert(
                "",
                "end",
                iid=rivi_id,
                values=(
                    numero,
                    viite.get("type") or "article",
                    viite.get("author", ""),
                    viite.get("title", ""),
                    viite.get("year", ""),
                    viite.get("publisher", ""),
                    viite.get("pages") or "",
                    viite.get("tags") or "",
                ),
            )
            if valittu_id is not None and viite.get("id") == valittu_id:
                valittava_rivi = rivi_id

        if hakutermi:
            self.maara_var.set(
                f"Näytetään {len(jarjestetyt)} / {len(kaikki_viitteet)} viitettä"
            )
            if not jarjestetyt:
                self.esikatselu_var.set("Hakua vastaavia viitteitä ei löytynyt.")
            else:
                self.esikatselu_var.set("")
        else:
            self.maara_var.set(f"Viitteitä yhteensä: {len(kaikki_viitteet)}")
            if not kaikki_viitteet:
                self.esikatselu_var.set("Viitteitä ei löydy.")
            else:
                self.esikatselu_var.set("")

        if valittava_rivi is not None:
            self.taulukko.selection_set(valittava_rivi)
            self.taulukko.focus(valittava_rivi)
            self.taulukko.see(valittava_rivi)
            self._rivi_valittu(None)
        else:
            self._paivita_valintapainikkeet()

    def tyhjenna_suodatus(self):
        """Tyhjentää hakuehdot ja päivittää viitelistauksen."""
        self.hakukentta_combo.current(0)
        self.hakutermi_var.set("")
        self.paivita_lista()
        self.tila_var.set("Suodatus tyhjennetty.")

    def _valittu_viite(self):
        valinta = self.taulukko.selection()
        if not valinta:
            return None
        indeksi = int(valinta[0])
        if 0 <= indeksi < len(self._naytetyt_viitteet):
            return self._naytetyt_viitteet[indeksi]
        return None

    def _valittu_rivi_numero(self):
        valinta = self.taulukko.selection()
        if not valinta:
            return None
        return int(valinta[0]) + 1

    def _paivita_valintapainikkeet(self):
        tila = "normal" if self._valittu_viite() is not None else "disabled"
        self.muokkaa_nappi.configure(state=tila)
        self.poista_nappi.configure(state=tila)

    def _rivi_valittu(self, _event):
        self._paivita_valintapainikkeet()
        viite = self._valittu_viite()
        numero = self._valittu_rivi_numero()
        if viite is not None and numero is not None:
            muotoiltu = self.tulostus.muotoile_tulostettava_viite(viite)
            self.esikatselu_var.set(f"[{numero}] {muotoiltu}")

    def _tuplaklikkaus(self, event):
        if self.taulukko.identify_region(event.x, event.y) != "cell":
            return
        if self.taulukko.identify_row(event.y):
            self.avaa_muokkaus()

    def _nayta_kontekstivalikko(self, event):
        rivi_id = self.taulukko.identify_row(event.y)
        if not rivi_id:
            return
        self.taulukko.selection_set(rivi_id)
        self.taulukko.focus(rivi_id)
        self._rivi_valittu(None)
        try:
            self._kontekstivalikko.tk_popup(event.x_root, event.y_root)
        finally:
            self._kontekstivalikko.grab_release()

    def _keskita_dialogi(self, dialogi):
        dialogi.update_idletasks()
        leveys = dialogi.winfo_width()
        korkeus = dialogi.winfo_height()
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - leveys) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - korkeus) // 2)
        dialogi.geometry(f"+{x}+{y}")

    def _muodosta_muutokset(self, vanha, uusi):
        muutokset = []
        if (vanha.get("type") or "article") != uusi["type"]:
            muutokset.append(("type", uusi["type"]))
        if (vanha.get("author") or "").strip() != uusi["author"]:
            muutokset.append(("author", uusi["author"]))
        if (vanha.get("title") or "").strip() != uusi["title"]:
            muutokset.append(("title", uusi["title"]))
        if int(vanha["year"]) != int(uusi["year"]):
            muutokset.append(("year", str(uusi["year"])))
        if (vanha.get("publisher") or "").strip() != uusi["publisher"]:
            muutokset.append(("publisher", uusi["publisher"]))
        if (vanha.get("pages") or "") != uusi["pages"]:
            muutokset.append(("pages", self._normalisoi_sivut_appille(uusi["pages"])))

        vanhat_tagit = [
            tagi.strip().lower()
            for tagi in (vanha.get("tags") or "").split(",")
            if tagi.strip()
        ]
        if vanhat_tagit != uusi["tags"]:
            muutokset.append(("tags", ", ".join(uusi["tags"])))

        return muutokset

    def avaa_muokkaus(self):
        """Avaa valitun viitteen muokkausdialogin ja tallentaa käyttäjän muutokset."""
        viite = self._valittu_viite()
        if viite is None:
            messagebox.showinfo(
                "Ei valintaa",
                "Valitse ensin muokattava viite luettelosta.",
                parent=self.root,
            )
            return

        dialogi = tk.Toplevel(self.root)
        dialogi.title("Muokkaa viitettä")
        dialogi.transient(self.root)
        dialogi.grab_set()
        dialogi.resizable(False, False)

        kehys = ttk.Frame(dialogi, padding=12)
        kehys.grid(row=0, column=0, sticky="nsew")
        kehys.columnconfigure(1, weight=1)

        valittu_nro = self._valittu_rivi_numero()
        ttk.Label(
            kehys,
            text=f"Muokataan viitettä #{valittu_nro}",
            font=("TkDefaultFont", 9, "bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        type_var = tk.StringVar(value=viite.get("type") or "article")
        author_var = tk.StringVar(value=viite.get("author") or "")
        title_var = tk.StringVar(value=viite.get("title") or "")
        year_var = tk.StringVar(value=str(viite.get("year") or ""))
        publisher_var = tk.StringVar(value=viite.get("publisher") or "")
        pages_var = tk.StringVar(value=viite.get("pages") or "")
        tags_var = tk.StringVar(value=viite.get("tags") or "")

        ttk.Label(kehys, text="Viitteen tyyppi *").grid(
            row=1, column=0, sticky="w", pady=(0, 6), padx=(0, 8)
        )
        type_combo = ttk.Combobox(
            kehys,
            textvariable=type_var,
            values=list(App.VIITETYYPIT),
            state="readonly",
            width=36,
        )
        type_combo.grid(row=1, column=1, sticky="ew", pady=(0, 6))

        kentat = [
            ("Kirjoittajat *", author_var, "Erota nimet ',' merkillä"),
            ("Otsikko *", title_var, ""),
            ("Vuosi *", year_var, "Nelinumeroinen luku, esim. 2026"),
            ("Julkaisija *", publisher_var, ""),
            ("Sivunumerot", pages_var, "Valinnainen, esim. 10-25 tai 10-25, 30-32"),
            ("Tagit", tags_var, "Valinnainen, pilkulla eroteltuna"),
        ]

        syotteet = {}
        rivi = 2
        for otsikko, muuttuja, vihje in kentat:
            ttk.Label(kehys, text=otsikko).grid(
                row=rivi, column=0, sticky="w", pady=(2, 2), padx=(0, 8)
            )
            syote = ttk.Entry(kehys, textvariable=muuttuja, width=38)
            syote.grid(row=rivi, column=1, sticky="ew", pady=(2, 2))
            syotteet[otsikko] = syote
            rivi += 1

            if vihje:
                ttk.Label(
                    kehys,
                    text=vihje,
                    foreground="#555555",
                    font=("TkDefaultFont", 8),
                ).grid(row=rivi, column=1, sticky="w", pady=(0, 6))
                rivi += 1

        ttk.Label(
            kehys,
            text="* Pakollinen kenttä",
            foreground="#555555",
            font=("TkDefaultFont", 8),
        ).grid(row=rivi, column=0, columnspan=2, sticky="w", pady=(6, 10))
        rivi += 1

        def tallenna(_event=None):
            try:
                uusi = self._validoi_kentat(
                    {
                        "type": (type_var.get(), type_combo),
                        "author": (author_var.get(), syotteet["Kirjoittajat *"]),
                        "title": (title_var.get(), syotteet["Otsikko *"]),
                        "year": (year_var.get(), syotteet["Vuosi *"]),
                        "publisher": (publisher_var.get(), syotteet["Julkaisija *"]),
                        "pages": (pages_var.get(), syotteet["Sivunumerot"]),
                        "tags": (tags_var.get(), syotteet["Tagit"]),
                    }
                )
                muutokset = self._muodosta_muutokset(viite, uusi)
                if not muutokset:
                    dialogi.destroy()
                    self.tila_var.set("Ei muutoksia viitteeseen.")
                    return

                for kentta, arvo in muutokset:
                    numero = self._hae_viitteen_jarjestysnumero(viite["id"])
                    self._suorita_app_komento(
                        ["muokkaa", str(numero), kentta, arvo, ""]
                    )
            except Exception as virhe:  # pylint: disable=broad-exception-caught
                self.tila_var.set(f"Virhe: {virhe}")
                messagebox.showerror("Virheellinen syöte", str(virhe), parent=dialogi)
                return

            dialogi.destroy()
            self.paivita_nakyma(valittu_id=viite["id"])
            self.tila_var.set("Viite päivitetty.")

        for syote in syotteet.values():
            syote.bind("<Return>", tallenna)
        dialogi.bind("<Escape>", lambda _event: dialogi.destroy())

        painikkeet = ttk.Frame(kehys)
        painikkeet.grid(row=rivi, column=0, columnspan=2, sticky="ew")
        painikkeet.columnconfigure(0, weight=1)
        painikkeet.columnconfigure(1, weight=1)

        ttk.Button(painikkeet, text="Tallenna muutokset", command=tallenna).grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        ttk.Button(painikkeet, text="Peruuta", command=dialogi.destroy).grid(
            row=0, column=1, sticky="ew", padx=(4, 0)
        )

        self._keskita_dialogi(dialogi)
        syotteet["Kirjoittajat *"].focus_set()
        syotteet["Kirjoittajat *"].icursor("end")

    def poista_valittu_viite(self, hiljainen=False):
        """Pyytää vahvistuksen ja poistaa valitun viitteen."""
        viite = self._valittu_viite()
        if viite is None:
            if not hiljainen:
                messagebox.showinfo(
                    "Ei valintaa",
                    "Valitse ensin poistettava viite luettelosta.",
                    parent=self.root,
                )
            return

        muotoiltu = self.tulostus.muotoile_tulostettava_viite(viite)
        vahvistus = messagebox.askyesno(
            "Vahvista poisto",
            f"Haluatko varmasti poistaa viitteen?\n\n{muotoiltu}",
            parent=self.root,
        )

        try:
            numero = self._hae_viitteen_jarjestysnumero(viite["id"])
            if vahvistus:
                self._suorita_app_komento(["poista", str(numero), "k", ""])
                self.paivita_nakyma()
                self.tila_var.set("Viite poistettu.")
            else:
                self._suorita_app_komento(["poista", str(numero), "e", ""])
                self.tila_var.set("Poisto peruttu.")
        except Exception as virhe:  # pylint: disable=broad-exception-caught
            self.tila_var.set(f"Virhe: {virhe}")
            messagebox.showerror("Poistovirhe", str(virhe), parent=self.root)

    def muodosta_bib_sisalto(self):
        """Muodostaa tietokannan viitteistä BibTeX-tekstin."""
        viitteet = self.tietokanta.hae_viitteet()
        if not viitteet:
            return ""

        kaytetyt_avaimet = set()
        bibtex_viitteet = []
        for viite in viitteet:
            avain = self.tulostus.luo_bib_avain(viite, kaytetyt_avaimet)
            kaytetyt_avaimet.add(avain)
            bibtex_viitteet.append(self.tulostus.muotoile_bib_viite(viite, avain))
        return "\n".join(bibtex_viitteet)

    def paivita_bib_esikatselu(self):
        """Päivittää BibTeX-välilehden esikatselun."""
        sisalto = self.muodosta_bib_sisalto()
        self.bib_teksti.configure(state="normal")
        self.bib_teksti.delete("1.0", "end")
        if sisalto:
            self.bib_teksti.insert("1.0", sisalto)
        else:
            self.bib_teksti.insert("1.0", "% Viitteitä ei löydy.")
        self.bib_teksti.configure(state="disabled")

    def kopioi_bib(self):
        """Kopioi muodostetun BibTeX-sisällön leikepöydälle."""
        sisalto = self.muodosta_bib_sisalto()
        if not sisalto:
            messagebox.showinfo("Ei viitteitä", "Viitteitä ei löydy.", parent=self.root)
            return

        self.root.clipboard_clear()
        self.root.clipboard_append(sisalto)
        self.root.update()
        self.tila_var.set("BibTeX-sisältö kopioitu leikepöydälle.")

    def tallenna_bib(self):
        """Avaa tallennusvalitsimen ja kirjoittaa BibTeX-tiedoston."""
        sisalto = self.muodosta_bib_sisalto()
        if not sisalto:
            messagebox.showinfo("Ei viitteitä", "Viitteitä ei löydy.", parent=self.root)
            return

        polku = filedialog.asksaveasfilename(
            parent=self.root,
            title="Tallenna BibTeX-tiedosto",
            defaultextension=".bib",
            initialfile="viitteet.bib",
            filetypes=[("BibTeX-tiedostot", "*.bib"), ("Kaikki tiedostot", "*.*")],
        )
        if not polku:
            return

        try:
            with open(polku, "w", encoding="utf-8") as tiedosto:
                tiedosto.write(sisalto)
        except OSError as virhe:
            self.tila_var.set(f"Virhe tallennettaessa tiedostoa: {virhe}")
            messagebox.showerror(
                "Tallennusvirhe",
                f"Tiedoston tallennus epäonnistui:\n{virhe}",
                parent=self.root,
            )
            return

        viesti = f"Viitteet tallennettu tiedostoon {polku}"
        self.tila_var.set(viesti)
        messagebox.showinfo("Tallennus onnistui", viesti, parent=self.root)

    def paivita_nakyma(self, valittu_id=None):
        """Päivittää viitelistauksen ja BibTeX-esikatselun."""
        self.paivita_lista(valittu_id=valittu_id)
        self.paivita_bib_esikatselu()

    def _valilehti_vaihtui(self, _event):
        if self.valilehdet.index("current") == 1:
            self.paivita_bib_esikatselu()

    def sulje(self):
        """Sulkee tietokannan ja graafisen käyttöliittymän."""
        try:
            self.tietokanta.sulje()
        finally:
            self.root.destroy()

    def vaihda_lajittelu(self, sarake):
        """Vaihtaa sarakkeen lajittelusuunnan tai poistaa lajittelun."""
        if sarake != self._lajittelu_sarake:
            self._lajittelu_sarake, self._lajittelu_laskeva = sarake, False
        elif not self._lajittelu_laskeva:
            self._lajittelu_laskeva = True
        else:
            self._lajittelu_sarake, self._lajittelu_laskeva = None, False
        self._paivita_otsikot()
        self.paivita_lista()

    def _paivita_otsikot(self):
        for sarake, otsikko in self._sarake_otsikot.items():
            if sarake == self._lajittelu_sarake:
                otsikko += " ▼" if self._lajittelu_laskeva else " ▲"
            self.taulukko.heading(sarake, text=otsikko)

    def _lajitteluavain(self, viite, sarake):
        if sarake == "author":
            return self.tulostus.sukunimi_jarjestys(viite)
        if sarake == "year":
            return int(viite["year"])
        if sarake == "pages":
            return tuple(int(n) for n in re.findall(r"[0-9]+", viite["pages"]))
        return str(viite[sarake]).casefold()

    def _lajittele(self, viitteet):
        perus = self.tulostus.jarjesta_viitteet(viitteet)
        sarake = self._lajittelu_sarake
        if sarake is None:
            return perus
        taytetyt = [v for v in perus if v.get(sarake)]
        tyhjat = [v for v in perus if not v.get(sarake)]
        taytetyt.sort(
            key=lambda v: self._lajitteluavain(v, sarake),
            reverse=self._lajittelu_laskeva,
        )
        return taytetyt + tyhjat


def main():
    """Luo Tkinter-ikkunan ja käynnistää graafisen käyttöliittymän."""
    root = tk.Tk()
    ViiteGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
