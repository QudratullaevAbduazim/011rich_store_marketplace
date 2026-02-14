from django.db import migrations


def repair_users_schema(apps, schema_editor):
    connection = schema_editor.connection
    introspection = connection.introspection
    existing_tables = set(introspection.table_names())

    CartItem = apps.get_model('users', 'CartItem')
    Order = apps.get_model('users', 'Order')
    OrderItem = apps.get_model('users', 'OrderItem')
    Card = apps.get_model('users', 'Card')
    Wishlist = apps.get_model('users', 'Wishlist')

    # Ensure missing users app tables exist.
    if Card._meta.db_table not in existing_tables:
        schema_editor.create_model(Card)
        existing_tables.add(Card._meta.db_table)

    if Wishlist._meta.db_table not in existing_tables:
        schema_editor.create_model(Wishlist)
        existing_tables.add(Wishlist._meta.db_table)

    def existing_columns(table_name):
        with connection.cursor() as cursor:
            description = introspection.get_table_description(cursor, table_name)
        return {col.name for col in description}

    def ensure_field(model, field_name):
        table = model._meta.db_table
        if table not in existing_tables:
            return
        cols = existing_columns(table)
        field = model._meta.get_field(field_name)
        if field.column not in cols:
            schema_editor.add_field(model, field)

    # Ensure key columns that code expects are present.
    ensure_field(CartItem, 'size')
    ensure_field(CartItem, 'colour')
    ensure_field(Order, 'phone')
    ensure_field(Order, 'payment_method')
    ensure_field(Order, 'status')
    ensure_field(OrderItem, 'size')
    ensure_field(OrderItem, 'colour')


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(repair_users_schema, migrations.RunPython.noop),
    ]
