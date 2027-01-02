class Failure(Exception):
    """Something that stops a command: a stable reason, and the data to explain it.

    The words for the person are in the texts.py of each module.
    """

    def __init__(self, reason: str, **details: str) -> None:
        super().__init__(reason, details)
        self.reason = reason
        self.details = details
