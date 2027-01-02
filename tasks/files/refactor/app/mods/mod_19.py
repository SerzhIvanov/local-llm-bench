from app.log import log_event


def helper(x):
    return x * 3


def run(uid):
    helper(uid)
    log_event('step19', uid, {'n': 19})
