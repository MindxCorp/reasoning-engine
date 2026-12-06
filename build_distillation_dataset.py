import json
import pymysql  # pip install pymysql
from pymysql.cursors import DictCursor

from decimal import Decimal

# --- Configuration ---
DB_CONFIG = {
    'host': 'localhost',
    'user': 'your_db_user',
    'password': 'your_db_password',
    'db': 'your_database',
    'charset': 'utf8mb4',
    'cursorclass': DictCursor
}
OUTPUT_PATH = 'distillation_dataset.jsonl'

def decimal_default(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError

def export_to_jsonl():
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur, open(OUTPUT_PATH, 'w', encoding='utf-8') as out_f:
            cur.execute("SELECT * FROM distillation_dataset")
            for row in cur:
                # convert Decimal → float for JSON
                json_line = json.dumps(row, default=decimal_default, ensure_ascii=False)
                out_f.write(json_line + '\n')
    finally:
        conn.close()
    print(f"Exported to {OUTPUT_PATH}")

if __name__ == '__main__':
    export_to_jsonl()
