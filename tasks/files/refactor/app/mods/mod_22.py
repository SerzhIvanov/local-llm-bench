from app.log import log_event as write


def helper(x):
    return x * 2


def run(uid):
    helper(uid)
    write('step22', uid, None, 'debug')
