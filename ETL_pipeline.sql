CREATE TABLE IF NOT EXISTS cities(
	city_id INT AUTO_INCREMENT,
    name VARCHAR(255) NOT NULL,
    country VARCHAR(255) NOT NULL,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    UNIQUE (name, country),
    PRIMARY KEY (city_id)
);

CREATE TABLE IF NOT EXISTS city_details(
    city_id INT,
    timestamp DATETIME,
    population INT,
    PRIMARY KEY (city_id, timestamp),
    FOREIGN KEY (city_id) REFERENCES cities(city_id)
);

CREATE TABLE IF NOT EXISTS weather(
	city_id INT,
    forecast_time DATETIME NOT NULL,
    data_accessed DATETIME NOT NULL,
    rain_prob FLOAT,
    temperature FLOAT,
    weather VARCHAR(255),
    PRIMARY KEY (city_id, forecast_time, data_accessed),
    FOREIGN KEY (city_id) REFERENCES cities(city_id)
);

CREATE TABLE IF NOT EXISTS airports(
	airport_icao VARCHAR(5) NOT NULL,
    airport_name VARCHAR(255),
    PRIMARY KEY (airport_icao)
);

CREATE TABLE IF NOT EXISTS cities_airports(
	city_id INT,
    airport_icao VARCHAR(5),
    PRIMARY KEY (city_id, airport_icao),
    FOREIGN KEY (city_id) REFERENCES cities(city_id),
    FOREIGN KEY (airport_icao) REFERENCES airports(airport_icao)
);

CREATE TABLE IF NOT EXISTS flights(
	flight_id INT AUTO_INCREMENT,
    flight_num VARCHAR(255),
    departure_icao VARCHAR(255),
    arrival_icao VARCHAR(255),
    arrival_time DATETIME,
    company VARCHAR(255),
    accessed_at DATETIME,
    PRIMARY KEY (flight_id),
    FOREIGN KEY (arrival_icao) REFERENCES airports(airport_icao)
);
