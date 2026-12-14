# pylint: disable=invalid-name
"""Robot Framework -testien avustajakirjasto sovelluksen toiminnan tarkistamiseen."""

import re

from pybtex.database import parse_string

from app import App
from stub_io import StubIO
from tietokanta import Tietokanta
from tulostus import Tulostus


class AppLibrary:
    """Tarjoaa Robot-testien avainsanat sovelluksen ja viitteiden tarkistamiseen."""

    ROBOT_LIBRARY_SCOPE = "TEST CASE"

    def __init__(self):
        self.io = StubIO()
        # Luodaan tietokanta muistiin, jotta testit eivät vaikuta toisiinsa
        self.tietokanta = Tietokanta(":memory:")
        self.tulostus = Tulostus(self.io)
        self.app = App(self.io, self.tietokanta, self.tulostus)

    def input(self, value):
        """Syöttää seuraavan arvon sovellukselle."""
        self.io.add_input(value)

    def output_should_contain(self, expected):
        """Varmistaa, että sovelluksen tuloste sisältää odotetun tekstin."""
        output = self.get_output()
        assert expected in output, (
            f"Expected output to contain '{expected}', but it did not. It was: '{output}'"
        )

    def output_should_not_contain(self, unexpected):
        """Varmistaa, ettei sovelluksen tuloste sisällä annettua tekstiä."""
        output = self.get_output()
        assert unexpected not in output, (
            f"Expected output to not contain '{unexpected}', but it did. It was: '{output}'"
        )

    def _parse_tags(self, tags):
        if not tags:
            return []
        if isinstance(tags, str):
            return [tag.strip().lower() for tag in tags.split(",") if tag.strip()]
        if isinstance(tags, (list, tuple)):
            return [str(tag).strip().lower() for tag in tags if str(tag).strip()]
        return [str(tags).strip().lower()]

    def _normalize_pages(self, pages):
        pages_str = str(pages).strip()
        if not pages_str:
            return ""
        parts = []
        for part in pages_str.split(","):
            item = part.strip()
            if not item:
                continue
            match = re.fullmatch(r"([0-9]+)\s*[-–]{1,2}\s*([0-9]+)", item)
            if match:
                parts.append(f"{match.group(1)}--{match.group(2)}")
            else:
                parts.append(item)
        return ", ".join(parts)

    def create_dict_for_testing_citation(
        self, author, title, year, publisher, pages="", tags="", viite_type="article"
    ):
        """Tallentaa testissä odotetun viitteen tiedot."""
        citation_type = (
            str(viite_type).strip().lower() if str(viite_type).strip() else "article"
        )
        citation = {
            "type": citation_type,
            "author": author,
            "title": title,
            "year": year,
            "publisher": publisher,
            "pages": str(pages).strip(),
            "tags": self._parse_tags(tags),
        }
        self.io.create_dict_for_testing_citation(citation)

    def get_citation_dict(self, number_of_dict: int):
        """Palauttaa testissä luodun viitteen 1-pohjaisella numerolla."""
        if number_of_dict is None:
            raise AssertionError("Viitteen numero puuttuu testidictin hakemisesta.")
        return self.io.get_citation_dict(number_of_dict)

    def _check_db_citation(self, expected, db_citation):
        errors = []
        for field, label in [
            ("type", "tyyppi"),
            ("author", "tekijä"),
            ("title", "otsikko"),
            ("publisher", "julkaisija"),
        ]:
            if db_citation.get(field) != expected[field]:
                errors.append(
                    f"Tietokannan {label} ei täsmää: "
                    f"odotettiin '{expected[field]}', saatiin '{db_citation.get(field)}'."
                )

        if str(db_citation.get("year")) != str(expected["year"]):
            errors.append(
                f"Tietokannan vuosi ei täsmää: "
                f"odotettiin '{expected['year']}', saatiin '{db_citation.get('year')}'."
            )

        expected_pages = self._normalize_pages(expected.get("pages", ""))
        if expected_pages:
            actual_pages = self._normalize_pages(db_citation.get("pages") or "")
            if not actual_pages:
                errors.append(
                    f"Tietokannasta puuttuvat sivunumerot (pages): "
                    f"odotettiin '{expected_pages}', saatiin '{db_citation.get('pages')}'."
                )
            elif actual_pages != expected_pages:
                errors.append(
                    f"Tietokannan sivunumerot eivät täsmää: "
                    f"odotettiin '{expected_pages}', saatiin '{actual_pages}'."
                )

        expected_tags = expected.get("tags", [])
        if expected_tags:
            actual_tags_raw = db_citation.get("tags")
            if not actual_tags_raw:
                errors.append(
                    f"Tietokannasta puuttuvat tagit (tags): "
                    f"odotettiin {expected_tags}, saatiin '{actual_tags_raw}'."
                )
            else:
                actual_tags = self._parse_tags(actual_tags_raw)
                for tag in expected_tags:
                    if tag not in actual_tags:
                        errors.append(
                            f"Tietokannasta puuttuu tagi '{tag}': saatiin {actual_tags}."
                        )

        return errors

    def _get_expected_printed_index(self, citation_index: int) -> int:
        indexed_dicts = list(enumerate(self.io.cit_dicts, start=1))
        sorted_dicts = sorted(
            indexed_dicts,
            key=lambda item: self.tulostus.sukunimi_jarjestys(item[1]),
        )
        return next(
            pos
            for pos, (idx, _) in enumerate(sorted_dicts, start=1)
            if idx == citation_index
        )

    def _check_printed_citation(self, expected, printed_index, outputs):
        errors = []
        prefix = f"[{printed_index}] "
        matching_lines = [line for line in outputs if line.startswith(prefix)]
        if not matching_lines:
            return [
                f"Tulosteesta ei löytynyt riviä tunnisteella '{prefix}'. Tuloste oli: {outputs}"
            ]
        citation_line = matching_lines[-1]

        for field, label in [
            ("type", "tyyppi"),
            ("author", "tekijä"),
            ("title", "otsikko"),
            ("publisher", "julkaisija"),
        ]:
            if expected[field] not in citation_line:
                errors.append(
                    f"Tulosteesta puuttuu {label} '{expected[field]}': '{citation_line}'."
                )

        if str(expected["year"]) not in citation_line:
            errors.append(
                f"Tulosteesta puuttuu vuosi '{expected['year']}': '{citation_line}'."
            )

        expected_pages = self._normalize_pages(expected.get("pages", ""))
        if expected_pages and (
            expected_pages not in citation_line
            and expected["pages"] not in citation_line
            and expected_pages.replace("--", "-") not in citation_line
        ):
            errors.append(
                f"Tulosteesta puuttuvat sivut '{expected_pages}': '{citation_line}'."
            )

        for tag in expected.get("tags", []):
            if tag.lower() not in citation_line.lower():
                errors.append(f"Tulosteesta puuttuu tagi '{tag}': '{citation_line}'.")

        return errors

    def _get_app_error_messages(self):
        return [
            line
            for line in self.get_output()
            if isinstance(line, str)
            and (line.startswith("Virhe") or line == "Tuntematon komento")
        ]

    def check_citations(self, citation_index: int):
        """Tarkistaa viitteen tietokantaan tallennetut ja tulostetut tiedot."""
        expected = self.get_citation_dict(citation_index)
        db_citations = self.tietokanta.hae_viitteet()
        outputs = self.get_output()
        app_errors = self._get_app_error_messages()

        if citation_index < 1 or citation_index > len(db_citations):
            details = [
                (
                    f"Tietokannasta ei löytynyt viitettä numerolla {citation_index} "
                    f"(tietokannassa {len(db_citations)} viitettä)."
                )
            ]
            if app_errors:
                details.insert(
                    0, "Ohjelman tulostamat virheet: " + " | ".join(app_errors)
                )
            raise AssertionError("\n".join(details))

        printed_index = self._get_expected_printed_index(citation_index)
        errors = []
        if app_errors:
            errors.append("Ohjelman tulostamat virheet: " + " | ".join(app_errors))
        errors.extend(
            self._check_db_citation(expected, db_citations[citation_index - 1])
        )
        errors.extend(self._check_printed_citation(expected, printed_index, outputs))

        if errors:
            raise AssertionError("\n".join(errors))

    def _jarjestetyt_viitteet(self):
        # Sama järjestys kuin tulosta-, muokkaa- ja poista-komennoissa
        return self.tulostus.jarjesta_viitteet(self.tietokanta.hae_viitteet())

    def viitteita_tietokannassa(self, maara):
        """Varmistaa tietokantaan tallennettujen viitteiden määrän."""
        todellinen = len(self.tietokanta.hae_viitteet())
        if todellinen != int(maara):
            raise AssertionError(
                f"Tietokannassa piti olla {maara} viitettä, mutta niitä oli {todellinen}."
            )

    def viitteen_kentta_pitaisi_olla(self, numero, kentta, arvo):
        """Varmistaa, että numeroidun viitteen kentän arvo vastaa odotusta."""
        # numero on viitteen järjestysnumero tulosteessa ([1], [2], ...)
        viitteet = self._jarjestetyt_viitteet()
        if not 1 <= int(numero) <= len(viitteet):
            raise AssertionError(
                f"Viitettä numerolla {numero} ei löydy "
                f"(tietokannassa {len(viitteet)} viitettä)."
            )
        todellinen = viitteet[int(numero) - 1].get(kentta)
        if str(todellinen) != str(arvo):
            raise AssertionError(
                f"Viitteen {numero} kentän '{kentta}' piti olla '{arvo}', "
                f"mutta se oli '{todellinen}'."
            )

    def get_output(self):
        """Palauttaa sovelluksen tuottamat tulosteet."""
        return self.io.get_outputs()

    def pop_one(self):
        """Kuluttaa yhden syötteen StubIO-rajapinnasta."""
        self.io.read("")

    def run_application(self):
        """Suorittaa sovelluksen ja muuntaa odottamattoman syötteen loppumisen virheeksi."""
        try:
            self.app.run()
        except RuntimeError as error:
            if "No more inputs available in StubIO" not in str(error):
                raise
            app_errors = self._get_app_error_messages()
            prompt_info = (
                f" (viimeisin kysymys: '{self.io.last_prompt}')"
                if self.io.last_prompt
                else ""
            )
            if app_errors:
                raise AssertionError(
                    f"Ohjelma jäi odottamaan syötettä{prompt_info} virheen jälkeen: "
                    + " | ".join(app_errors)
                ) from error
            raise AssertionError(
                f"Syötteet loppuivat kesken ohjelman suorituksen{prompt_info}."
            ) from error

    def tarkista_bib_tiedosto(self, citation_index: int):
        """
        Tarkistaa pybtex-kirjastolla, että BibTeX-tiedostoon (streamiin) kirjoitettu viite
        vastaa testidictin odotettuja tietoja.
        """
        expected = self.get_citation_dict(citation_index)
        app_errors = self._get_app_error_messages()
        bib_content = self.io.give_stream().getvalue()
        if not bib_content.strip():
            details = ["BibTeX-tiedosto (stream) on tyhjä."]
            if app_errors:
                details.insert(
                    0, "Ohjelman tulostamat virheet: " + " | ".join(app_errors)
                )
            raise AssertionError("\n".join(details))

        bib_data = parse_string(bib_content, "bibtex")
        entries = list(bib_data.entries.values())
        if citation_index < 1 or citation_index > len(entries):
            details = [
                (
                    f"BibTeX-tiedostosta ei löytynyt viitettä numerolla {citation_index} "
                    f"(tiedostossa {len(entries)} viitettä)."
                )
            ]
            if app_errors:
                details.insert(
                    0, "Ohjelman tulostamat virheet: " + " | ".join(app_errors)
                )
            raise AssertionError("\n".join(details))

        entry = entries[citation_index - 1]
        errors = []
        if app_errors:
            errors.append("Ohjelman tulostamat virheet: " + " | ".join(app_errors))

        if entry.type != expected["type"]:
            errors.append(
                f"BibTeX-tiedoston tyyppi ei täsmää: "
                f"odotettiin '{expected['type']}', saatiin '{entry.type}'."
            )

        if not entry.persons.get("author"):
            errors.append(
                f"BibTeX-tiedostosta puuttuu tekijä (odotettiin '{expected['author']}')."
            )
        else:
            person = entry.persons["author"][0]
            parsed_author = " ".join(
                person.first_names
                + person.middle_names
                + person.prelast_names
                + person.last_names
                + person.lineage_names
            )
            if parsed_author != expected["author"]:
                errors.append(
                    f"BibTeX-tiedoston tekijä ei täsmää: "
                    f"odotettiin '{expected['author']}', saatiin '{parsed_author}'."
                )

        if entry.fields.get("title") != expected["title"]:
            errors.append(
                f"BibTeX-tiedoston otsikko ei täsmää: "
                f"odotettiin '{expected['title']}', saatiin '{entry.fields.get('title')}'."
            )

        if str(entry.fields.get("year")) != str(expected["year"]):
            errors.append(
                f"BibTeX-tiedoston vuosi ei täsmää: "
                f"odotettiin '{expected['year']}', saatiin '{entry.fields.get('year')}'."
            )

        if entry.fields.get("publisher") != expected["publisher"]:
            errors.append(
                f"BibTeX-tiedoston julkaisija ei täsmää: "
                f"odotettiin '{expected['publisher']}', saatiin '{entry.fields.get('publisher')}'."
            )

        expected_pages = self._normalize_pages(expected.get("pages", ""))
        if expected_pages:
            actual_pages = self._normalize_pages(entry.fields.get("pages") or "")
            if not actual_pages:
                errors.append(
                    f"BibTeX-tiedostosta puuttuu 'pages'-kenttä (odotettiin '{expected_pages}')."
                )
            elif actual_pages != expected_pages:
                errors.append(
                    f"BibTeX-tiedoston sivunumerot eivät täsmää: "
                    f"odotettiin '{expected_pages}', saatiin '{actual_pages}'."
                )

        expected_tags = expected.get("tags", [])
        if expected_tags:
            actual_tags_raw = entry.fields.get("keywords") or entry.fields.get("tags")
            if not actual_tags_raw:
                errors.append(
                    f"BibTeX-tiedostosta puuttuvat tagit ('keywords'/'tags'-kenttä, "
                    f"odotettiin {expected_tags})."
                )
            else:
                actual_tags = self._parse_tags(actual_tags_raw)
                for tag in expected_tags:
                    if tag not in actual_tags:
                        errors.append(
                            f"BibTeX-tiedostosta puuttuu tagi '{tag}': saatiin {actual_tags}."
                        )

        if errors:
            raise AssertionError("\n".join(errors))
