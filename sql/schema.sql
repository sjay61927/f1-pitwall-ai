-- Races
CREATE TABLE IF NOT EXISTS sessions (
    session_key   INTEGER PRIMARY KEY,
    year          INTEGER NOT NULL,
    location      TEXT NOT NULL,
    country_name  TEXT,
    date_start    TIMESTAMPTZ
);

-- Drivers (per race, kyunki team/number badal sakte hain)
CREATE TABLE IF NOT EXISTS drivers (
    session_key    INTEGER REFERENCES sessions(session_key),
    driver_number  INTEGER,
    full_name      TEXT NOT NULL,
    team_name      TEXT,
    PRIMARY KEY (session_key, driver_number)
);

-- Har driver ka har lap
CREATE TABLE IF NOT EXISTS laps (
    session_key    INTEGER,
    driver_number  INTEGER,
    lap_number     INTEGER,
    lap_duration   REAL,
    PRIMARY KEY (session_key, driver_number, lap_number),
    FOREIGN KEY (session_key, driver_number)
        REFERENCES drivers(session_key, driver_number)
);

-- Tyre stints
CREATE TABLE IF NOT EXISTS stints (
    session_key        INTEGER,
    driver_number      INTEGER,
    stint_number       INTEGER,
    compound           TEXT,
    lap_start          INTEGER,
    lap_end            INTEGER,
    tyre_age_at_start  INTEGER,
    PRIMARY KEY (session_key, driver_number, stint_number),
    FOREIGN KEY (session_key, driver_number)
        REFERENCES drivers(session_key, driver_number)
);

-- Day 9: RAG over the FIA Sporting Regulations
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS rule_chunks (
    id        SERIAL PRIMARY KEY,
    page      INTEGER NOT NULL,
    content   TEXT NOT NULL,
    embedding vector(384) NOT NULL
);
CREATE INDEX IF NOT EXISTS rule_chunks_hnsw
    ON rule_chunks USING hnsw (embedding vector_cosine_ops);
