from dotenv import load_dotenv
import os
from pathlib import Path
import requests
from bs4 import BeautifulSoup
import pandas as pd
from lat_lon_parser import parse
from datetime import datetime, timedelta
from pytz import timezone
from sqlalchemy import create_engine, text

def _load_env():
    """Load .env file from project root."""
    env_path = Path(__file__).parent.parent / '.env'
    load_dotenv(dotenv_path=env_path)

def _get_db_vars(cloud=False):
    """Return (schema, host, user, password, port) from .env."""
    _load_env()
    if cloud:
        return (os.getenv("CL_SCHEMA"), os.getenv("CL_HOST"),
                os.getenv("CL_USER"), os.getenv("CL_PASSWORD"), os.getenv("CL_PORT"))
    return (os.getenv("DB_SCHEMA"), os.getenv("DB_HOST"),
            os.getenv("DB_USER"), os.getenv("DB_PASSWORD"), os.getenv("DB_PORT"))

def get_connection_string(cloud=False):
    """Load environment variables and return MySQL connection string."""
    schema, host, user, password, port = _get_db_vars(cloud)
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{schema}"

def setup_database(cloud=False):
    """Create the database (if it doesn't exist) and run ETL_pipeline.sql to create tables."""
    schema, host, user, password, port = _get_db_vars(cloud)

    # Connect without specifying a database to create it
    engine = create_engine(f"mysql+pymysql://{user}:{password}@{host}:{port}")
    with engine.connect() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{schema}`"))
    engine.dispose()

    # Now connect to the database and create tables
    sql_path = Path(__file__).parent.parent / 'ETL_pipeline.sql'
    engine = create_engine(get_connection_string(cloud))
    with engine.connect() as conn:
        for statement in sql_path.read_text().split(';'):
            statement = statement.strip()
            if statement:
                conn.execute(text(statement))
        conn.commit()
    engine.dispose()

def get_api_key(var_name):
    """Retrieves api_key with the specified variable name"""
    current_file_path = Path(__file__).resolve()
    env_path = current_file_path.parent.parent / '.env'
    load_dotenv(dotenv_path=env_path)
    API_KEY = os.getenv(var_name)
    return API_KEY

#### Wikipedia scaping functions ==============================================================================================================

#Function to load soup from webpage
def get_soup(url_end, 
             url_stem = "https://en.wikipedia.org/wiki/", 
             headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Gecko/20100101 Firefox/92.0"}
             ):
    """Helper function: Produces a BeatifulSoup object from a webpage using the url and url stem, and headers"""
    url = url_stem + url_end         
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.content, 'html.parser')
    return soup

# Scraping functions
def find_after_header(soup, header:str):
    """Helper function for produce_df"""
    try:
        result = soup.find('th', string=header).find_next('td').get_text()
    except AttributeError:
        result = None
    return result

def text_from_class(soup, class_: str):
    """Helper function for produce_df"""
    try:
        result = soup.find(class_ = class_).get_text()
    except AttributeError:
        result = None
    return result

def find_data(soup, header: str):
    """Helper function for produce_df"""
    result = None
    try:
        tags = [t.parent for t in soup.find_all(string=header)]
        # print (f'Found tags: {tags}')
        for tag in tags:
            # print (tag.get('class'))
            if tag.get('class') == ['infobox-header'] and tag.name == 'th':
                result = tag.find_next(class_="infobox-data").get_text()
    except AttributeError:
        result = None
    return result
    

def get_city_data(cities_list: list, write_to_sql=True, cloud=False):
    """Create a dataframe of City, Country, Latitude, Longitude and Population from wikipedia,
    using a list of cities as the input"""
    #create empty dataframe with columns
    city_df = pd.DataFrame(columns=['name', 'country', 'latitude', 'longitude'])

    for city in cities_list:
        #Run soup function
        soup = get_soup(city)

        #get each column of data from the wiki page
        try:
            country = find_after_header(soup, 'Country')
        except AttributeError:
            country = None

        try:
            lat = parse(text_from_class(soup, 'latitude'))
        except (ValueError, TypeError):
            lat = text_from_class(soup, 'latitude')

        try:
            long = parse(text_from_class(soup, 'longitude'))
        except (ValueError, TypeError):
            long = text_from_class(soup, 'longitude')

        
        #format the new row into a dictionary and add it to the df
        new_row = {'name': city, 'country': country, 'latitude': lat, 'longitude': long}
        city_df.loc[len(city_df)] = new_row

    if write_to_sql:
        # Produce sql database string
        connection_string = get_connection_string(cloud)
        # Write cities_df to SQL database
        city_df = city_df.dropna()
        city_df.to_sql('cities',
                 if_exists='append',
                 con=connection_string,
                 index=False)
    else:    
        return city_df
    
#### Population functions ==============================================================================================================

def get_pop_data(cities_list: list):
    #create empty dataframe with columns
    pop_df = pd.DataFrame(columns=['name', 'population', 'timestamp'])

    for city in cities_list:
        soup = get_soup(city)
        pop = pd.to_numeric(find_data(soup, 'Population').replace(',', ''))
        ts = pd.Timestamp.now()
        
        #format the new row into a dictionary and add it to the df
        new_row = {'name': city, 'population':pop, 'timestamp': ts}
        pop_df.loc[len(pop_df)] = new_row

    return pop_df

def update_population(cloud=False):
    # Produce sql database string
    connection_string = get_connection_string(cloud)
    #Get ids from sql database
    city_ids = pd.read_sql("SELECT city_id, name FROM cities", con=connection_string)

    #Get population data
    pop_df = get_pop_data(list(city_ids.name))

    #Add this information and drop uneccesary columns
    cities_detail_df = pop_df.merge(city_ids, on='name').drop(['name'], axis=1)

    # Write cities_details table to SQL
    cities_detail_df.to_sql('city_details',
                    if_exists='append',
                    con=connection_string,
                    index=False)
    
#### Weather API functions ==============================================================================================================


def get_city_weather(city_json):
    """Helper function that accesses relevant weather data from a JSON file for a city"""
    dt = []
    temp = []
    rain_per = []
    weather = []
    for time in city_json['list']:
        dt.append(time['dt_txt'])
        rain_per.append(time['pop'])
        temp.append(time['main']['temp'])
        weather.append(time['weather'][0]['main'])

    dt = pd.to_datetime(dt)
    data = {'forecast_time': dt,
            'rain_prob': rain_per,
            'temperature': temp,
            'weather': weather}

    df = pd.DataFrame(data)
    return df

def weather_data(cities_df, name_col = 'name', id_col =  'city_id', long_col = 'longitude', lat_col = 'latitude'):
    """Uses a dataframe of cities with latitude and longitude column names to get weather data from each one. Helper function for update weather"""
    API_KEY = get_api_key('OW_API_KEY')
    
    weather_df = pd.DataFrame()
    for _, row in cities_df.iterrows():
        city = row[name_col]
        id = row[id_col]
        lat = row[lat_col]
        lon = row[long_col]
        ts = pd.Timestamp.now()
        
        api_str = f'http://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={API_KEY}&units=metric'
        city_json = requests.request('GET', api_str).json()
        
        df = get_city_weather(city_json)
        df['city'] = city
        df['city_id'] = id
        df['data_accessed'] = ts
        
        weather_df = pd.concat([weather_df, df])

    return weather_df


def update_weather(to_sql=True, cloud=False):
    """Adds weather data from the Open Weather API to SQL database or returns it if to_sql is False"""
    # Produce sql database string
    connection_string = get_connection_string(cloud)
    #Get city data from SQL
    city_df = pd.read_sql("SELECT * FROM cities", con=connection_string)
    weather_df = weather_data(city_df)
    weather_df.drop('city', axis=1, inplace=True)
    if to_sql:
        weather_df.to_sql('weather',
                 if_exists='append',
                 con=connection_string,
                 index=False)
    else:
        return weather_df

#### Airports functions ==============================================================================================================

def get_airports(latitudes, longitudes):
  """Helper function that accesses airports within 50 km from a list of lattitudes and longitudes"""
  API_KEY = get_api_key('ADB_API_KEY')
  # API headers
  headers = {
	  "X-RapidAPI-Key": API_KEY,
	  "X-RapidAPI-Host": "aerodatabox.p.rapidapi.com"
  }

  querystring = {"withFlightInfoOnly": "true"}

  # DataFrame to store results
  all_airports = []

  for lat, lon in zip(latitudes, longitudes):
    # Construct the URL with the latitude and longitude
    url = f"https://aerodatabox.p.rapidapi.com/airports/search/location/{lat}/{lon}/km/50/16"

    # Make the API request
    response = requests.get(url, headers=headers, params=querystring)

    if response.status_code == 200:
      data = response.json()
      airports = pd.json_normalize(data.get('items', []))
      all_airports.append(airports)

  return all_airports


def update_airports(to_sql = True, cloud=False):
    """Updates SQL airports table"""
    connection_string = get_connection_string(cloud)
    #Get cities data from SQL
    cities_df = pd.read_sql('SELECT * from cities', connection_string)

    #Get list of airports associated with cities
    airports_df_list = get_airports(cities_df.latitude, cities_df.longitude)

    #Concatenate this list to create airports_df
    airports_df = pd.concat(airports_df_list, ignore_index=True)
    airports_df = airports_df[['icao', 'name']].rename({'icao':'airport_icao', 'name':'airport_name'}, axis=1)

    # Create an airports-cities table to avoid many to many relationship
    airports_cities_data = []
    for x, df in enumerate(airports_df_list): # Loops through the list of dataframes for each city
        for _, row in df.iterrows(): # Loops through each airport within this list
            data = {'city_id': cities_df.loc[x, 'city_id'],
                    'airport_icao': row.icao}
            airports_cities_data.append(data)

    airports_cities_df = pd.DataFrame(airports_cities_data)

    if to_sql:
    #Write to SQL
        airports_df.to_sql(
            'airports',
            if_exists='append',
            con=connection_string,
            index=False
            )
        
        airports_cities_df.to_sql(
            'cities_airports',
            if_exists='append',
            con=connection_string,
            index=False
            )
    else:
        return(airports_df, airports_cities_df)
    
#### Flights functions ==============================================================================================================

def get_flight_data(icao_list):
  berlin_timezone = timezone('Europe/Berlin')
  today = datetime.now(berlin_timezone).date()
  tomorrow = (today + timedelta(days=1))

  API_KEY = get_api_key('ADB_API_KEY')

  flight_items = []

  for icao in icao_list:
    # the api can only make 12 hour calls, therefore, two 12 hour calls make a full day
    # using the nested lists below we can make a morning call and extract the data
    # then make an afternoon call and extract the data
    times = [["00:00","11:59"],
             ["12:00","23:59"]]

    for time in times:
      url = f"https://aerodatabox.p.rapidapi.com/flights/airports/icao/{icao}/{tomorrow}T{time[0]}/{tomorrow}T{time[1]}"

      querystring = {"withLeg":"true",
                    "direction":"Arrival",
                    "withCancelled":"false",
                    "withCodeshared":"true",
                    "withCargo":"false",
                    "withPrivate":"false"}

      headers = {
          'x-rapidapi-host': "aerodatabox.p.rapidapi.com",
          'x-rapidapi-key': API_KEY
          }

      response = requests.request("GET",
                                  url,
                                  headers = headers,
                                  params = querystring)

      try:
        flights_json = response.json()
      except requests.exceptions.JSONDecodeError: 
        print(f'Error: There are no flights to icao: {icao} during this time period')
        continue  # Skip to next airport

      retrieval_time = datetime.now(berlin_timezone).strftime("%Y-%m-%d %H:%M:%S")

      for item in flights_json["arrivals"]:
        flight_item = {
            "arrival_icao": icao,
            "departure_icao": item["departure"]["airport"].get("icao", None),
            "arrival_time": item["arrival"]["scheduledTime"].get("local", None),
            "flight_num": item.get("number", None),
            "company": item['airline']['name'],
            "accessed_at": retrieval_time
        }

        flight_items.append(flight_item)

        

  flights_df = pd.DataFrame(flight_items)
  flights_df["arrival_time"] = flights_df["arrival_time"].str[:-6]
  flights_df["arrival_time"] = pd.to_datetime(flights_df["arrival_time"])
  flights_df["accessed_at"] = pd.to_datetime(flights_df["accessed_at"])

  return flights_df


def update_flights(to_sql=True, cloud=False):
    connection_string = get_connection_string(cloud)
    airports_df = pd.read_sql('SELECT * from airports', connection_string)
    icao_list = list(airports_df.airport_icao)
    flights_df = get_flight_data(icao_list)

    if to_sql:
        flights_df.to_sql(
            'flights',
            if_exists='append',
            con=connection_string,
            index=False
        )
    else:
        return flights_df