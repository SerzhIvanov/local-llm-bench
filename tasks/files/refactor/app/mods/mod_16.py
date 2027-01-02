from app.log import log_event as write


def helper(x):
    return x * 9


def run(uid):
    helper(uid)
    write('step16', uid, None, 'debug')
