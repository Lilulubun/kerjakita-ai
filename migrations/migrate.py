import pathlib
import os

import psycopg

HERE = pathlib.Path(__file__).parent


def main() -> None:
    with psycopg.connect(os.environ.get("DATABASE_URL", "postgresql://bubunnn@127.0.0.1:5433/kerjakita")) as conn:
        with conn.cursor() as cur:
            cur.execute("create table if not exists schema_migrations (version text primary key, applied_at timestamptz not null default now())")
            conn.commit()
            cur.execute("select version from schema_migrations")
            applied = {row[0] for row in cur.fetchall()}
            for path in sorted(HERE.glob("*.sql")):
                if path.name in applied:
                    continue
                cur.execute(path.read_text())
                cur.execute("insert into schema_migrations (version) values (%s)", (path.name,))
                conn.commit()
                print(f"applied {path.name}")


if __name__ == "__main__":
    main()
