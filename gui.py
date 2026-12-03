"""Graafinen käyttöliittymä (tkinter/ttk) viitteiden hallintaan.

Graafinen käyttöliittymä on toteutettu Google Antigravity -tekoälyagentilla (vibe coding)
tekijöiden tarkasti rajaamien kehotteiden pohjalta. Agentin muokkausoikeudet
on rajattu yksinomaan tähän tiedostoon.
"""
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import re

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from app import App  # pylint: disable=wrong-import-position
from tietokanta import Tietokanta  # pylint: disable=wrong-import-position
from tulostus import Tulostus  # pylint: disable=wrong-import-position


class _SingleShotIO:
    """Kevyt IO-sovitin olemassa olevan App-validoinnin ja Tulostus-luokan käyttöön."""

    def __init__(self, value=""):
        self._inputs = [value]
        self.outputs = []

    def read(self, _prompt):
        if self._inputs:
            return self._inputs.pop(0)
        viesti = self.outputs[-1] if self.outputs else "Virheellinen syöte."
        if viesti.startswith("Virhe: "):
            viesti = viesti[len("Virhe: "):]
        raise ValueError(viesti)

    def write(self, message):
        self.outputs.append(message)

    def give_stream(self):
        return None


class ViiteGUI:
    """Pääikkuna viitteiden lisäämiseen, selaamiseen, suodatukseen ja BibTeX-vientiin."""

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
        lomake = ttk.LabelFrame(parent, text="Lisää uusi viite", padding=12)
        lomake.grid(row=0, column=0, sticky="ns", padx=(0, 12))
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
            ("Sivunumerot", self.pages_var, "Valinnainen, esim. 10-25"),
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

        ttk.Button(
            painikkeet, text="Lisää viite", command=self.lisaa_viite
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(
            painikkeet, text="Tyhjennä", command=self.tyhjenna_lomake
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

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

        ttk.Button(
            suodatus_kehys, text="Suodata", command=self.paivita_lista
        ).grid(row=0, column=4, padx=(0, 4))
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
            self.taulukko.heading(sarake, command=lambda s=sarake: self.vaihda_lajittelu(s))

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

        alatieto = ttk.Frame(sivu, padding=(0, 8, 0, 0))
        alatieto.grid(row=2, column=0, sticky="ew")
        alatieto.columnconfigure(0, weight=1)

        self.maara_var = tk.StringVar(value="Viitteitä: 0")
        ttk.Label(alatieto, textvariable=self.maara_var).grid(
            row=0, column=0, sticky="w"
        )

        self.esikatselu_var = tk.StringVar(value="")
        ttk.Label(
            alatieto,
            textvariable=self.esikatselu_var,
            foreground="#333333",
            wraplength=650,
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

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

    def _validoi_lomake(self):
        def _validoi_pakollinen(nimi):
            return lambda arvo: App(_SingleShotIO(arvo), None, None).kysy_pakollinen(
                f"{nimi}: "
            )

        validoitavat = [
            (
                "Viitteen tyyppi",
                lambda v: App(_SingleShotIO(v), None, None).kysy_tyyppi(),
                self.type_var.get(),
                self.type_combo,
            ),
            (
                "Kirjoittajat",
                _validoi_pakollinen("Kirjoittajat"),
                self.author_var.get(),
                self._lomake_syotteet["Kirjoittajat *"],
            ),
            (
                "Otsikko",
                _validoi_pakollinen("Otsikko"),
                self.title_var.get(),
                self._lomake_syotteet["Otsikko *"],
            ),
            (
                "Vuosi",
                lambda v: App(_SingleShotIO(v), None, None).kysy_vuosi(),
                self.year_var.get(),
                self._lomake_syotteet["Vuosi *"],
            ),
            (
                "Julkaisija",
                _validoi_pakollinen("Julkaisija"),
                self.publisher_var.get(),
                self._lomake_syotteet["Julkaisija *"],
            ),
            (
                "Sivunumerot",
                lambda v: App(_SingleShotIO(v), None, None).kysy_sivunumerot(),
                self.pages_var.get(),
                self._lomake_syotteet["Sivunumerot"],
            ),
            (
                "Tagit",
                lambda v: App(_SingleShotIO(v), None, None).kysy_tagit(),
                self.tags_var.get(),
                self._lomake_syotteet["Tagit"],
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

    def lisaa_viite(self):
        try:
            viite = self._validoi_lomake()
            self.tietokanta.lisaa_viite(viite)
        except Exception as virhe:  # pylint: disable=broad-exception-caught
            self.tila_var.set(f"Virhe: {virhe}")
            messagebox.showerror("Virheellinen syöte", str(virhe), parent=self.root)
            return

        self.tyhjenna_lomake()
        self.paivita_nakyma()
        self.tila_var.set("Viitteen tiedot hyväksytty ja tallennettu tietokantaan.")

    def tyhjenna_lomake(self):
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

    def paivita_lista(self):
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

        for numero, viite in enumerate(jarjestetyt, start=1):
            self.taulukko.insert(
                "",
                "end",
                iid=str(numero - 1),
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

    def tyhjenna_suodatus(self):
        self.hakukentta_combo.current(0)
        self.hakutermi_var.set("")
        self.paivita_lista()
        self.tila_var.set("Suodatus tyhjennetty.")

    def _rivi_valittu(self, _event):
        valinta = self.taulukko.selection()
        if not valinta:
            return
        indeksi = int(valinta[0])
        if 0 <= indeksi < len(self._naytetyt_viitteet):
            viite = self._naytetyt_viitteet[indeksi]
            muotoiltu = self.tulostus.muotoile_tulostettava_viite(viite)
            self.esikatselu_var.set(f"[{indeksi + 1}] {muotoiltu}")

    def muodosta_bib_sisalto(self):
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
        sisalto = self.muodosta_bib_sisalto()
        self.bib_teksti.configure(state="normal")
        self.bib_teksti.delete("1.0", "end")
        if sisalto:
            self.bib_teksti.insert("1.0", sisalto)
        else:
            self.bib_teksti.insert("1.0", "% Viitteitä ei löydy.")
        self.bib_teksti.configure(state="disabled")

    def kopioi_bib(self):
        sisalto = self.muodosta_bib_sisalto()
        if not sisalto:
            messagebox.showinfo(
                "Ei viitteitä", "Viitteitä ei löydy.", parent=self.root
            )
            return

        self.root.clipboard_clear()
        self.root.clipboard_append(sisalto)
        self.root.update()
        self.tila_var.set("BibTeX-sisältö kopioitu leikepöydälle.")

    def tallenna_bib(self):
        sisalto = self.muodosta_bib_sisalto()
        if not sisalto:
            messagebox.showinfo(
                "Ei viitteitä", "Viitteitä ei löydy.", parent=self.root
            )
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

    def paivita_nakyma(self):
        self.paivita_lista()
        self.paivita_bib_esikatselu()

    def _valilehti_vaihtui(self, _event):
        if self.valilehdet.index("current") == 1:
            self.paivita_bib_esikatselu()

    def sulje(self):
        try:
            self.tietokanta.sulje()
        finally:
            self.root.destroy()

    def vaihda_lajittelu(self, sarake):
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
    root = tk.Tk()
    ViiteGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
