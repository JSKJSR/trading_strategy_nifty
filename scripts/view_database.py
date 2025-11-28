#!/usr/bin/env python3
"""
Database Viewer - Easy way to view trading.db data

Usage:
    # View summary
    python scripts/view_database.py

    # View specific table
    python scripts/view_database.py --table historical_data --limit 20

    # View with filtering
    python scripts/view_database.py --table historical_data --symbol NIFTY50-INDEX --limit 10

    # Export to CSV
    python scripts/view_database.py --table historical_data --export data_export.csv
"""

import argparse
import sys
import os
import sqlite3
import pandas as pd
from datetime import datetime

# Add project root directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def connect_db(db_path='data/trading.db'):
    """Connect to SQLite database"""
    return sqlite3.connect(db_path)


def show_summary(conn):
    """Show database summary"""
    print("\n" + "="*80)
    print("DATABASE SUMMARY")
    print("="*80)

    # Show all tables
    tables = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table';", conn)
    print(f"\nTables in database: {', '.join(tables['name'].tolist())}")

    # Historical data summary
    print("\n" + "-"*80)
    print("HISTORICAL DATA SUMMARY")
    print("-"*80)

    query = """
        SELECT
            tradingsymbol,
            interval,
            COUNT(*) as candles,
            MIN(timestamp) as first_date,
            MAX(timestamp) as last_date
        FROM historical_data
        GROUP BY tradingsymbol, interval
    """

    df = pd.read_sql(query, conn)
    if not df.empty:
        print(df.to_string(index=False))
        print(f"\nTotal candles: {df['candles'].sum():,}")
    else:
        print("No historical data found")

    # Instruments summary
    print("\n" + "-"*80)
    print("INSTRUMENTS SUMMARY")
    print("-"*80)

    instruments_query = "SELECT COUNT(*) as total FROM instruments"
    inst_df = pd.read_sql(instruments_query, conn)
    print(f"Total instruments: {inst_df['total'].iloc[0]:,}")

    # Trades summary
    print("\n" + "-"*80)
    print("TRADES SUMMARY")
    print("-"*80)

    trades_query = "SELECT COUNT(*) as total FROM trades"
    trades_df = pd.read_sql(trades_query, conn)
    print(f"Total trades: {trades_df['total'].iloc[0]:,}")

    print("\n" + "="*80 + "\n")


def view_table(conn, table_name, limit=10, symbol=None, date_from=None, date_to=None):
    """View data from a specific table"""

    # Build query
    query = f"SELECT * FROM {table_name}"
    where_clauses = []

    if table_name == 'historical_data':
        if symbol:
            where_clauses.append(f"tradingsymbol = '{symbol}'")
        if date_from:
            where_clauses.append(f"timestamp >= '{date_from}'")
        if date_to:
            where_clauses.append(f"timestamp <= '{date_to}'")

    if where_clauses:
        query += " WHERE " + " AND ".join(where_clauses)

    query += f" ORDER BY id DESC LIMIT {limit}"

    print(f"\nQuerying: {query}\n")

    df = pd.read_sql(query, conn)

    if df.empty:
        print("No data found")
        return None

    print("="*80)
    print(f"TABLE: {table_name.upper()} (showing {len(df)} rows)")
    print("="*80)
    print(df.to_string(index=False))
    print(f"\nTotal rows: {len(df)}")
    print("="*80 + "\n")

    return df


def export_to_csv(conn, table_name, filename, symbol=None, date_from=None, date_to=None):
    """Export table data to CSV"""

    query = f"SELECT * FROM {table_name}"
    where_clauses = []

    if table_name == 'historical_data':
        if symbol:
            where_clauses.append(f"tradingsymbol = '{symbol}'")
        if date_from:
            where_clauses.append(f"timestamp >= '{date_from}'")
        if date_to:
            where_clauses.append(f"timestamp <= '{date_to}'")

    if where_clauses:
        query += " WHERE " + " AND ".join(where_clauses)

    df = pd.read_sql(query, conn)

    if df.empty:
        print("No data to export")
        return

    df.to_csv(filename, index=False)
    print(f"✓ Exported {len(df)} rows to {filename}")


def get_statistics(conn, symbol=None):
    """Get statistical summary of historical data"""

    query = "SELECT * FROM historical_data"
    if symbol:
        query += f" WHERE tradingsymbol = '{symbol}'"

    df = pd.read_sql(query, conn)

    if df.empty:
        print("No data found")
        return

    print("\n" + "="*80)
    print("STATISTICAL SUMMARY")
    print("="*80)

    print(f"\nTotal Candles: {len(df):,}")
    print(f"\nPrice Statistics:")
    print(f"  Highest High: {df['high'].max():.2f}")
    print(f"  Lowest Low: {df['low'].min():.2f}")
    print(f"  Average Close: {df['close'].mean():.2f}")
    print(f"\nVolume Statistics:")
    print(f"  Total Volume: {df['volume'].sum():,.0f}")
    print(f"  Average Volume: {df['volume'].mean():.0f}")

    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        print(f"\nDate Range:")
        print(f"  From: {df['timestamp'].min()}")
        print(f"  To: {df['timestamp'].max()}")
        print(f"  Days: {(df['timestamp'].max() - df['timestamp'].min()).days}")

    print("\n" + "="*80 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="View and export data from trading.db",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('--db', default='data/trading.db',
                       help='Database path (default: data/trading.db)')
    parser.add_argument('--table', help='Table name to view')
    parser.add_argument('--limit', type=int, default=10,
                       help='Number of rows to display (default: 10)')
    parser.add_argument('--symbol', help='Filter by trading symbol')
    parser.add_argument('--from', dest='date_from', help='Filter from date (YYYY-MM-DD)')
    parser.add_argument('--to', dest='date_to', help='Filter to date (YYYY-MM-DD)')
    parser.add_argument('--export', help='Export to CSV file')
    parser.add_argument('--stats', action='store_true',
                       help='Show statistical summary')

    args = parser.parse_args()

    # Connect to database
    try:
        conn = connect_db(args.db)
        print(f"✓ Connected to {args.db}")
    except Exception as e:
        print(f"Error connecting to database: {e}")
        sys.exit(1)

    # Show summary if no specific action
    if not args.table and not args.export and not args.stats:
        show_summary(conn)

    # Show statistics
    if args.stats:
        get_statistics(conn, args.symbol)

    # View specific table
    if args.table:
        df = view_table(conn, args.table, args.limit, args.symbol,
                       args.date_from, args.date_to)

    # Export to CSV
    if args.export:
        table = args.table or 'historical_data'
        export_to_csv(conn, table, args.export, args.symbol,
                     args.date_from, args.date_to)

    conn.close()


if __name__ == "__main__":
    main()
