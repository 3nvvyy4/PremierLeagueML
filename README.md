# Premier League Monte Carlo Simulator

A small Python project that estimates Premier League team strength from past match results and simulates a full season many times to project average points and title probabilities. It includes data cleaning notebooks, a training/projection notebook, and a Streamlit web interface.

This is a statistical simulation, not a trained machine learning model. Team ratings are simple averages calculated from goals scored and conceded.

## What it predicts

For a given season (the code is set up for 2026), it estimates:

- Each team's average points over simulated seasons
- Each team's probability of finishing with the most points (title probability)
- Head-to-head win, draw, and loss probabilities for any two teams

## How it works

1. **Team ratings.** For each season and team, the notebooks calculate:
   - `avg_goals_for` and `avg_goals_against` per match
   - `attack_rating` = team's average goals scored / league average that season
   - `defense_rating` = team's average goals conceded / league average that season (lower is better)
2. **Expected goals.** For a match between a home team and an away team:
   - `lambda_home = league_goal_rate * home.attack_rating * away.defense_rating`
   - `lambda_away = league_goal_rate * away.attack_rating * home.defense_rating`
3. **Monte Carlo simulation.** In each simulated season, every match's home and away goals are drawn from a Poisson distribution using those expected-goal values. Wins give 3 points, draws give 1 point. This is repeated for all 380 fixtures (every team plays every other team home and away), and the results are averaged across all simulations. Each simulation produces one champion: teams level on points are separated by goal difference, then goals scored, and any remaining tie is broken randomly. A team's title probability is the share of simulations it wins, so title probabilities add up to 100%.
4. **Interface adjustments.** The Streamlit app builds 2026 ratings by blending the most recent seasons with higher weight on newer seasons (default: 3 seasons), using fallback ratings for teams without history (`promoted_attack = 0.85`, `promoted_defense = 1.15`). Historical team names are mapped to the 2026 names (for example, Tottenham to Spurs, Man United to Man Utd, Crystal Palace to Palace). Users can change the number of simulations, random seed, blended seasons, fallback ratings, and individual team ratings.

## Data used and where it comes from

- Raw match results are in `Seasons_csv/E0 (1).csv` through `E0 (12).csv`: 12 Premier League seasons from 2014/15 to 2025/26, 380 matches per season.
- Only these columns are used: `Date`, `HomeTeam`, `AwayTeam`, `FTHG` (home goals), `FTAG` (away goals), `FTR` (result). The files also contain other columns such as betting odds, which are not used.
- After removing one row with missing values, there are 4,560 matches. Each match is assigned to a season based on its date (months before August count toward the previous year's season).
- `Datacleaning.ipynb` produces `Seasons_csv/data_clean.csv` (cleaned match list) and `Seasons_csv/team_season_stats.csv` (season-level team stats and ratings).
- `Seasons_csv/season_2026.csv` contains pre-filled 2026 ratings for 20 teams. The app loads every CSV in `Seasons_csv` that has the required rating columns, so by default it combines both `team_season_stats.csv` and `season_2026.csv`.
- The repository does not state where the raw CSV files were downloaded from.

## Tools and libraries

- Python
- pandas, numpy
- matplotlib, seaborn (plots in data cleaning notebook)
- Streamlit (web interface)
- Jupyter Notebook
- Standard library: `ast`, `json`, `pathlib`, `itertools`

## How to install and run

No requirements file is included. Install the libraries manually:

```bash
pip install pandas numpy matplotlib seaborn streamlit
```

Run the web interface from the project root (it reads `Training.ipynb` and `Seasons_csv` using relative paths):

```bash
streamlit run Interface.py
```

Optional:

- Run `Datacleaning.ipynb` to rebuild `data_clean.csv` and `team_season_stats.csv`. Its input paths are hardcoded to the author's Windows folder, so update them first if running elsewhere.
- Run `Training.ipynb` to reproduce the notebook projection.

## Results

The only saved simulation output is in `Training.ipynb`, using each team's latest available season rating, 2,000 simulations, and random seed 42:

| Team | Avg simulated points | Title probability |
|---|---:|---:|
| Arsenal | 82.77 | 57.25% |
| Man City | 80.47 | 41.35% |
| Man Utd | 64.80 | 0.70% |
| Liverpool | 59.56 | 0.25% |
| Aston Villa | 57.18 | 0.15% |
| Chelsea | 56.76 | 0.10% |
| Brighton | 56.41 | 0.05% |
| Bournemouth | 55.46 | 0.05% |
| Brentford | 53.99 | 0.05% |
| Newcastle | 50.95 | 0.00% |
| Nottm Forest | 50.55 | 0.00% |
| Everton | 50.01 | 0.00% |
| Fulham | 49.51 | 0.05% |
| Leeds | 48.05 | 0.00% |
| Sunderland | 47.73 | 0.00% |
| Spurs | 46.38 | 0.00% |
| Palace | 44.92 | 0.00% |
| Coventry | 42.16 | 0.00% |
| Hull | 26.44 | 0.00% |
| Ipswich Town | 25.93 | 0.00% |

The title probabilities above sum to 100.00%.

## Limitations and possible improvements

- **No machine learning model is trained.** Ratings are basic goal averages and ignore shots, possession, injuries, transfers, and other match context.
- **Independence assumptions.** Match goal draws are treated as independent, and all teams are assumed to keep the same fixed ratings across the whole season.
- **Fixed 2026 setup.** The 20-team list, season number, and fixture generation are hardcoded. The 2026 fixtures are generated as a full double round-robin, not the actual scheduled fixture list.
- **Home advantage is not modelled separately** beyond the ratings themselves.
- **Data pipeline quirks.** The cleaning notebook uses hardcoded absolute paths, and `season_2026.csv` is picked up automatically by the interface even though it is not produced by `Datacleaning.ipynb`.
- **Possible improvements:** add a backtesting step to compare simulated probabilities against real outcomes, model home advantage and team strength more carefully (for example with a Poisson regression model), read paths from configuration, and add a `requirements.txt`.
