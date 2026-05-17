# 🏀 NBA Intelligence Platform

> Piattaforma analitica NBA completa dal 1946 a oggi — era-adjusted statistics, 3 modelli ML, GOAT score composito, shot charts interattivi, lineup optimizer.

**Live demo:** [nba-intelligence.vercel.app](https://nba-intelligence.vercel.app) · **GitHub:** [slammista/nba-intelligence](https://github.com/slammista/nba-intelligence)

---

## Cosa fa il progetto

NBA Intelligence è una piattaforma di analisi storica e predittiva del basket NBA che copre 80+ stagioni (1946–oggi). Aggrega dati da tre sorgenti diverse, li normalizza per era, e offre un'interfaccia interattiva con:

- **Era-adjusted stats**: z-score per stagione per confronti equi tra decenni diversi
- **Match Predictor**: probabilità di vittoria con XGBoost calibrato (AUC-ROC vs baseline)
- **Contract Analyzer**: stima il "giusto salario" con SHAP explainability — STEAL / FAIR / OVERPAID
- **Player Similarity Engine**: cosine distance su vettori di peak season era-adjusted
- **GOAT Score**: 5 dimensioni pesabili in real-time con sensitivity slider
- **Shot Chart**: campo SVG con coordinate ufficiali NBA, zone colorate vs media lega
- **Lineup Optimizer**: simulated annealing su 32K+ player-seasons storici

---

## Highlights tecnici

| Feature | Dettaglio |
|---------|-----------|
| Pipeline scraping | Basketball-Reference (~240 req, 80 stagioni) + NBA Stats API + HoopsHype |
| Entity resolution | Fuzzy matching cross-sorgente con rapidfuzz (soglia 85%) |
| Era-adjustment | Z-score per statistica dentro ogni stagione — confronti Jordan↔LeBron equi |
| Match Predictor | XGBoost + CalibratedClassifierCV, rolling net_rating, rest days, star availability |
| Contract Analyzer | XGBoost regressor su log(cap_pct), training 2000-2022, SHAP explainability |
| Similarity Engine | K-Means k=15 archetipi, cosine distance su peak season vettori era-adjusted |
| GOAT Score | 5 dimensioni (Peak/Sustained/Playoff/Accolades/Longevity), sensitivity analysis |
| Lineup Optimizer | Greedy + simulated annealing (1000 restart), penalità ruoli, bonus complementarità |
| Shot Chart | D3.js SVG, coordinate ufficiali NBA, zone verdi/rosse vs league average |
| Team themes | CSS custom properties per 30 franchigie, transizione animata 300ms |

---

## Tech Stack

| Categoria | Tecnologia | Perché |
|-----------|-----------|--------|
| Scraping | requests, BeautifulSoup, nba_api | BBRef + NBA Stats API + HoopsHype |
| Entity resolution | rapidfuzz | fuzzy matching cross-sorgente |
| ML | XGBoost, scikit-learn, SHAP | predizione, regressione, explainability |
| Similarity | NearestNeighbors, K-Means | cosine distance + archetipi |
| Optimization | scipy (simulated annealing) | lineup optimizer NP-hard |
| Backend | FastAPI, Pydantic | API tipizzate con docs automatici |
| Frontend | Next.js 15, Tailwind 4, shadcn/ui | App Router, SSR, design system |
| Visualizzazioni | D3.js, Recharts | shot chart SVG + grafici carriera |
| Database | Supabase (PostgreSQL) | storage contratti e dati real-time |
| Deploy | Vercel (frontend + Python Functions) | CI/CD da GitHub, Fluid Compute |

---

## Architettura

```
Basketball-Reference (1946→) ─┐
NBA Stats API (1996→) ─────────┼→ Entity Resolution → Era Normalization → Feature Eng.
HoopsHype (salari) ────────────┘         ↓
                          3 Modelli ML + GOAT + Shot Chart + Lineup Opt.
                                    ↓
                          FastAPI (Vercel Python Functions)
                                    ↓
                          Next.js 15 (Vercel) — 8 route
```

---

## Modelli ML

| Modello | Algoritmo | Metrica | Note |
|---------|-----------|---------|------|
| Match Predictor | XGBoost + CalibratedClassifierCV | AUC-ROC | rolling net_rating, rest days, star WS/48 |
| Contract Analyzer | XGBoost Regressor | R², MAE in $M | training 2000-2022, test 2023-2024 |
| Similarity Engine | K-Means + cosine distance | similarity score 0-1 | k=15 archetipi (Player DNA) |

---

## Sorgenti dati

| Fonte | Contenuto | Copertura | Accesso |
|-------|-----------|-----------|---------|
| [Basketball-Reference](https://www.basketball-reference.com) | Stats per game, advanced, awards, team records | 1946 → oggi | Scraping (delay 3-5s) |
| [NBA Stats API](https://www.nba.com/stats) | Shot charts, lineups, hustle stats | 1996 → oggi | nba_api library |
| [HoopsHype](https://hoopshype.com) | Contratti attivi e storici, salary cap history | 1984 → oggi | Scraping (delay 2-3s) |

---

## Come runnarlo in locale

### 1. Setup Python

```bash
cd nba-intelligence
python -m venv venv
venv\Scripts\activate   # Windows
pip install -r api/requirements.txt
```

### 2. Configurazione

```bash
cp .env.example .env
# Modifica .env con le tue credenziali Supabase
```

### 3. Scraping dati (prima run, ~20 min per full scrape)

```bash
# Test su 3 stagioni (2022-2024) — raccomandato per prima run
python -m scraper.bbref_scraper --test

# Full scrape 1946→oggi
python -m scraper.bbref_scraper

# NBA API e contratti
python -m scraper.nba_api_fetcher
python -m scraper.hoopshype_scraper

# Shot charts (per stagione corrente)
python -m scraper.shot_chart_fetcher --season 2024-25
```

### 4. Pipeline ML

```bash
python -m ml.cleaning
python -m ml.features
python -m ml.match_predictor --train
python -m ml.contract_analyzer --train
python -m ml.similarity_engine --train
python -m ml.goat_scorer
python -m ml.lineup_optimizer
```

### 5. Backend

```bash
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
# Docs: http://localhost:8000/docs
```

### 6. Frontend

```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
# http://localhost:3000
```

---

## Note metodologiche

### Era normalization

Il basket degli anni '60 (pace ~120, scoring di squadra 115 ppg) è radicalmente diverso da quello moderno. Per confronti equi, ogni statistica viene z-normalizzata dentro la propria stagione:

```
stat_zscore = (stat - season_mean) / season_std
```

Questo permette di confrontare Wilt Chamberlain (era di punteggi altissimi) con Stephen Curry (3-point era) su base equa.

### GOAT Score formula

| Dimensione | Peso default | Calcolo |
|-----------|-------------|---------|
| Peak Performance | 25 | max(BPM_zscore + WS48_zscore) in carriera |
| Sustained Excellence | 20 | anni con BPM > 5 + career VORP |
| Playoff Impact | 25 | campionati × 5 + Finals MVP × 2.5 |
| Individual Accolades | 15 | MVP × 3 + All-NBA + All-Def |
| Longevity | 15 | stagioni con BPM > 2 + career games pesati |

I pesi sono modificabili in real-time via slider nel frontend.

### Limitazioni Match Predictor

- Training su dati sintetici se dati partita reali non disponibili
- Non considera infortuni real-time (player availability mancante)
- Home court advantage modellato come costante, non per arena

---

## Struttura repository

```
nba-intelligence/
├── scraper/          # BBRef, NBA API, HoopsHype, shot chart fetcher
├── ml/               # cleaning, features, 3 modelli, GOAT, lineup
├── api/              # FastAPI backend + Vercel entry point
│   ├── main.py       # tutti gli endpoint
│   ├── index.py      # Vercel Python Function
│   └── routes/       # team colors e utils
├── frontend/         # Next.js 15 App Router
│   ├── app/          # 8 route: /, /players, /teams, /goat, /lineup, /shot-chart
│   ├── components/   # ThemeProvider, ShotChartSVG, Navbar
│   └── lib/          # team-themes.ts, api.ts
├── data/             # mai committato — raw/ + processed/
├── .env.example
├── vercel.json
└── SECURITY.md
```

---

## Autore

**Matteo Aslam** — [LinkedIn](https://linkedin.com/in/matteoaslam) · [Portfolio](https://matteoaslam.dev)

*Progetto sviluppato come showcase completo di data engineering, machine learning e full-stack development applicato all'NBA analytics.*
