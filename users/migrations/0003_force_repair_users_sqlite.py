from django.db import migrations


def force_repair_users_schema(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != 'sqlite':
        return

    def table_names():
        return set(connection.introspection.table_names())

    def columns_for(table):
        with connection.cursor() as cursor:
            cursor.execute(f"PRAGMA table_info({table})")
            return {row[1] for row in cursor.fetchall()}

    def ensure_column(table, column, ddl):
        if table not in table_names():
            return
        cols = columns_for(table)
        if column not in cols:
            schema_editor.execute(f"ALTER TABLE {table} ADD COLUMN {ddl}")

    current_tables = table_names()

    if 'users_card' not in current_tables:
        schema_editor.execute(
            """
            CREATE TABLE users_card (
                id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                number VARCHAR(12) NOT NULL,
                name VARCHAR(60) NOT NULL,
                type VARCHAR(60) NOT NULL,
                user_id BIGINT NOT NULL REFERENCES users_customuser(id) DEFERRABLE INITIALLY DEFERRED
            )
            """
        )
        schema_editor.execute("CREATE INDEX users_card_user_id_idx ON users_card(user_id)")

    if 'users_wishlist' not in current_tables:
        schema_editor.execute(
            """
            CREATE TABLE users_wishlist (
                id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL,
                author_id BIGINT NOT NULL REFERENCES users_customuser(id) DEFERRABLE INITIALLY DEFERRED,
                product_id BIGINT NOT NULL REFERENCES products_product(id) DEFERRABLE INITIALLY DEFERRED
            )
            """
        )
        schema_editor.execute("CREATE INDEX users_wishlist_author_id_idx ON users_wishlist(author_id)")
        schema_editor.execute("CREATE INDEX users_wishlist_product_id_idx ON users_wishlist(product_id)")

    ensure_column('users_cartitem', 'size', 'size VARCHAR(10) NULL')
    ensure_column('users_cartitem', 'colour', 'colour VARCHAR(20) NULL')
    ensure_column('users_order', 'phone', 'phone VARCHAR(20) NULL')
    ensure_column('users_order', 'payment_method', "payment_method VARCHAR(20) NOT NULL DEFAULT 'cash'")
    ensure_column('users_order', 'status', "status VARCHAR(20) NOT NULL DEFAULT 'pending'")
    ensure_column('users_orderitem', 'size', 'size VARCHAR(10) NULL')
    ensure_column('users_orderitem', 'colour', 'colour VARCHAR(20) NULL')


class Migration(migrations.Migration):
    dependencies = [
        ('users', '0002_repair_users_schema'),
    ]

    operations = [
        migrations.RunPython(force_repair_users_schema, migrations.RunPython.noop),
    ]
