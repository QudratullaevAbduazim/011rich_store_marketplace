from django.db import migrations


def repair_products_schema(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != 'sqlite':
        return

    Category = apps.get_model('products', 'Category')
    ProductVariant = apps.get_model('products', 'ProductVariant')

    existing_tables = set(connection.introspection.table_names())

    if Category._meta.db_table in existing_tables:
        with connection.cursor() as cursor:
            cursor.execute(f"PRAGMA table_info({Category._meta.db_table})")
            cols = {row[1] for row in cursor.fetchall()}
        image_field = Category._meta.get_field('image')
        if image_field.column not in cols:
            schema_editor.add_field(Category, image_field)

    if ProductVariant._meta.db_table not in existing_tables:
        schema_editor.create_model(ProductVariant)


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(repair_products_schema, migrations.RunPython.noop),
    ]
