from pathlib import Path

from loguru import logger
from tqdm import tqdm
import typer

from etl_pipeline.utils import get_city_data, update_population, update_weather, update_airports, update_flights

app = typer.Typer()


@app.command()
def main(
    cities: str = typer.Option("Berlin, Hamburg, Munich", help="Comma-separated list of cities"),
    cloud: bool = typer.Option(False, help="Use cloud database instead of local")
):
    cities_list = [city.strip() for city in cities.split(', ')]
    logger.info(f"Scraping city data for {cities_list} from wikipedia")
    get_city_data(cities_list, write_to_sql=True, cloud=cloud)
    logger.success("Created cities table in SQL database")
    # -----------------------------------------
    logger.info("Adding population data")
    update_population(cloud=cloud)
    logger.success("Population data updated")
    # -----------------------------------------
    logger.info("Adding weather data from Openweather API")
    update_weather(cloud=cloud)
    logger.success("Weather data succesfully updated")
    # -----------------------------------------
    logger.info("Adding airport data from Aerodatabox")
    update_airports(cloud=cloud)
    logger.success("Airport data succesfully updated")
    # -----------------------------------------
    logger.info("Adding flights data from Aerodatabox")
    update_flights(cloud=cloud)
    logger.success("Flights data succesfully updated")

if __name__ == "__main__":
    app()
