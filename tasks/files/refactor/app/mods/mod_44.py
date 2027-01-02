from app.log import log_event


def helper(x):
    return x * 5


def run(uid):
    helper(uid)
    log_event('step44', uid, {'n': 44}, 'warn')
