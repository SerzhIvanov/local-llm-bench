from app.log import log_event


def helper(x):
    return x * 7


def run(uid):
    helper(uid)
    log_event('step1', uid, {'n': 1})
