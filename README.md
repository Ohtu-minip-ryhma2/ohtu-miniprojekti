# ohtu-miniprojekti
Ohjelmistotuotannon miniprojekti syksy 2026, ryhmä 2

[![Robot Framework testit](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/actions/workflows/robot-tests.yml/badge.svg)](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/actions/workflows/robot-tests.yml)
[![Pytest testit](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/actions/workflows/pytest-tests.yml/badge.svg)](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/actions/workflows/pytest-tests.yml)

Backlog löytyy [täältä](https://docs.google.com/spreadsheets/d/1IKvnrfjwnzPdTMzOVDhH4iCIx4_akFdbCq8E4TkFj78/)

### Ohjelman asennus- ja käyttöohje
Ohjelman voi ladata [Releases](https://github.com/Ohtu-minip-ryhma2/ohtu-miniprojekti/releases) - välilehdeltä. Ohjelma käynnistetään Windowsin terminaalin kautta.
Ohjelma kertoo sallitut syötteet.

## Käynnistys (`uv`)

Vaatii [uv-työkalun](https://docs.astral.sh/uv/getting-started/installation/).

```bash
# Komentoriviohjelma (CLI)
uv run python src/index.py

# Graafinen käyttöliittymä (GUI)
uv run python gui.py
