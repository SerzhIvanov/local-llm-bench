from app.log import log_event


def helper(x):
    return x * 3


def run(uid):
    helper(uid)
    log_event(
        'step27',
        uid,
        payload={'text': 'log_event(a, b)'},
        level='error',
    )
