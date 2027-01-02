from app.log import log_event as write


def helper(x):
    return x * 8


def run(uid):
    helper(uid)
    write('step10', uid, None, 'debug')
