import psycopg2
from psycopg2 import sql


DB_NAME = "print_monitor"


DB_CONFIG_DEFAULT = {
    "host": "localhost",
    "port": 5432,
    "dbname": "postgres",
    "user": "postgres",
    "password": "renek",
}


DB_CONFIG_PRINT = {
    "host": "localhost",
    "port": 5432,
    "dbname": "print_monitor",
    "user": "postgres",
    "password": "renek",
}


CREATE_STATUS_QUERY = """
CREATE TABLE IF NOT EXISTS status (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(10) NOT NULL
);
"""

CREATE_VENDOR_QUERY = """
CREATE TABLE IF NOT EXISTS vendor (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(20) NOT NULL
);
"""

CREATE_PLASTIC_TYPE_QUERY = """
CREATE TABLE IF NOT EXISTS plastic_type (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(20) NOT NULL
);
"""

CREATE_PROJECT_QUERY = """
CREATE TABLE IF NOT EXISTS project (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(30) NOT NULL
);
"""

CREATE_COLOR_QUERY = """
CREATE TABLE IF NOT EXISTS color (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    r SMALLINT CHECK (r >= 0 AND r <= 255),
    g SMALLINT CHECK (g >= 0 AND g <= 255),
    b SMALLINT CHECK (b >= 0 AND b <= 255)
);
"""

CREATE_PLASTIC_QUERY = """
CREATE TABLE IF NOT EXISTS plastic (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    color_id INTEGER REFERENCES color(id),
    plastic_type_id INTEGER REFERENCES plastic_type(id),
    vendor_id INTEGER REFERENCES vendor(id),
    kg_left FLOAT
    );
"""

CREATE_USER_TABLE_QUERY = """
CREATE TABLE IF NOT EXISTS print_user (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(20) NOT NULL,
    phone VARCHAR(10) UNIQUE NOT NULL,
    is_admin boolean DEFAULT false
);
"""

CREATE_PRINTING_JOB_QUERY = """
CREATE TABLE IF NOT EXISTS printing_job (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	model_file_path VARCHAR(100),
	density SMALLINT CHECK (density >= 10 AND density <= 100),
	project_id INTEGER REFERENCES project(id),
	creation_date TIMESTAMP,
	estimated_end_date TIMESTAMP,
	plastic_id INTEGER REFERENCES plastic(id),
	description VARCHAR(255),
	issuer_id INTEGER REFERENCES print_user(id),
	status_id INTEGER REFERENCES status(id),
	is_hidden BOOLEAN DEFAULT false,
	required_amount INTEGER DEFAULT 1,
	ready_amount INTEGER DEFAULT 0,
	used_plastic FLOAT
);
"""


try:
    conn = psycopg2.connect(**DB_CONFIG_DEFAULT)
    conn.autocommit = True
    cur = conn.cursor()

    cur.execute(f"CREATE DATABASE {DB_NAME}")

    print(f"DB f{DB_NAME} created successfully.")

except Exception as e:
    print(f"Error: {e}")

finally:

    if 'cur' in locals():
        cur.close()

    if 'conn' in locals():
        conn.close()

    try:
        conn = psycopg2.connect(**DB_CONFIG_PRINT)

        cur = conn.cursor()

        cur.execute(CREATE_STATUS_QUERY)
        cur.execute(CREATE_VENDOR_QUERY)
        cur.execute(CREATE_PLASTIC_TYPE_QUERY)
        cur.execute(CREATE_PROJECT_QUERY)
        cur.execute(CREATE_COLOR_QUERY)
        cur.execute(CREATE_PLASTIC_QUERY)
        cur.execute(CREATE_USER_TABLE_QUERY)
        cur.execute(CREATE_PRINTING_JOB_QUERY)

        # Commit changes
        conn.commit()

        print("Tables created successfully.")

    except Exception as e:
        print(f"Error: {e}")

    finally:
        # Cleanup
        if 'cur' in locals():
            cur.close()

        if 'conn' in locals():
            conn.close()
