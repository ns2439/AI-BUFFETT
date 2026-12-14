
import sqlite3

DB_NAME = "ai_buffett.db"


def connect_db():
    return sqlite3.connect(DB_NAME)


def initialize_db():
    conn = connect_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            stock_price REAL NOT NULL,
            shares REAL NOT NULL,
            revenue REAL NOT NULL,
            operating_profit REAL NOT NULL,
            net_income REAL NOT NULL,
            equity REAL NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS financial_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market TEXT,
            company_identifier TEXT,
            period_start_date TEXT,
            period_end_date TEXT,
            period_type TEXT,
            profit_amount TEXT,
            profit_definition TEXT,
            profit_currency TEXT,
            profit_unit TEXT,
            profit_measure TEXT,
            profit_period_basis TEXT,
            profit_source_measure_id TEXT,
            profit_source_mapping_verified INTEGER,
            average_shares_amount TEXT,
            average_shares_unit TEXT,
            average_shares_measure TEXT,
            accounting_standard TEXT,
            consolidation_scope TEXT,
            data_source TEXT,
            source_document_id TEXT,
            published_at TEXT,
            retrieved_at TEXT,
            reported_basic_eps TEXT,
            diluted_eps TEXT,
            validation_status TEXT DEFAULT 'pending',
            validation_issues TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_financial_records_company_period
        ON financial_records (company_identifier, period_end_date)
    """)

    conn.commit()
    conn.close()
    print("AI BUFFETT データベースを準備しました。")

def save_company(name, stock_price, shares, revenue,
                 operating_profit, net_income, equity):

    conn = connect_db()

    conn.execute("""
        INSERT INTO companies (
            name, stock_price, shares, revenue,
            operating_profit, net_income, equity
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(name) DO UPDATE SET
            stock_price = excluded.stock_price,
            shares = excluded.shares,
            revenue = excluded.revenue,
            operating_profit = excluded.operating_profit,
            net_income = excluded.net_income,
            equity = excluded.equity
    """, (
        name, stock_price, shares, revenue,
        operating_profit, net_income, equity
    ))

    conn.commit()
    conn.close()

    print(f"{name} のデータを保存しました。")


def list_companies():
    conn = connect_db()

    rows = conn.execute("""
        SELECT id, name FROM companies ORDER BY id
    """).fetchall()

    conn.close()

    print("\n===== 登録企業一覧 =====")

    if not rows:
        print("登録企業はありません。")
    else:
        for row in rows:
            print(f"ID：{row[0]} / 企業名：{row[1]}")


def get_company(name):
    conn = connect_db()

    row = conn.execute("""
        SELECT name, stock_price, shares, revenue,
               operating_profit, net_income, equity
        FROM companies
        WHERE name = ?
    """, (name,)).fetchone()

    conn.close()

    return row


if __name__ == "__main__":
    initialize_db()
