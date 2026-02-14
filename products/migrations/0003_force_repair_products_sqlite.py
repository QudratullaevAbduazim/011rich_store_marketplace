from django.db import migrations


def force_repair_products_schema(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != 'sqlite':
        return

    with connection.cursor() as cursor:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}

    if 'products_category' in tables:
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA table_info(products_category)")
            cols = {row[1] for row in cursor.fetchall()}
        if 'image' not in cols:
            schema_editor.execute("ALTER TABLE products_category ADD COLUMN image varchar(100) NULL")

    if 'products_productvariant' not in tables:
        schema_editor.execute(
            """
            CREATE TABLE products_productvariant (
                id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                size VARCHAR(10) NOT NULL,
                colour VARCHAR(20) NOT NULL,
                quantity INTEGER UNSIGNED NOT NULL,
                product_id BIGINT NOT NULL REFERENCES products_product(id) DEFERRABLE INITIALLY DEFERRED
            )
            """
        )
        schema_editor.execute(
            "CREATE INDEX products_productvariant_product_id_idx ON products_productvariant(product_id)"
        )


class Migration(migrations.Migration):
    dependencies = [
        ('products', '0002_repair_products_schema'),
    ]

    operations = [
        migrations.RunPython(force_repair_products_schema, migrations.RunPython.noop),
    ]
