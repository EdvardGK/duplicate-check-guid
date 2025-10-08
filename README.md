# GUID Duplikat Sjekk

En Streamlit-app for å analysere IFC-filer for duplikate GlobalIds.

## Oversikt

Denne appen lar deg:
- ✅ Laste opp en eller flere IFC-filer
- 🔍 Analysere dem for duplikate GlobalIds
- 📊 Se resultater i interaktive tabeller
- 📄 **Generere profesjonelle PDF-rapporter** med KPIs, charts og visualiseringer
- 💾 Eksportere data til CSV

### ✨ Nye funksjoner: Enhanced PDF Reports

Rapportene følger nå beste praksis for QA/QC og BI dashboards:
- **KPI Metric Cards** - Visuelle kort med nøkkeltall
- **Priority Charts** - Horisontale søylediagrammer som viser prioritet
- **Color Gradients** - Varmekart-fargelegging i tabeller
- **Entity Distribution** - Se duplikater fordelt per IFC-type
- **Professional Layout** - Grid-basert design med konsistent spacing

📖 [Les mer om enhanced reports](docs/ENHANCED_REPORTS.md)

## Installasjon

```bash
# Klon eller naviger til prosjektet
cd guid-duplikat-sjekk

# Installer avhengigheter
pip install -r requirements.txt
```

## Kjøring

```bash
streamlit run main.py
```

Appen vil åpne i nettleseren på `http://localhost:8501`

## Bruk

1. **Last opp filer:** Klikk på "Last opp IFC-filer" og velg én eller flere .ifc-filer
2. **Se resultater:** Appen viser automatisk:
   - Sammendragsstatistikk
   - Oversiktstabell over alle filer
   - Detaljerte resultater per fil (hvis duplikater)
3. **Last ned rapport:** Klikk på "Last ned PDF-rapport" for hver fil med duplikater
4. **Eksporter CSV:** Last ned all data som CSV for videre analyse

## Funksjoner

### 📊 Analyse
- Leser alle IFC-entiteter med GlobalId-attributt
- Identifiserer duplikater
- Viser element-IDs, typer og navn

### 🎨 Visualisering
- Fargekoding etter alvorlighetsgrad:
  - 🔴 Rød: 6+ duplikater
  - 🟠 Oransje: 4-5 duplikater
  - 🟡 Gul: 2-3 duplikater

### 📄 Rapporter
- Profesjonelle PDF-rapporter på norsk
- Sammendrag med statistikk
- Detaljert tabell med alle duplikater
- Alvorlighetsfordeling

## Prosjektstruktur

```
guid-duplikat-sjekk/
├── main.py                 # Streamlit app
├── src/
│   ├── __init__.py
│   └── pdf_generator.py    # PDF-generering
├── requirements.txt        # Python-avhengigheter
├── .streamlit/
│   └── config.toml        # Streamlit-konfigurasjon
└── README.md              # Denne filen
```

## Teknologi

- **Streamlit**: Web-app framework
- **ifcopenshell**: IFC-filhåndtering
- **pandas**: Datamanipulering
- **reportlab**: PDF-generering

## Prosjekt

**Prosjekt:** 10010 - Slemmestad
**Organisasjon:** Skiplum AS

## Utvikling

### Kjøre i utviklingsmodus

```bash
streamlit run main.py --server.runOnSave true
```

### Testing

```bash
# Installer test-avhengigheter
pip install pytest

# Kjør tester
pytest tests/
```

## Feilsøking

### Problem: "Module not found"
**Løsning:** Installer alle avhengigheter med `pip install -r requirements.txt`

### Problem: "File too large"
**Løsning:** Maks filstørrelse er 500MB (konfigurert i `.streamlit/config.toml`)

### Problem: PDF generering feiler
**Løsning:** Sjekk at reportlab er installert: `pip install reportlab`

## Fremtidige forbedringer

- [ ] Batch-prosessering av mapper
- [ ] Eksport til Excel med formatering
- [ ] Sammenligning av filer på tvers (cross-file duplicates)
- [ ] Automatisk retting av duplikater
- [ ] Integrasjon med BCF for issue tracking

## Lisens

Internt bruk - Skiplum AS

## Kontakt

For spørsmål eller problemer, kontakt prosjektteamet.
