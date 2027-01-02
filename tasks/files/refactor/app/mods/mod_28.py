from app.log import log_event as write


def helper(x):
    return x * 6


def run(uid):
    helper(uid)
    write('step28', uid, None, 'debug')
