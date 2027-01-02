from app.log import log_event


def helper(x):
    return x * 5


def run(uid):
    helper(uid)
    log_event(
        'step39',
        uid,
        payload={'text': 'log_event(a, b)'},
        level='error',
    )
