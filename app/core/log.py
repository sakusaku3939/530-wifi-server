from logging import getLogger, StreamHandler

logger = getLogger(__name__)
logger.addHandler(StreamHandler())
logger.setLevel("INFO")


def i(text: str):
    logger.info("530-LOG: " + text)


def e(text: str):
    logger.error("530-LOG: " + text)
