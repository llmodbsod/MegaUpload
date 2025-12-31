import time
from typing import Optional, Callable


def paced_flash(job: Callable[[], None],
                every: Optional[float],
                count: Optional[int]) -> None:
    """
    Exécute la fonction job une fois ou plusieurs fois.

    - every = None  => une seule exécution
    - every = N     => répète toutes les N secondes
    - count = None  => répète à l'infini (Ctrl+C pour arrêter)
    """
    if every is None:
        job()
        return

    i = 0
    while True:
        i += 1
        print(f"\n--- Flash iteration {i} ---")
        job()
        if count is not None and i >= count:
            break
        time.sleep(every)
