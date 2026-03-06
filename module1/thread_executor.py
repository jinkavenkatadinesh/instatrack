from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=10)

def submit_task(func, *args, **kwargs):
    """
    Run a function asynchronously in the thread pool.
    Returns a Future.
    """
    return executor.submit(func, *args, **kwargs)
