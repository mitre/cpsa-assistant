# © 2026 The MITRE Corporation. All Rights Reserved.

def safe_signal(default=False):
    """Decorator to catch errors and return a default value for reward signals."""
    def decorator(fn):
        def wrapper(*args, **kwargs):
            try:
                result = fn(*args, **kwargs)
                return result if result is not None else default
            except Exception:
                return default
        return wrapper
    return decorator
