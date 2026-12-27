"""One line for every decision, inside the same transaction as the change itself."""
import json


def log(run, user_id, action, table, row_id, new=None):
    run("""INSERT INTO shop.audit_log (user_id, action, table_name, row_id, new_value)
           VALUES (%(user)s, %(action)s, %(table)s, %(row)s, %(new)s::jsonb)""",
        user=user_id, action=action, table=table, row=row_id, new=None if new is None else json.dumps(new))
