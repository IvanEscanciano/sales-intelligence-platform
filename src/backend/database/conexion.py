import psycopg
import os
from psycopg.rows import dict_row
from dotenv import load_dotenv
from pathlib import Path


load_dotenv(Path(__file__).resolve().parents[3] / ".env")


def get_connection():
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD", ""),
        dbname=os.getenv("POSTGRES_DATABASE", "postgres"),
    )


def fetch_all(query, params=None):
    connection = get_connection()
    cursor = connection.cursor(row_factory=dict_row)
    try:
        cursor.execute(query, params or ())
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def fetch_one(query, params=None):
    connection = get_connection()
    cursor = connection.cursor(row_factory=dict_row)
    try:
        cursor.execute(query, params or ())
        result = cursor.fetchone()
        connection.commit()
        return result
    except Exception as e:
        connection.rollback()
        raise e
    finally:
        cursor.close()
        connection.close()


def execute_query(query, params=None):
    connection = get_connection()
    cursor = connection.cursor(row_factory=dict_row)
    try:
        cursor.execute(query, params or ())
        connection.commit()
    except Exception as e:
        connection.rollback()
        raise e
    finally:
        cursor.close()
        connection.close()