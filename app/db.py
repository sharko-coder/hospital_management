"""
db.py — single place that knows how to talk to MySQL.
Every other file imports get_connection() from here instead of
connecting to MySQL directly, so we only configure this once.
"""

import mysql.connector
from mysql.connector import Error
import streamlit as st
import config


def get_connection():
    """Open a new MySQL connection using the credentials in config.py."""
    try:
        conn = mysql.connector.connect(
            host=config.DB_HOST,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            database=config.DB_NAME,
        )
        return conn
    except Error as e:
        st.error(f"Database connection failed: {e}")
        return None


def run_query(query, params=None, fetch=False, fetch_one=False):
    """
    Convenience helper for running a query.
    - Use fetch=True for SELECT queries that return multiple rows.
    - Use fetch_one=True for SELECT queries that return a single row.
    - Leave both False for INSERT/UPDATE/DELETE (auto-commits).
    Returns: list of dict rows, a single dict row, the new row's id, or None.
    """
    conn = get_connection()
    if conn is None:
        return None

    result = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params or ())

        if fetch:
            result = cursor.fetchall()
        elif fetch_one:
            result = cursor.fetchone()
        else:
            conn.commit()
            result = cursor.lastrowid

        cursor.close()
    except Error as e:
        st.error(f"Database error: {e}")
        result = None
    finally:
        conn.close()

    return result
