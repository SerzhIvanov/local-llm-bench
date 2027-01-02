from app.log import log_event


def helper(x):
    return x * 4


def run(uid):
    helper(uid)
    log_event('step7', uid, {'n': 7})
