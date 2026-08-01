import csv
import io
from functools import wraps

from flask import abort, Response
from flask_login import current_user


def role_required(*roles):
    """Restrict a view to one or more roles, e.g. @role_required('director')."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(403)
            if current_user.role not in roles:
                abort(403)
            return view_func(*args, **kwargs)
        return wrapped
    return decorator


def csv_response(filename, header, rows):
    """Build a Flask Response that downloads a CSV file."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(header)
    writer.writerows(rows)
    output = buffer.getvalue()
    return Response(
        output,
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )
