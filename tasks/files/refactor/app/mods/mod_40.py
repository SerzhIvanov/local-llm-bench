from app.log import log_event as write


def helper(x):
    return x * 4


def run(uid):
    helper(uid)
    write('step40', uid, None, 'debug')
