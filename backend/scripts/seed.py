
from app.database import create_tables, get_connection

# (name, enabled, rule_type, rule_value)
SEED_FLAGS = [
    ("new_checkout_flow",  1, "group",      "beta"),
    ("dark_mode_beta",     0, "everyone",   None),
    ("ai_recommendations", 1, "everyone",   None),
]

# (key, value, value_type)
SEED_CONFIGS = [
    ("welcome_message",    "Hello, World!", "string"),
    ("max_login_attempts", "5",             "number"),
]


def main() -> None:
    create_tables()

    with get_connection() as conn:
        conn.execute("DELETE FROM feature_flags")
        conn.execute("DELETE FROM remote_configs")

        conn.executemany(
            "INSERT INTO feature_flags (name, enabled, rule_type, rule_value) "
            "VALUES (?, ?, ?, ?)",
            SEED_FLAGS,
        )
        conn.executemany(
            "INSERT INTO remote_configs (key, value, value_type) VALUES (?, ?, ?)",
            SEED_CONFIGS,
        )

    print("  Seeded feature flags:")
    for name, enabled, rule_type, rule_value in SEED_FLAGS:
        status = "ON " if enabled else "OFF"
        rule = f"{rule_type}:{rule_value}" if rule_value else rule_type
        print(f"     [{status}]  {name:<25}  rule={rule}")

    print("\n  Seeded remote configs:")
    for key, value, value_type in SEED_CONFIGS:
        print(f"     {key:<25}  = {value!r}  ({value_type})")


if __name__ == "__main__":
    main()