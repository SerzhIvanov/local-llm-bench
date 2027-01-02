from app.log import log_event


def helper(x):
    return x * 8


def run(uid):
    helper(uid)
    log_event('step26', uid, {'n': 26}, 'warn')
