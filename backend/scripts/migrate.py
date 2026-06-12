
from app.database import create_tables, get_db_path


def main() -> None:
    db_path = get_db_path()
    print(f"Target database: {db_path}")
    create_tables()
    print(" Schema created:")
    print("     • feature_flags (id, name, enabled, rule_type, rule_value, timestamps)")
    print("     • remote_configs (id, key, value, value_type, timestamps)")


if __name__ == "__main__":
    main()