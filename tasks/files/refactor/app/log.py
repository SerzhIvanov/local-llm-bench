LINES = []

def log_event(name, user_id, payload=None, level='info'):
    LINES.append((level, name, user_id, payload or {}))
