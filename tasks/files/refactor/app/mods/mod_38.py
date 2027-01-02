from app.log import log_event


def helper(x):
    return x * 9


def run(uid):
    helper(uid)
    log_event('step38', uid, {'n': 38}, 'warn')
