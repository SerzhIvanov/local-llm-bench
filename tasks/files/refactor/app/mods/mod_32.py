from app.log import log_event


def helper(x):
    return x * 8


def run(uid):
    helper(uid)
    log_event('step32', uid, {'n': 32}, 'warn')
