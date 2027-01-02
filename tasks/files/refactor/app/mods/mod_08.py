from app.log import log_event


def helper(x):
    return x * 5


def run(uid):
    helper(uid)
    log_event('step8', uid, {'n': 8}, 'warn')
