# Föreskrifter (PMFS/RPSFS, FAP och ÅFS)

Polismyndighetens och Åklagarmyndighetens föreskrifter och allmänna råd ligger i lagboken som text.

- `texter/*.txt` är den granskade källan, en fil per föreskrift. Formatet beskrivs i `markup.py`.
  Rätta fel här, inte i `data/laws`.
- `register.json` har uppgifterna om varje föreskrift (beteckning, FAP-nummer, myndighet, länk till originalet).
  `extra.json` har enstaka tillägg, till exempel `repealAt` när en föreskrift är på väg att upphävas.
- `python3 scripts/foreskrifter/to_lagbok.py` skriver `data/laws/<id>.json` och posterna i `data/catalog.json`.
  Kör sedan `node scripts/build_indexes.js` och `node scripts/bundle.js`.
- `python3 scripts/foreskrifter/lint.py [regex] [-v]` letar efter typiska omvandlingsfel i texterna.

Övriga skript användes för den första omvandlingen från myndigheternas PDF-filer (`dl.py`, `pdfparse.py`,
`structure.py`, `build.py`, `batch.py`, `tables.py`, `tabtxt.py`, `bilagor.py`, `autojoin.py`, `labfix.py`).
De skriver över filer i `texter/` och ska bara köras medvetet för en ny eller ändrad föreskrift;
handgjorda rättelser i den filen måste då göras om. Tabeller är omskrivna till löpande text och bilder
och blanketter återges inte.

Föreskrifterna uppdateras inte automatiskt. När en myndighet ändrar eller upphäver en föreskrift
hämtas den nya PDF-filen, texten i `texter/` rättas och `to_lagbok.py` körs om.
