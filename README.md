# ETL Pipeline

An automated data pipeline built over 8 days as part of the WBS Coding School Data Science programme. The project collects city, weather, airport, and flight data from multiple sources and stores it in a MySQL database — first locally, then deployed to Google Cloud Platform to run on a schedule.

The scenario: a fictional scooter rental company, GANS, needs to anticipate scooter demand across German cities. Weather conditions, incoming flights, and population data all feed into that picture. This pipeline automates the collection of that data.

## What the pipeline does

1. **Scrapes Wikipedia** for city data (country, coordinates) and population figures using BeautifulSoup
2. **Calls the OpenWeather API** to collect 5-day weather forecasts for each city
3. **Calls the AeroDataBox API** (via RapidAPI) to find nearby airports and retrieve tomorrow's arriving flights
4. **Writes everything to a MySQL database** with a relational schema linking cities, weather, airports, and flights through foreign keys and a bridging table

## Development process

The work progressed from exploration to production:

- **Notebooks** — each data source was explored and prototyped in its own Jupyter notebook (`Wikipedia_scrape`, `Openweather API`, `Flights_api`, `Setting up database`)
- **Refactored module** — working functions were consolidated into `etl_pipeline/utils.py`
- **CLI entry point** — `dataset.py` uses Typer to run the full pipeline with a single command, with options for city selection and local/cloud database targets
- **Cloud deployment** — the pipeline was deployed to GCP to run automatically

## Cloud architecture

The repo contains the local version of the pipeline. After verifying it locally, the pipeline was deployed to GCP:

- **Cloud Scheduler** triggers the pipeline on a cron schedule
- **Cloud Functions** runs the Python extraction logic, pulling from Wikipedia, OpenWeather, and AeroDataBox
- **Cloud SQL** hosts the MySQL database that receives the data

## Data model

The database has six tables: `cities` and `airports` hold relatively static reference data; `city_details`, `weather`, and `flights` accumulate time-stamped records with each pipeline run. A `cities_airports` bridging table handles the many-to-many relationship between cities and their nearby airports. The full schema is in `ETL_pipeline.sql`.

<img width="966" height="679" alt="image" src="https://github.com/user-attachments/assets/0d61112c-205f-4fc8-ba8c-b09fa2842090" />


## Project structure

```
├── ETL_pipeline.sql       <- Database schema (CREATE TABLE statements)
├── Makefile               <- Convenience commands (make data, make format, etc.)
├── pyproject.toml         <- Project metadata and dependencies
│
├── etl_pipeline/          <- Source code
│   ├── config.py          <- Paths and environment setup
│   ├── dataset.py         <- CLI entry point (Typer)
│   └── utils.py           <- All extraction and loading functions
│
└── notebooks/             <- Exploratory development notebooks
    ├── Wikipedia_scrape.ipynb
    ├── Openweather API.ipynb
    ├── Flights_api.ipynb
    └── Setting up database.ipynb
```

## Stack

Python, pandas, BeautifulSoup, requests, SQLAlchemy, PyMySQL, Typer, MySQL, Google Cloud Platform (Cloud SQL, Cloud Functions, Cloud Scheduler)

