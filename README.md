# ohtu-miniprojekti
Ohjelmistotuotannon miniprojekti syksy 2026, ryhmä 2

[![Robot Framework testit](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/actions/workflows/robot-tests.yml/badge.svg)](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/actions/workflows/robot-tests.yml)
[![Pytest testit](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/actions/workflows/pytest-tests.yml/badge.svg)](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/actions/workflows/pytest-tests.yml)

Backlog löytyy [täältä](https://docs.google.com/spreadsheets/d/1IKvnrfjwnzPdTMzOVDhH4iCIx4_akFdbCq8E4TkFj78/)

Projektin raportti löytyy [täältä](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/blob/main/Raportti.md)

### Ohjelman asennus- ja käyttöohje Windowsilla
Ohjelman voi ladata [Releases](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/releases) - välilehdeltä. Komentoriviversio avataan terminaalista, gui-versio exestä klikkaamalla.
Ohjelma kertoo sallitut syötteet.

## Käynnistys (`uv`)

Vaatii [uv-työkalun](https://docs.astral.sh/uv/getting-started/installation/) muilla käyttöjärjestelmillä.

```bash
# Komentoriviohjelma (CLI)
uv run python src/index.py

# Graafinen käyttöliittymä (GUI)
uv run python gui.py
