from app.log import log_event as write


def helper(x):
    return x * 5


def run(uid):
    helper(uid)
    write('step4', uid, None, 'debug')
